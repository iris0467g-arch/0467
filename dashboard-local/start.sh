#!/usr/bin/env sh
# 本地科研工作台启动器（macOS / Linux）
set -e
cd "$(dirname "$0")"

if command -v python3 >/dev/null 2>&1; then
  PY=python3
elif command -v python >/dev/null 2>&1; then
  PY=python
else
  echo "[错误] 未找到 python3 / python，请先安装 Python 3.10+" >&2
  exit 1
fi

echo "[1/2] 完整性检查..."
if ! "$PY" -I -B server.py --check; then
  echo "[错误] 完整性检查未通过，原因见上方 FAIL 行。" >&2
  exit 1
fi

echo "[2/2] 启动工作台 http://127.0.0.1:18762 ..."
exec "$PY" -I -B server.py --open