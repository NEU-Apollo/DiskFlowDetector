"""配置加载与管理。

负责从 config/config.yaml 读取配置，提供线程安全的读取与动态更新，
并支持将更新后的配置写回文件持久化。
"""

from __future__ import annotations

import os
import threading
from dataclasses import dataclass, field
from typing import List

import yaml

from ..utils.paths import resource_dir, user_data_dir, is_frozen

# 配置文件路径：
#   打包模式 → 写到用户可写目录（.app 包内只读），首次运行从内置默认配置播种；
#   开发模式 → 直接读写项目根 config/config.yaml。
if is_frozen():
    _DEFAULT_CONFIG_PATH = os.path.join(user_data_dir(), "config.yaml")
    _BUNDLED_CONFIG_PATH = os.path.join(resource_dir(), "config", "config.yaml")
else:
    _DEFAULT_CONFIG_PATH = os.path.join(resource_dir(), "config", "config.yaml")
    _BUNDLED_CONFIG_PATH = _DEFAULT_CONFIG_PATH

_DEFAULT_EXCLUDES = [
    "/System", "/private/var", "/Library", "/usr", "/bin",
    "/sbin", "/dev", "/Volumes", ".git", "node_modules", ".Trash",
]


@dataclass
class Settings:
    """运行时配置对象。"""

    threshold_bytes: int = 5 * 1024 ** 3
    scan_paths: List[str] = field(default_factory=lambda: ["~"])
    exclude_paths: List[str] = field(default_factory=lambda: list(_DEFAULT_EXCLUDES))
    scan_interval_seconds: int = 3600
    retention_days: int = 30
    host: str = "127.0.0.1"
    port: int = 0

    _path: str = field(default=_DEFAULT_CONFIG_PATH, repr=False)
    _lock: threading.RLock = field(default_factory=threading.RLock, repr=False)

    # ---------- 加载 / 保存 ----------
    @classmethod
    def load(cls, path: str = _DEFAULT_CONFIG_PATH) -> "Settings":
        """从 YAML 文件加载配置，缺省字段使用默认值。

        打包模式下若用户配置尚不存在（首次运行），回退读取 .app 内置的默认
        配置作为初始值；但最终 _path 仍指向用户可写路径，后续保存写到用户目录。
        """
        data = {}
        read_path = path
        if not os.path.exists(read_path) and os.path.exists(_BUNDLED_CONFIG_PATH):
            read_path = _BUNDLED_CONFIG_PATH
        if os.path.exists(read_path):
            with open(read_path, "r", encoding="utf-8") as fp:
                data = yaml.safe_load(fp) or {}
        inst = cls(
            threshold_bytes=int(data.get("threshold_bytes", 5 * 1024 ** 3)),
            scan_paths=list(data.get("scan_paths", ["~"])),
            exclude_paths=list(data.get("exclude_paths", list(_DEFAULT_EXCLUDES))),
            scan_interval_seconds=int(data.get("scan_interval_seconds", 3600)),
            retention_days=int(data.get("retention_days", 30)),
            host=str(data.get("host", "127.0.0.1")),
            port=int(data.get("port", 0)),
        )
        inst._path = path
        return inst

    def save(self) -> None:
        """将当前配置写回 YAML 文件（不含私有字段）。"""
        with self._lock:
            data = self.to_dict()
            os.makedirs(os.path.dirname(self._path), exist_ok=True)
            with open(self._path, "w", encoding="utf-8") as fp:
                yaml.safe_dump(data, fp, allow_unicode=True, sort_keys=False)

    def to_dict(self) -> dict:
        """转为可序列化字典（仅公共配置字段）。"""
        with self._lock:
            return {
                "threshold_bytes": self.threshold_bytes,
                "scan_paths": list(self.scan_paths),
                "exclude_paths": list(self.exclude_paths),
                "scan_interval_seconds": self.scan_interval_seconds,
                "retention_days": self.retention_days,
                "host": self.host,
                "port": self.port,
            }

    def update(self, **kwargs) -> None:
        """动态更新允许的配置字段并持久化。"""
        allowed = {
            "threshold_bytes", "scan_paths", "exclude_paths",
            "scan_interval_seconds", "retention_days", "host", "port",
        }
        with self._lock:
            for key, value in kwargs.items():
                if key in allowed and value is not None:
                    setattr(self, key, value)
            self.save()


_settings_singleton: "Settings | None" = None
_singleton_lock = threading.Lock()


def get_settings(path: str = _DEFAULT_CONFIG_PATH) -> Settings:
    """获取全局配置单例。"""
    global _settings_singleton
    if _settings_singleton is None:
        with _singleton_lock:
            if _settings_singleton is None:
                _settings_singleton = Settings.load(path)
    return _settings_singleton
