"""数据访问对象（DAO）。

封装对 large_files 表的所有读写操作，包括 upsert、查询、统计聚合、
趋势数据、分类统计与过期清理。
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any

from .database import Database
from .models import LargeFile


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


class LargeFileDAO:
    """大文件数据访问对象。"""

    def __init__(self, db: Database):
        self.db = db

    # ---------- 写入 ----------
    def upsert(self, file: LargeFile) -> None:
        """插入或更新一条大文件记录。

        若 path 已存在：更新 size/last_seen/category，并清除 deleted 标记，
        保留原 first_seen（首次发现时间不变）。
        """
        now = _now_iso()
        self.db.conn.execute(
            """
            INSERT INTO large_files
                (path, size, category, first_seen, last_seen, discovered_by, ignored, deleted)
            VALUES (?, ?, ?, ?, ?, ?, 0, 0)
            ON CONFLICT(path) DO UPDATE SET
                size = excluded.size,
                category = excluded.category,
                last_seen = excluded.last_seen,
                discovered_by = excluded.discovered_by,
                deleted = 0
            """,
            (
                file.path, file.size, file.category,
                file.first_seen or now, file.last_seen or now,
                file.discovered_by,
            ),
        )
        self.db.conn.commit()

    def mark_deleted(self, path: str) -> None:
        """标记文件已被删除（不物理删除记录，保留历史）。"""
        self.db.conn.execute(
            "UPDATE large_files SET deleted = 1, last_seen = ? WHERE path = ?",
            (_now_iso(), path),
        )
        self.db.conn.commit()

    def set_ignored(self, file_id: int, ignored: bool) -> None:
        self.db.conn.execute(
            "UPDATE large_files SET ignored = ? WHERE id = ?",
            (1 if ignored else 0, file_id),
        )
        self.db.conn.commit()

    def delete_record(self, file_id: int) -> None:
        """物理删除一条记录。"""
        self.db.conn.execute("DELETE FROM large_files WHERE id = ?", (file_id,))
        self.db.conn.commit()

    def clear_all(self) -> None:
        self.db.conn.execute("DELETE FROM large_files")
        self.db.conn.commit()

    def exists(self, path: str) -> bool:
        cur = self.db.conn.execute(
            "SELECT 1 FROM large_files WHERE path = ? LIMIT 1", (path,)
        )
        return cur.fetchone() is not None

    # ---------- 查询 ----------
    def list_files(
        self,
        *,
        search: Optional[str] = None,
        category: Optional[str] = None,
        include_ignored: bool = True,
        include_deleted: bool = False,
        sort_by: str = "size",
        order: str = "desc",
        limit: int = 50,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """分页查询大文件列表，返回 {'total': N, 'items': [...]}。"""
        where = []
        params: List[Any] = []
        if search:
            where.append("path LIKE ?")
            params.append(f"%{search}%")
        if category:
            where.append("category = ?")
            params.append(category)
        if not include_ignored:
            where.append("ignored = 0")
        if not include_deleted:
            where.append("deleted = 0")
        where_sql = ("WHERE " + " AND ".join(where)) if where else ""

        sort_col = {
            "size": "size", "first_seen": "first_seen",
            "last_seen": "last_seen", "path": "path",
        }.get(sort_by, "size")
        order_sql = "DESC" if order.lower() == "desc" else "ASC"

        total = self.db.conn.execute(
            f"SELECT COUNT(*) AS c FROM large_files {where_sql}", params
        ).fetchone()["c"]

        rows = self.db.conn.execute(
            f"""SELECT * FROM large_files {where_sql}
                ORDER BY {sort_col} {order_sql} LIMIT ? OFFSET ?""",
            params + [limit, offset],
        ).fetchall()

        items = [self._row_to_file(r).to_dict() for r in rows]
        return {"total": total, "items": items}

    def top_files(self, n: int = 10) -> List[dict]:
        rows = self.db.conn.execute(
            """SELECT * FROM large_files
               WHERE deleted = 0 AND ignored = 0
               ORDER BY size DESC LIMIT ?""",
            (n,),
        ).fetchall()
        return [self._row_to_file(r).to_dict() for r in rows]

    # ---------- 统计 ----------
    def summary(self) -> Dict[str, Any]:
        """关键统计：总数、本周新增、占用总空间、Top 类型。"""
        conn = self.db.conn
        base = "deleted = 0 AND ignored = 0"

        total_count = conn.execute(
            f"SELECT COUNT(*) AS c FROM large_files WHERE {base}"
        ).fetchone()["c"]

        total_size = conn.execute(
            f"SELECT COALESCE(SUM(size),0) AS s FROM large_files WHERE {base}"
        ).fetchone()["s"]

        week_ago = (datetime.now() - timedelta(days=7)).isoformat(timespec="seconds")
        week_new = conn.execute(
            f"SELECT COUNT(*) AS c FROM large_files WHERE {base} AND first_seen >= ?",
            (week_ago,),
        ).fetchone()["c"]

        top_cat_row = conn.execute(
            f"""SELECT category, COUNT(*) AS c FROM large_files
                WHERE {base} GROUP BY category ORDER BY c DESC LIMIT 1"""
        ).fetchone()
        top_category = top_cat_row["category"] if top_cat_row else "-"

        return {
            "total_count": total_count,
            "total_size": total_size,
            "week_new_count": week_new,
            "top_category": top_category,
        }

    def category_distribution(self) -> List[dict]:
        rows = self.db.conn.execute(
            """SELECT category, COUNT(*) AS count, COALESCE(SUM(size),0) AS size
               FROM large_files WHERE deleted = 0 AND ignored = 0
               GROUP BY category ORDER BY size DESC"""
        ).fetchall()
        return [
            {"category": r["category"], "count": r["count"], "size": r["size"]}
            for r in rows
        ]

    def trend(self, period: str = "day", days: int = 30) -> List[dict]:
        """按时间粒度统计新增大文件的数量与体积。

        period: 'day' | 'week' | 'month'
        """
        fmt = {
            "day": "%Y-%m-%d",
            "week": "%Y-W%W",
            "month": "%Y-%m",
        }.get(period, "%Y-%m-%d")

        since = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")
        rows = self.db.conn.execute(
            f"""SELECT strftime('{fmt}', first_seen) AS bucket,
                       COUNT(*) AS count, COALESCE(SUM(size),0) AS size
                FROM large_files
                WHERE deleted = 0 AND first_seen >= ?
                GROUP BY bucket ORDER BY bucket ASC""",
            (since,),
        ).fetchall()
        return [
            {"bucket": r["bucket"], "count": r["count"], "size": r["size"]}
            for r in rows
        ]

    # ---------- 维护 ----------
    def cleanup_old(self, retention_days: int) -> int:
        """清理 first_seen 早于保留期的记录，返回删除条数。"""
        cutoff = (datetime.now() - timedelta(days=retention_days)).isoformat(timespec="seconds")
        cur = self.db.conn.execute(
            "DELETE FROM large_files WHERE first_seen < ?", (cutoff,)
        )
        self.db.conn.commit()
        return cur.rowcount

    def all_active_paths(self) -> List[str]:
        """返回当前未删除记录的所有路径，用于扫描对比。"""
        rows = self.db.conn.execute(
            "SELECT path FROM large_files WHERE deleted = 0"
        ).fetchall()
        return [r["path"] for r in rows]

    # ---------- 内部 ----------
    @staticmethod
    def _row_to_file(row) -> LargeFile:
        return LargeFile(
            id=row["id"],
            path=row["path"],
            size=row["size"],
            category=row["category"],
            first_seen=row["first_seen"],
            last_seen=row["last_seen"],
            discovered_by=row["discovered_by"],
            ignored=row["ignored"],
            deleted=row["deleted"],
        )
