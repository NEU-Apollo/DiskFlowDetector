"""API 集成测试。"""

import os
import tempfile
from datetime import datetime

from fastapi.testclient import TestClient

from src.config.settings import Settings
from src.storage import Database, LargeFileDAO, LargeFile
from src.api.server import create_app


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _client(tmp):
    settings = Settings(
        threshold_bytes=5 * 1024 ** 3,
        scan_paths=[tmp],
        exclude_paths=[],
    )
    settings._path = os.path.join(tmp, "config.yaml")
    db = Database(os.path.join(tmp, "api_test.db"))
    dao = LargeFileDAO(db)
    # 预置数据
    dao.upsert(LargeFile(
        path="/u/movie.mp4", size=6 * 1024 ** 3, category="视频",
        first_seen=_now(), last_seen=_now(),
    ))
    dao.upsert(LargeFile(
        path="/u/app.dmg", size=8 * 1024 ** 3, category="镜像/安装包",
        first_seen=_now(), last_seen=_now(),
    ))
    app = create_app(settings, dao)
    return TestClient(app), dao


def test_summary_endpoint():
    with tempfile.TemporaryDirectory() as tmp:
        client, _ = _client(tmp)
        resp = client.get("/api/summary")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_count"] == 2
        assert "disk" in data
        assert data["disk"]["total"] > 0


def test_files_endpoint():
    with tempfile.TemporaryDirectory() as tmp:
        client, _ = _client(tmp)
        resp = client.get("/api/files?sort_by=size&order=desc")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 2
        assert data["items"][0]["size"] >= data["items"][1]["size"]


def test_categories_and_trend():
    with tempfile.TemporaryDirectory() as tmp:
        client, _ = _client(tmp)
        cats = client.get("/api/categories").json()
        assert len(cats) == 2
        trend = client.get("/api/trend?period=day&days=30").json()
        assert isinstance(trend, list)


def test_settings_update():
    with tempfile.TemporaryDirectory() as tmp:
        client, _ = _client(tmp)
        resp = client.put("/api/settings", json={"threshold_bytes": 10 * 1024 ** 3})
        assert resp.status_code == 200
        assert resp.json()["threshold_bytes"] == 10 * 1024 ** 3


def test_ignore_and_delete():
    with tempfile.TemporaryDirectory() as tmp:
        client, dao = _client(tmp)
        fid = dao.list_files()["items"][0]["id"]
        assert client.post(f"/api/files/{fid}/ignore?ignored=true").status_code == 200
        assert client.delete(f"/api/files/{fid}").status_code == 200
