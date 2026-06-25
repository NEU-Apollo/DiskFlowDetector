"""端口分配工具。"""

from __future__ import annotations

import socket


def find_free_port(host: str = "127.0.0.1", start: int = 8000, end: int = 9000) -> int:
    """在 [start, end) 范围内查找一个可用端口，找不到则由系统随机分配。"""
    for port in range(start, end):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind((host, port))
                return port
            except OSError:
                continue
    # 回退：让操作系统分配任意可用端口
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((host, 0))
        return sock.getsockname()[1]
