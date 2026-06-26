"""py2app 打包脚本。

用法（在项目根目录）：
    uv pip install py2app
    .venv/bin/python build_scripts/setup.py py2app

生成的 .app 位于 build_scripts/dist/DiskFlowDetector.app
"""

import os
import sys
from setuptools import setup
from setuptools.dist import Distribution

# 项目根目录
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)


class _Py2AppDistribution(Distribution):
    """打包时 setuptools 会自动读取项目根目录的 pyproject.toml，把
    [project].dependencies 映射成 install_requires；而 py2app 0.28.x 一旦
    检测到 install_requires 就直接 raise "install_requires is no longer
    supported" 中止打包。这里在配置解析完成后清空它，使打包不受影响。
    """

    def parse_config_files(self, *args, **kwargs):
        super().parse_config_files(*args, **kwargs)
        self.install_requires = []

# 入口用瘦启动器（launcher.py）而非 src/app.py：py2app 会把入口作为顶层
# __main__ 运行，而 app.py 使用包内相对导入，直接作入口会触发
# "attempted relative import with no known parent package"。
APP = [os.path.join(_ROOT, "build_scripts", "launcher.py")]

DATA_FILES = [
    # 目标目录用 ""（Resources 根），py2app 会按目录名复制为 Resources/web，
    # 避免写成 "web" 时产生的嵌套 Resources/web/web。
    ("", [os.path.join(_ROOT, "src", "web")]),
    ("config", [os.path.join(_ROOT, "config", "config.yaml")]),
]

OPTIONS = {
    "argv_emulation": False,
    # anyio 在运行时用 importlib 动态导入后端 anyio._backends.asyncio，
    # py2app 静态扫描发现不了，必须把整个 anyio 显式打包，
    # 否则首个请求即报 "No module named 'anyio._backends'"。
    "packages": ["fastapi", "uvicorn", "starlette", "pydantic", "watchdog", "yaml", "anyio"],
    "includes": ["src", "src.app", "src.api", "src.monitor", "src.storage", "src.config", "src.utils"],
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
    distclass=_Py2AppDistribution,
)
