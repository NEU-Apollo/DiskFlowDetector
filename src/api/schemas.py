"""API 请求 / 响应模型。"""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel


class DiskUsage(BaseModel):
    total: int
    used: int
    free: int
    percent: float
    mount: str


class SummaryResponse(BaseModel):
    total_count: int
    total_size: int
    week_new_count: int
    top_category: str
    disk: DiskUsage


class FileItem(BaseModel):
    id: int
    path: str
    size: int
    category: str
    first_seen: str
    last_seen: str
    discovered_by: str
    ignored: bool
    deleted: bool


class FileListResponse(BaseModel):
    total: int
    items: List[FileItem]


class CategoryItem(BaseModel):
    category: str
    count: int
    size: int


class TrendItem(BaseModel):
    bucket: str
    count: int
    size: int


class ScanResult(BaseModel):
    scanned_at: Optional[str] = None
    new: int = 0
    updated: int = 0
    deleted: int = 0
    total_found: int = 0
    status: Optional[str] = None


class SettingsResponse(BaseModel):
    threshold_bytes: int
    scan_paths: List[str]
    exclude_paths: List[str]
    scan_interval_seconds: int
    retention_days: int


class SettingsUpdate(BaseModel):
    threshold_bytes: Optional[int] = None
    scan_paths: Optional[List[str]] = None
    exclude_paths: Optional[List[str]] = None
    scan_interval_seconds: Optional[int] = None
    retention_days: Optional[int] = None
