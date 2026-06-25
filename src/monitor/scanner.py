"""全盘扫描器。

使用 os.scandir 高性能遍历配置的扫描目录，发现 >= 阈值的大文件并写入数据库。
同时检测数据库中已记录但实际已不存在的文件，标记为 deleted。
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Iterator, List

from ..config import Settings
from ..storage import LargeFileDAO, LargeFile
from ..utils.file_utils import categorize, expand_path


class Scanner:
    """全盘大文件扫描器。"""

    def __init__(self, settings: Settings, dao: LargeFileDAO):
        self.settings = settings
        self.dao = dao

    def _normalized_excludes(self) -> List[str]:
        """返回标准化后的排除片段（小写）。"""
        return [p.lower() for p in self.settings.exclude_paths]

    def _is_excluded(self, path: str, excludes: List[str]) -> bool:
        lower = path.lower()
        for ex in excludes:
            if ex.startswith("/"):
                # 绝对路径前缀匹配
                if lower == ex or lower.startswith(ex + "/"):
                    return True
            else:
                # 名称片段匹配（任意层级目录名）
                if ("/" + ex + "/") in (lower + "/") or lower.endswith("/" + ex):
                    return True
        return False

    def iter_large_files(self) -> Iterator[tuple]:
        """遍历所有扫描路径，产出 (path, size) 的大文件元组。"""
        threshold = self.settings.threshold_bytes
        excludes = self._normalized_excludes()
        roots = [expand_path(p) for p in self.settings.scan_paths]
        visited = set()

        for root in roots:
            if not os.path.isdir(root):
                continue
            yield from self._walk(root, threshold, excludes, visited)

    def _walk(self, root, threshold, excludes, visited) -> Iterator[tuple]:
        """迭代式深度遍历，避免递归过深与符号链接环。"""
        stack = [root]
        while stack:
            current = stack.pop()
            if current in visited:
                continue
            visited.add(current)
            if self._is_excluded(current, excludes):
                continue
            try:
                with os.scandir(current) as it:
                    for entry in it:
                        try:
                            # 跳过符号链接，避免环与重复统计
                            if entry.is_symlink():
                                continue
                            if entry.is_dir(follow_symlinks=False):
                                if not self._is_excluded(entry.path, excludes):
                                    stack.append(entry.path)
                            elif entry.is_file(follow_symlinks=False):
                                size = entry.stat(follow_symlinks=False).st_size
                                if size >= threshold:
                                    yield entry.path, size
                        except (OSError, PermissionError):
                            continue
            except (OSError, PermissionError):
                continue

    def scan_once(self) -> dict:
        """执行一次全盘扫描，返回统计结果。"""
        now = datetime.now().isoformat(timespec="seconds")
        found_paths = set()
        new_count = 0
        updated_count = 0

        for path, size in self.iter_large_files():
            found_paths.add(path)
            existed = self.dao.exists(path)
            self.dao.upsert(LargeFile(
                path=path,
                size=size,
                category=categorize(path),
                first_seen=now,
                last_seen=now,
                discovered_by="scan",
            ))
            if existed:
                updated_count += 1
            else:
                new_count += 1

        # 检测已消失的文件
        deleted_count = 0
        for path in self.dao.all_active_paths():
            if path not in found_paths and not os.path.exists(path):
                self.dao.mark_deleted(path)
                deleted_count += 1

        return {
            "scanned_at": now,
            "new": new_count,
            "updated": updated_count,
            "deleted": deleted_count,
            "total_found": len(found_paths),
        }
