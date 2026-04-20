#!/bin/bash
# Codex History Sync Tool - macOS 启动脚本

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_CMD="python3"

# 检查 Python
if ! command -v $PYTHON_CMD &> /dev/null; then
    osascript -e 'display alert "Python 3 未安装" message "请先安装 Python 3.7 或更高版本"'
    exit 1
fi

# 启动 GUI
cd "$SCRIPT_DIR"
exec $PYTHON_CMD launch_ui.py
