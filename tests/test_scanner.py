"""扫描器单元测试。"""

import os
import tempfile

from src.config.settings import Settings
from src.storage import Database, LargeFileDAO
from src.monitor.scanner import Scanner


def _write_file(path, size):
    with open(path, "wb") as fp:
        fp.seek(size - 1)
        fp.write(b"\0")


def _build(tmp, threshold):
    settings = Settings(
        threshold_bytes=threshold,
        scan_paths=[tmp],
        exclude_paths=["node_modules", os.path.join(tmp, "excluded")],
        scan_interval_seconds=3600,
        retention_days=30,
    )
    db = Database(os.path.join(tmp, "scan_test.db"))
    dao = LargeFileDAO(db)
    return Scanner(settings, dao), dao


def test_scan_detects_large_files():
    with tempfile.TemporaryDirectory() as tmp:
        # 阈值设为 1MB 便于测试
        threshold = 1024 * 1024
        scanner, dao = _build(tmp, threshold)

        big = os.path.join(tmp, "big.bin")
        small = os.path.join(tmp, "small.bin")
        _write_file(big, threshold + 1024)
        _write_file(small, 1024)

        result = scanner.scan_once()
        assert result["new"] == 1
        items = dao.list_files()["items"]
        paths = [i["path"] for i in items]
        assert big in paths
        assert small not in paths


def test_scan_respects_excludes():
    with tempfile.TemporaryDirectory() as tmp:
        threshold = 1024 * 1024
        scanner, dao = _build(tmp, threshold)

        excluded_dir = os.path.join(tmp, "excluded")
        os.makedirs(excluded_dir)
        _write_file(os.path.join(excluded_dir, "big.bin"), threshold + 1024)

        nm_dir = os.path.join(tmp, "sub", "node_modules")
        os.makedirs(nm_dir)
        _write_file(os.path.join(nm_dir, "big.bin"), threshold + 1024)

        result = scanner.scan_once()
        assert result["new"] == 0
        assert dao.list_files()["total"] == 0


def test_scan_marks_deleted():
    with tempfile.TemporaryDirectory() as tmp:
        threshold = 1024 * 1024
        scanner, dao = _build(tmp, threshold)

        big = os.path.join(tmp, "tmp_big.bin")
        _write_file(big, threshold + 1024)
        scanner.scan_once()
        assert dao.list_files()["total"] == 1

        os.remove(big)
        result = scanner.scan_once()
        assert result["deleted"] == 1
        assert dao.list_files(include_deleted=False)["total"] == 0
