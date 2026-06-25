#!/usr/bin/env bash
# DiskFlowDetector 开发环境启动脚本
set -e

cd "$(dirname "$0")"

# 确保虚拟环境存在
if [ ! -d ".venv" ]; then
  echo "创建虚拟环境..."
  uv venv --python 3.9
fi

# 同步依赖
echo "同步依赖..."
uv pip install -e . >/dev/null 2>&1 || uv pip install fastapi uvicorn pyyaml watchdog

# 启动应用（默认 GUI 菜单栏模式；可传 --headless 仅后台）
exec .venv/bin/python -m src.app "$@"
