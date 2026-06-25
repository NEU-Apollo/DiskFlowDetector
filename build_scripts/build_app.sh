#!/usr/bin/env bash
# 一键打包为 macOS .app
set -e
cd "$(dirname "$0")/.."

echo ">> 准备打包环境..."
uv pip install -e ".[build]"

echo ">> 清理旧构建..."
rm -rf build_scripts/build build_scripts/dist

echo ">> 执行 py2app 打包..."
.venv/bin/python build_scripts/setup.py py2app --dist-dir build_scripts/dist --bdist-base build_scripts/build

echo ""
echo ">> 完成！应用位于: build_scripts/dist/DiskFlowDetector.app"
echo ">> 双击启动，或拖入 /Applications。"
