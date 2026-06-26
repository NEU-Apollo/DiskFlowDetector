"""FastAPI 应用工厂与服务器封装。

同时提供 REST API 与前端静态文件服务，可在独立线程中运行 uvicorn。
"""

from __future__ import annotations

import os
import threading

import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .routes import router
from ..config import Settings, get_settings
from ..storage import Database, LargeFileDAO
from ..utils.paths import resource_dir, is_frozen

# 静态资源目录：打包模式在 .app/Contents/Resources/web，开发模式在 src/web
if is_frozen():
    _WEB_DIR = os.path.join(resource_dir(), "web")
else:
    _WEB_DIR = os.path.join(resource_dir(), "src", "web")


def create_app(settings: Settings, dao: LargeFileDAO, scheduler=None) -> FastAPI:
    """创建 FastAPI 应用实例。"""
    app = FastAPI(title="DiskFlowDetector", version="0.1.0", docs_url="/api/docs")
    app.state.settings = settings
    app.state.dao = dao
    app.state.scheduler = scheduler

    app.include_router(router)

    # 静态资源（CSS/JS）
    if os.path.isdir(_WEB_DIR):
        app.mount("/static", StaticFiles(directory=_WEB_DIR), name="static")

    @app.get("/")
    def index():
        idx = os.path.join(_WEB_DIR, "index.html")
        if os.path.exists(idx):
            return FileResponse(idx)
        return {"message": "DiskFlowDetector API is running", "docs": "/api/docs"}

    @app.get("/settings")
    def settings_page():
        page = os.path.join(_WEB_DIR, "settings.html")
        if os.path.exists(page):
            return FileResponse(page)
        return {"message": "settings page not found"}

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app


class APIServer:
    """在后台线程运行的 uvicorn 服务器封装。"""

    def __init__(self, app: FastAPI, host: str = "127.0.0.1", port: int = 8000):
        self.host = host
        self.port = port
        config = uvicorn.Config(app, host=host, port=port, log_level="warning")
        self._server = uvicorn.Server(config)
        self._thread: threading.Thread | None = None

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def start(self) -> None:
        self._thread = threading.Thread(
            target=self._server.run, name="uvicorn", daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        self._server.should_exit = True
        if self._thread is not None:
            self._thread.join(timeout=5)


def build_standalone_app() -> FastAPI:
    """便于测试/独立运行：自行构建依赖。"""
    settings = get_settings()
    db = Database()
    dao = LargeFileDAO(db)
    return create_app(settings, dao)
