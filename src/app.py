"""DiskFlowDetector 应用入口与菜单栏托盘。

整合配置加载、监控调度器、FastAPI 服务器，并提供 macOS 菜单栏图标
（基于 PySide6 QSystemTrayIcon）。点击菜单项可打开 Web 界面、立即扫描或退出。

若 PySide6 未安装，则退化为纯后台 / headless 模式：
仍会启动监控与 Web 服务，并在控制台输出访问地址。
"""

from __future__ import annotations

import os
import sys
import signal
import threading
import webbrowser

from .config import get_settings
from .monitor import MonitorScheduler
from .api.server import create_app, APIServer
from .utils.port_utils import find_free_port

try:
    from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
    from PySide6.QtGui import QIcon, QAction, QPixmap, QPainter, QColor, QFont
    from PySide6.QtCore import Qt
    _GUI_AVAILABLE = True
except ImportError:  # pragma: no cover
    _GUI_AVAILABLE = False


class DiskFlowApp:
    """应用核心：编排监控、服务与界面。"""

    def __init__(self):
        self.settings = get_settings()
        self.scheduler = MonitorScheduler(self.settings)
        self.app_instance = create_app(
            self.settings, self.scheduler.dao, scheduler=self.scheduler
        )
        host = self.settings.host or "127.0.0.1"
        port = self.settings.port or find_free_port(host)
        self.server = APIServer(self.app_instance, host=host, port=port)

    @property
    def url(self) -> str:
        return self.server.url

    def start_backend(self) -> None:
        """启动监控调度器与 Web 服务。"""
        self.scheduler.start()
        self.server.start()
        print("=" * 56)
        print("  DiskFlowDetector 已启动")
        print(f"  Web 界面: {self.url}")
        print(f"  阈值: {self.settings.threshold_bytes / 1024 ** 3:.1f} GB")
        print(f"  监控目录: {', '.join(self.settings.scan_paths)}")
        print("=" * 56)

    def stop_backend(self) -> None:
        self.scheduler.stop()
        self.server.stop()

    def open_web(self) -> None:
        webbrowser.open(self.url)


def _create_tray_icon():
    """绘制一个简单的菜单栏图标（磁盘 + 流量指示）。"""
    pixmap = QPixmap(22, 22)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    # 磁盘圆盘
    painter.setBrush(QColor("#6366F1"))
    painter.setPen(QColor("#A78BFA"))
    painter.drawEllipse(2, 2, 18, 18)
    # 中心孔
    painter.setBrush(QColor("#0F172A"))
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(8, 8, 6, 6)
    painter.end()
    return QIcon(pixmap)


def run_gui() -> int:
    """以菜单栏 GUI 模式运行。"""
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    core = DiskFlowApp()
    core.start_backend()

    tray = QSystemTrayIcon(_create_tray_icon())
    tray.setToolTip("DiskFlowDetector - 磁盘空间流失检测")

    menu = QMenu()

    open_action = QAction("打开管理界面")
    open_action.triggered.connect(core.open_web)
    menu.addAction(open_action)

    scan_action = QAction("立即扫描")
    scan_action.triggered.connect(lambda: threading.Thread(
        target=core.scheduler.run_scan_now, daemon=True).start())
    menu.addAction(scan_action)

    menu.addSeparator()

    url_action = QAction(f"地址: {core.url}")
    url_action.setEnabled(False)
    menu.addAction(url_action)

    menu.addSeparator()

    quit_action = QAction("退出")

    def _quit():
        core.stop_backend()
        app.quit()

    quit_action.triggered.connect(_quit)
    menu.addAction(quit_action)

    tray.setContextMenu(menu)
    tray.activated.connect(
        lambda reason: core.open_web()
        if reason == QSystemTrayIcon.Trigger else None
    )
    tray.show()

    return app.exec()


def run_headless() -> int:
    """无 GUI 模式：仅启动后台监控与 Web 服务。"""
    core = DiskFlowApp()
    core.start_backend()
    print("\n[headless 模式] 未检测到 PySide6，已启动后台服务。")
    print("在浏览器中打开上面的地址即可使用，按 Ctrl+C 退出。\n")

    stop = threading.Event()

    def _handle(signum, frame):
        print("\n正在退出...")
        core.stop_backend()
        stop.set()

    signal.signal(signal.SIGINT, _handle)
    signal.signal(signal.SIGTERM, _handle)
    try:
        stop.wait()
    except KeyboardInterrupt:
        core.stop_backend()
    return 0


def main() -> int:
    """应用主入口。"""
    headless = "--headless" in sys.argv or not _GUI_AVAILABLE
    if headless:
        return run_headless()
    return run_gui()


if __name__ == "__main__":
    sys.exit(main())
