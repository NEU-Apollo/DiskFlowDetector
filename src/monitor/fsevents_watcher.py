"""基于 watchdog（底层使用 macOS FSEvents）的实时文件系统监听器。

监听配置的扫描目录，当有文件创建/修改时，检查其大小是否达到阈值，
达到则立即记录到数据库（discovered_by='fsevents'）。
"""

from __future__ import annotations

import os
import threading
from datetime import datetime

from ..config import Settings
from ..storage import LargeFileDAO, LargeFile
from ..utils.file_utils import categorize, expand_path

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    _WATCHDOG_AVAILABLE = True
except ImportError:  # pragma: no cover
    Observer = None
    FileSystemEventHandler = object
    _WATCHDOG_AVAILABLE = False


class _LargeFileHandler(FileSystemEventHandler):
    """处理文件系统事件，筛选大文件并记录。"""

    def __init__(self, settings: Settings, dao: LargeFileDAO):
        super().__init__()
        self.settings = settings
        self.dao = dao

    def _excludes(self):
        return [p.lower() for p in self.settings.exclude_paths]

    def _is_excluded(self, path: str) -> bool:
        lower = path.lower()
        for ex in self._excludes():
            if ex.startswith("/"):
                if lower == ex or lower.startswith(ex + "/"):
                    return True
            elif ("/" + ex + "/") in (lower + "/") or lower.endswith("/" + ex):
                return True
        return False

    def _handle(self, path: str) -> None:
        if self._is_excluded(path):
            return
        try:
            if not os.path.isfile(path) or os.path.islink(path):
                return
            size = os.path.getsize(path)
        except (OSError, PermissionError):
            return
        if size < self.settings.threshold_bytes:
            return
        now = datetime.now().isoformat(timespec="seconds")
        self.dao.upsert(LargeFile(
            path=path,
            size=size,
            category=categorize(path),
            first_seen=now,
            last_seen=now,
            discovered_by="fsevents",
        ))

    def on_created(self, event):
        if not event.is_directory:
            self._handle(event.src_path)

    def on_modified(self, event):
        if not event.is_directory:
            self._handle(event.src_path)

    def on_moved(self, event):
        if event.is_directory:
            return
        # 源路径的文件已移走（在访达里「删除」=移到废纸篓，FSEvents 报告为 move 事件），
        # 原位置已不存在该文件，将其记录标记为已删除。
        self.dao.mark_deleted(event.src_path)
        # 若移动到的新位置仍是未被排除的大文件，则按新路径记录。
        dest = getattr(event, "dest_path", None)
        if dest:
            self._handle(dest)

    def on_deleted(self, event):
        if not event.is_directory:
            self.dao.mark_deleted(event.src_path)


class FSEventsWatcher:
    """封装 watchdog Observer 的生命周期管理。"""

    def __init__(self, settings: Settings, dao: LargeFileDAO):
        self.settings = settings
        self.dao = dao
        self._observer = None
        self._lock = threading.Lock()

    @property
    def available(self) -> bool:
        return _WATCHDOG_AVAILABLE

    def start(self) -> bool:
        """启动监听，返回是否成功启动。"""
        if not _WATCHDOG_AVAILABLE:
            return False
        with self._lock:
            if self._observer is not None:
                return True
            handler = _LargeFileHandler(self.settings, self.dao)
            observer = Observer()
            watched = 0
            for raw in self.settings.scan_paths:
                path = expand_path(raw)
                if os.path.isdir(path):
                    observer.schedule(handler, path, recursive=True)
                    watched += 1
            if watched == 0:
                return False
            observer.daemon = True
            observer.start()
            self._observer = observer
            return True

    def stop(self) -> None:
        with self._lock:
            if self._observer is not None:
                self._observer.stop()
                try:
                    self._observer.join(timeout=3)
                except RuntimeError:
                    pass
                self._observer = None
