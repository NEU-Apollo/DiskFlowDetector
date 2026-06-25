"""数据模型定义。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class LargeFile:
    """大文件记录。"""

    path: str
    size: int
    category: str
    first_seen: str           # ISO 时间字符串，首次发现
    last_seen: str            # 最近一次确认存在
    discovered_by: str = "scan"  # 'fsevents' 或 'scan'
    ignored: int = 0          # 是否被用户忽略
    deleted: int = 0          # 文件是否已不存在
    id: Optional[int] = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "path": self.path,
            "size": self.size,
            "category": self.category,
            "first_seen": self.first_seen,
            "last_seen": self.last_seen,
            "discovered_by": self.discovered_by,
            "ignored": bool(self.ignored),
            "deleted": bool(self.deleted),
        }
