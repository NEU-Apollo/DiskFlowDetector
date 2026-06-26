#!/usr/bin/env bash
# 一键打包为 macOS .app
set -e
cd "$(dirname "$0")/.."

echo ">> 准备打包环境..."
uv pip install -e ".[build]"
# 强制锁定 setuptools<80：保留 pkg_resources 与 easy_install，py2app 0.28.x 在 3.9 上需要
uv pip install "setuptools<80"

echo ">> 清理旧构建..."
rm -rf build_scripts/build build_scripts/dist

echo ">> 执行 py2app 打包..."
.venv/bin/python build_scripts/setup.py py2app --dist-dir build_scripts/dist --bdist-base build_scripts/build

echo ""
echo ">> 完成！应用位于: build_scripts/dist/DiskFlowDetector.app"
echo ">> 双击启动，或拖入 /Applications。"
