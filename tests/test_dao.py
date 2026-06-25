"""DAO 单元测试。"""

import os
import tempfile
from datetime import datetime

from src.storage import Database, LargeFileDAO, LargeFile


def _make_dao(tmp_path):
    db = Database(os.path.join(tmp_path, "test.db"))
    return LargeFileDAO(db), db


def _now():
    return datetime.now().isoformat(timespec="seconds")


def test_upsert_and_list():
    with tempfile.TemporaryDirectory() as tmp:
        dao, _ = _make_dao(tmp)
        f = LargeFile(
            path="/Users/x/Downloads/big.mp4",
            size=6 * 1024 ** 3,
            category="视频",
            first_seen=_now(),
            last_seen=_now(),
            discovered_by="scan",
        )
        dao.upsert(f)
        assert dao.exists(f.path)

        result = dao.list_files()
        assert result["total"] == 1
        assert result["items"][0]["path"] == f.path
        assert result["items"][0]["category"] == "视频"


def test_upsert_updates_keep_first_seen():
    with tempfile.TemporaryDirectory() as tmp:
        dao, _ = _make_dao(tmp)
        first_time = "2020-01-01T00:00:00"
        dao.upsert(LargeFile(
            path="/p/a.zip", size=5 * 1024 ** 3, category="压缩包",
            first_seen=first_time, last_seen=first_time,
        ))
        # 再次写入相同路径，first_seen 应保持不变
        dao.upsert(LargeFile(
            path="/p/a.zip", size=7 * 1024 ** 3, category="压缩包",
            first_seen=_now(), last_seen=_now(),
        ))
        items = dao.list_files()["items"]
        assert len(items) == 1
        assert items[0]["first_seen"] == first_time
        assert items[0]["size"] == 7 * 1024 ** 3


def test_summary_and_distribution():
    with tempfile.TemporaryDirectory() as tmp:
        dao, _ = _make_dao(tmp)
        for i in range(3):
            dao.upsert(LargeFile(
                path=f"/p/v{i}.mp4", size=(i + 5) * 1024 ** 3,
                category="视频", first_seen=_now(), last_seen=_now(),
            ))
        dao.upsert(LargeFile(
            path="/p/c.dmg", size=8 * 1024 ** 3, category="镜像/安装包",
            first_seen=_now(), last_seen=_now(),
        ))
        summary = dao.summary()
        assert summary["total_count"] == 4
        assert summary["top_category"] == "视频"

        dist = dao.category_distribution()
        cats = {d["category"] for d in dist}
        assert "视频" in cats and "镜像/安装包" in cats


def test_mark_deleted_and_ignored():
    with tempfile.TemporaryDirectory() as tmp:
        dao, _ = _make_dao(tmp)
        dao.upsert(LargeFile(
            path="/p/x.iso", size=9 * 1024 ** 3, category="镜像/安装包",
            first_seen=_now(), last_seen=_now(),
        ))
        dao.mark_deleted("/p/x.iso")
        assert dao.list_files(include_deleted=False)["total"] == 0
        assert dao.list_files(include_deleted=True)["total"] == 1


def test_cleanup_old():
    with tempfile.TemporaryDirectory() as tmp:
        dao, _ = _make_dao(tmp)
        dao.upsert(LargeFile(
            path="/p/old.mp4", size=5 * 1024 ** 3, category="视频",
            first_seen="2000-01-01T00:00:00", last_seen="2000-01-01T00:00:00",
        ))
        dao.upsert(LargeFile(
            path="/p/new.mp4", size=5 * 1024 ** 3, category="视频",
            first_seen=_now(), last_seen=_now(),
        ))
        removed = dao.cleanup_old(retention_days=30)
        assert removed == 1
        assert dao.list_files()["total"] == 1
