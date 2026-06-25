"""REST API 路由。

通过 app.state 共享 scheduler / dao / settings 实例。
"""

from __future__ import annotations

import shutil
import os
from typing import List, Optional

from fastapi import APIRouter, Query, Request, HTTPException

from . import schemas
from ..utils.file_utils import expand_path

router = APIRouter(prefix="/api")


def _dao(request: Request):
    return request.app.state.dao


def _settings(request: Request):
    return request.app.state.settings


def _scheduler(request: Request):
    return getattr(request.app.state, "scheduler", None)


def _disk_usage() -> schemas.DiskUsage:
    usage = shutil.disk_usage("/")
    percent = round(usage.used / usage.total * 100, 1) if usage.total else 0.0
    return schemas.DiskUsage(
        total=usage.total, used=usage.used, free=usage.free,
        percent=percent, mount="/",
    )


@router.get("/summary", response_model=schemas.SummaryResponse)
def get_summary(request: Request):
    dao = _dao(request)
    s = dao.summary()
    return schemas.SummaryResponse(disk=_disk_usage(), **s)


@router.get("/files", response_model=schemas.FileListResponse)
def list_files(
    request: Request,
    search: Optional[str] = None,
    category: Optional[str] = None,
    include_ignored: bool = True,
    include_deleted: bool = False,
    sort_by: str = Query("size"),
    order: str = Query("desc"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    dao = _dao(request)
    return dao.list_files(
        search=search, category=category,
        include_ignored=include_ignored, include_deleted=include_deleted,
        sort_by=sort_by, order=order, limit=limit, offset=offset,
    )


@router.get("/files/top")
def top_files(request: Request, n: int = Query(10, ge=1, le=100)):
    return {"items": _dao(request).top_files(n)}


@router.get("/categories", response_model=List[schemas.CategoryItem])
def categories(request: Request):
    return _dao(request).category_distribution()


@router.get("/trend", response_model=List[schemas.TrendItem])
def trend(
    request: Request,
    period: str = Query("day", pattern="^(day|week|month)$"),
    days: int = Query(30, ge=1, le=365),
):
    return _dao(request).trend(period=period, days=days)


@router.post("/files/{file_id}/ignore")
def ignore_file(request: Request, file_id: int, ignored: bool = True):
    _dao(request).set_ignored(file_id, ignored)
    return {"ok": True}


@router.delete("/files/{file_id}")
def delete_file_record(request: Request, file_id: int):
    _dao(request).delete_record(file_id)
    return {"ok": True}


@router.post("/scan", response_model=schemas.ScanResult)
def trigger_scan(request: Request):
    scheduler = _scheduler(request)
    if scheduler is None:
        raise HTTPException(status_code=503, detail="扫描器未就绪")
    return scheduler.run_scan_now()


@router.delete("/files")
def clear_all(request: Request):
    _dao(request).clear_all()
    return {"ok": True}


@router.get("/settings", response_model=schemas.SettingsResponse)
def get_settings_api(request: Request):
    s = _settings(request)
    return schemas.SettingsResponse(
        threshold_bytes=s.threshold_bytes,
        scan_paths=s.scan_paths,
        exclude_paths=s.exclude_paths,
        scan_interval_seconds=s.scan_interval_seconds,
        retention_days=s.retention_days,
    )


@router.put("/settings", response_model=schemas.SettingsResponse)
def update_settings_api(request: Request, payload: schemas.SettingsUpdate):
    s = _settings(request)
    update_kwargs = payload.model_dump(exclude_none=True)

    # 校验扫描路径存在性（容忍，不强制）
    if "scan_paths" in update_kwargs:
        valid = [p for p in update_kwargs["scan_paths"] if os.path.isdir(expand_path(p))]
        if not valid:
            raise HTTPException(status_code=400, detail="至少需要一个有效的扫描目录")
        update_kwargs["scan_paths"] = update_kwargs["scan_paths"]

    path_changed = "scan_paths" in update_kwargs
    s.update(**update_kwargs)

    # 扫描路径变化时重启监听器
    scheduler = _scheduler(request)
    if scheduler is not None and path_changed:
        scheduler.reload_watcher()

    return schemas.SettingsResponse(
        threshold_bytes=s.threshold_bytes,
        scan_paths=s.scan_paths,
        exclude_paths=s.exclude_paths,
        scan_interval_seconds=s.scan_interval_seconds,
        retention_days=s.retention_days,
    )
