"""文件相关工具：大小格式化、类型识别、路径处理。"""

from __future__ import annotations

import os

# 文件类型分类映射：扩展名 -> 类型
_EXT_CATEGORY = {
    # 视频
    "mp4": "视频", "mkv": "视频", "mov": "视频", "avi": "视频",
    "flv": "视频", "wmv": "视频", "webm": "视频", "m4v": "视频",
    "mpg": "视频", "mpeg": "视频", "ts": "视频",
    # 音频
    "mp3": "音频", "wav": "音频", "flac": "音频", "aac": "音频",
    "m4a": "音频", "ogg": "音频",
    # 镜像/安装包
    "dmg": "镜像/安装包", "iso": "镜像/安装包", "pkg": "镜像/安装包",
    "img": "镜像/安装包", "exe": "镜像/安装包", "msi": "镜像/安装包",
    # 压缩包
    "zip": "压缩包", "rar": "压缩包", "7z": "压缩包", "tar": "压缩包",
    "gz": "压缩包", "bz2": "压缩包", "xz": "压缩包", "tgz": "压缩包",
    # 磁盘/虚拟机镜像
    "vmdk": "虚拟机", "vdi": "虚拟机", "qcow2": "虚拟机", "vhd": "虚拟机",
    # 文档
    "pdf": "文档", "doc": "文档", "docx": "文档", "ppt": "文档",
    "pptx": "文档", "xls": "文档", "xlsx": "文档",
    # 数据/数据库
    "db": "数据库", "sqlite": "数据库", "sql": "数据库", "csv": "数据",
    # 图片
    "psd": "图片", "tiff": "图片", "raw": "图片", "png": "图片",
    "jpg": "图片", "jpeg": "图片",
}

# 基于路径关键字的分类（缓存、下载等）
_PATH_KEYWORDS = [
    ("/library/caches", "缓存"),
    ("/.cache", "缓存"),
    ("/downloads", "下载"),
    ("/library/developer", "开发工具"),
    ("/library/containers", "应用数据"),
    ("/library/application support", "应用数据"),
    ("/.docker", "Docker"),
    ("/library/logs", "日志"),
]


def human_size(num_bytes: int) -> str:
    """将字节数格式化为人类可读字符串。"""
    if num_bytes is None:
        return "0 B"
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB", "PB"):
        if abs(size) < 1024.0:
            if unit == "B":
                return f"{int(size)} {unit}"
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} EB"


def get_extension(path: str) -> str:
    """获取文件扩展名（小写，不含点）。"""
    _, ext = os.path.splitext(path)
    return ext.lower().lstrip(".")


def categorize(path: str) -> str:
    """根据路径与扩展名给文件分类。"""
    lower = path.lower()
    for keyword, category in _PATH_KEYWORDS:
        if keyword in lower:
            return category
    ext = get_extension(path)
    if ext in _EXT_CATEGORY:
        return _EXT_CATEGORY[ext]
    return "其他"


def expand_path(path: str) -> str:
    """展开 ~ 与环境变量，返回绝对路径。"""
    return os.path.abspath(os.path.expanduser(os.path.expandvars(path)))
