"""py2app 打包脚本。

用法（在项目根目录）：
    uv pip install py2app
    .venv/bin/python build_scripts/setup.py py2app

生成的 .app 位于 build_scripts/dist/DiskFlowDetector.app
"""

import os
import sys
from setuptools import setup

# 项目根目录
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

APP = [os.path.join(_ROOT, "src", "app.py")]

DATA_FILES = [
    ("web", [os.path.join(_ROOT, "src", "web")]),
    ("config", [os.path.join(_ROOT, "config", "config.yaml")]),
]

OPTIONS = {
    "argv_emulation": False,
    "packages": ["fastapi", "uvicorn", "starlette", "pydantic", "watchdog", "yaml"],
    "includes": ["src", "src.api", "src.monitor", "src.storage", "src.config", "src.utils"],
    "plist": {
        "CFBundleName": "DiskFlowDetector",
        "CFBundleDisplayName": "DiskFlowDetector",
        "CFBundleIdentifier": "com.diskflowdetector.app",
        "CFBundleVersion": "0.1.0",
        "CFBundleShortVersionString": "0.1.0",
        # 菜单栏应用：不在 Dock 显示
        "LSUIElement": True,
        "NSHumanReadableCopyright": "DiskFlowDetector",
    },
}

setup(
    name="DiskFlowDetector",
    app=APP,
    data_files=DATA_FILES,
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
)
