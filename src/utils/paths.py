"""运行环境路径解析：兼容「开发模式」与「py2app 打包(.app)模式」。

打包成 .app 后，源码被搬进 .app 包内，依赖 __file__ 反推的相对路径全部失效，
且 .app 拖入 /Applications 后包内为只读，不能写数据库/配置。这里统一区分：

- 只读资源（web 静态文件、内置默认配置）：
    开发模式在源码目录；打包模式在 .app/Contents/Resources
    （py2app 会设置环境变量 RESOURCEPATH 指向该目录）。
- 可写数据（SQLite 数据库、用户配置）：
    一律放用户可写目录 ~/Library/Application Support/DiskFlowDetector，
    避免写入只读的 .app 包内导致失败。
"""

from __future__ import annotations

import os
import sys

APP_NAME = "DiskFlowDetector"


def is_frozen() -> bool:
    """是否运行于 py2app 打包后的 .app 中。"""
    return bool(getattr(sys, "frozen", False))


def resource_dir() -> str:
    """只读资源根目录。

    - 打包模式：.app/Contents/Resources
    - 开发模式：项目根目录（src 的上一级）
    """
    if is_frozen():
        res = os.environ.get("RESOURCEPATH")
        if res:
            return res
        # 兜底：可执行文件位于 .app/Contents/MacOS/，Resources 为其同级目录
        return os.path.normpath(
            os.path.join(os.path.dirname(sys.executable), "..", "Resources")
        )
    # 开发模式：本文件位于 src/utils/paths.py，项目根为上三级目录
    return os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )


def user_data_dir() -> str:
    """用户可写数据目录，不存在则创建。

    ~/Library/Application Support/DiskFlowDetector
    """
    path = os.path.join(
        os.path.expanduser("~/Library/Application Support"), APP_NAME
    )
    os.makedirs(path, exist_ok=True)
    return path
