#!/usr/bin/env bash
# make_big_file.sh —— 在当前目录生成一个超过阈值的大文件，用于测试 DiskFlowDetector 的实时检测。
#
# 用法：
#   bash make_big_file.sh            # 在当前目录生成一个 6GB 的稀疏文件（瞬间完成，几乎不占真实磁盘）
#   bash make_big_file.sh 8          # 生成 8GB
#   bash make_big_file.sh 6 --real   # 生成 6GB 的“真实”文件（写入实际数据，会真正占用磁盘，较慢）
#
# 说明：
#   - 检测器读取的是文件逻辑大小（stat st_size），稀疏文件即可被识别为大文件，默认用稀疏方式最快。
#   - 监控范围默认是用户主目录(~)，请在 ~ 目录下（含其子目录）运行本脚本，实时事件才会被捕获。
#   - 生成后等待最多 30 秒（仪表盘自动刷新）即可在网页端看到，或点击“立即扫描”立刻刷新。

set -euo pipefail

SIZE_GB="${1:-6}"
MODE="${2:-}"

# 校验大小为正整数
if ! [[ "$SIZE_GB" =~ ^[0-9]+$ ]] || [ "$SIZE_GB" -lt 1 ]; then
    echo "错误：大小必须是正整数（单位 GB），例如：bash make_big_file.sh 6" >&2
    exit 1
fi

TS="$(date +%Y%m%d_%H%M%S)"
FILE="diskflow_test_${SIZE_GB}GB_${TS}.bin"
TARGET="$(pwd)/${FILE}"

echo "目标文件: ${TARGET}"
echo "目标大小: ${SIZE_GB} GB"

if [ "$MODE" = "--real" ]; then
    echo "模式: 真实写入（会实际占用磁盘，请耐心等待）..."
    # 用 dd 写入实际数据，逐 GB 写入便于观察进度
    dd if=/dev/zero of="$TARGET" bs=1m count=$((SIZE_GB * 1024)) status=progress 2>&1 | tail -1 || {
        echo "dd 写入失败" >&2; exit 1; }
else
    echo "模式: 稀疏文件（瞬间完成，几乎不占真实磁盘）"
    # 优先用 macOS 自带的 mkfile -n（创建稀疏文件，不写零）
    if command -v mkfile >/dev/null 2>&1; then
        mkfile -n "${SIZE_GB}g" "$TARGET"
    else
        # 兜底：用 dd seek 制造稀疏文件
        dd if=/dev/zero of="$TARGET" bs=1 count=0 seek="${SIZE_GB}G" 2>/dev/null
    fi
fi

# 输出实际大小确认
ACTUAL_BYTES="$(stat -f%z "$TARGET" 2>/dev/null || stat -c%s "$TARGET")"
echo "已生成，逻辑大小: ${ACTUAL_BYTES} 字节 ($((ACTUAL_BYTES / 1024 / 1024 / 1024)) GB)"
echo
echo "提示：测试完成后请删除该文件以释放空间："
echo "  rm -f \"$TARGET\""
