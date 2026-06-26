"""SQLite 数据库连接封装与初始化。

使用线程局部连接保证多线程（监控线程 + Web 线程）下的安全访问。
"""

from __future__ import annotations

import os
import sqlite3
import threading

from ..utils.paths import resource_dir, user_data_dir, is_frozen

# 数据库默认路径：
#   打包模式 → 用户可写目录（.app 包内只读，不能写库）
#   开发模式 → 项目根 data/diskflow.db
if is_frozen():
    _DEFAULT_DB_PATH = os.path.join(user_data_dir(), "diskflow.db")
else:
    _DEFAULT_DB_PATH = os.path.join(resource_dir(), "data", "diskflow.db")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS large_files (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    path          TEXT NOT NULL UNIQUE,
    size          INTEGER NOT NULL,
    category      TEXT NOT NULL DEFAULT '其他',
    first_seen    TEXT NOT NULL,
    last_seen     TEXT NOT NULL,
    discovered_by TEXT NOT NULL DEFAULT 'scan',
    ignored       INTEGER NOT NULL DEFAULT 0,
    deleted       INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_lf_first_seen ON large_files(first_seen);
CREATE INDEX IF NOT EXISTS idx_lf_size       ON large_files(size);
CREATE INDEX IF NOT EXISTS idx_lf_category   ON large_files(category);
CREATE INDEX IF NOT EXISTS idx_lf_deleted    ON large_files(deleted);
"""


class Database:
    """SQLite 数据库封装，提供线程安全的连接。"""

    def __init__(self, db_path: str = _DEFAULT_DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._local = threading.local()
        self._init_lock = threading.Lock()
        self._init_schema()

    def _create_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    @property
    def conn(self) -> sqlite3.Connection:
        """获取当前线程的数据库连接。"""
        if getattr(self._local, "conn", None) is None:
            self._local.conn = self._create_connection()
        return self._local.conn

    def _init_schema(self) -> None:
        with self._init_lock:
            conn = self._create_connection()
            try:
                conn.executescript(_SCHEMA)
                conn.commit()
            finally:
                conn.close()

    def close(self) -> None:
        conn = getattr(self._local, "conn", None)
        if conn is not None:
            conn.close()
            self._local.conn = None
