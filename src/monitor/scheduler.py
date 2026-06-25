"""监控调度器。

统一编排：
1. FSEvents 实时监听（后台线程）
2. 定时全盘扫描（按 scan_interval_seconds）
3. 每日过期数据清理（按 retention_days）

使用标准库 threading.Timer 风格的循环线程实现，避免引入额外依赖。
"""

from __future__ import annotations

import threading
import time
from datetime import datetime

from ..config import Settings
from ..storage import Database, LargeFileDAO
from .scanner import Scanner
from .fsevents_watcher import FSEventsWatcher


class MonitorScheduler:
    """监控任务调度器。"""

    def __init__(self, settings: Settings, db_path: str | None = None):
        self.settings = settings
        self.db = Database(db_path) if db_path else Database()
        self.dao = LargeFileDAO(self.db)
        self.scanner = Scanner(settings, self.dao)
        self.watcher = FSEventsWatcher(settings, self.dao)

        self._stop_event = threading.Event()
        self._scan_thread: threading.Thread | None = None
        self._cleanup_thread: threading.Thread | None = None
        self._last_scan_result: dict | None = None
        self._scanning = threading.Lock()

    # ---------- 生命周期 ----------
    def start(self) -> None:
        """启动所有监控任务。"""
        self._stop_event.clear()
        self.watcher.start()

        self._scan_thread = threading.Thread(
            target=self._scan_loop, name="scan-loop", daemon=True
        )
        self._scan_thread.start()

        self._cleanup_thread = threading.Thread(
            target=self._cleanup_loop, name="cleanup-loop", daemon=True
        )
        self._cleanup_thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        self.watcher.stop()

    # ---------- 任务循环 ----------
    def _scan_loop(self) -> None:
        # 启动后立即执行一次扫描
        self.run_scan_now()
        while not self._stop_event.is_set():
            interval = max(60, int(self.settings.scan_interval_seconds))
            if self._stop_event.wait(interval):
                break
            self.run_scan_now()

    def _cleanup_loop(self) -> None:
        while not self._stop_event.is_set():
            # 每天检查一次
            if self._stop_event.wait(24 * 3600):
                break
            try:
                removed = self.dao.cleanup_old(self.settings.retention_days)
                if removed:
                    print(f"[cleanup] 清理过期记录 {removed} 条")
            except Exception as exc:  # pragma: no cover
                print(f"[cleanup] 清理出错: {exc}")

    # ---------- 对外操作 ----------
    def run_scan_now(self) -> dict:
        """立即执行一次全盘扫描（线程安全，避免并发扫描）。"""
        if not self._scanning.acquire(blocking=False):
            return self._last_scan_result or {"status": "scanning"}
        try:
            result = self.scanner.scan_once()
            self._last_scan_result = result
            print(f"[scan] {datetime.now():%H:%M:%S} 完成: {result}")
            return result
        finally:
            self._scanning.release()

    def reload_watcher(self) -> None:
        """配置变更后重启监听器以应用新的扫描路径。"""
        self.watcher.stop()
        self.watcher = FSEventsWatcher(self.settings, self.dao)
        self.watcher.start()

    @property
    def last_scan_result(self) -> dict | None:
        return self._last_scan_result
