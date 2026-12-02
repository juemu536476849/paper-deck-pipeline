#!/usr/bin/env bash
# paper-deck-pipeline 一键安装（macOS / Linux）
# 用法： ./install.sh            ./install.sh --dry-run        ./install.sh --skills-dir ~/.codex/skills
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON:-}"
if [ -z "$PY" ]; then
  for c in python3 python; do
    if command -v "$c" >/dev/null 2>&1; then PY="$c"; break; fi
  done
fi
if [ -z "$PY" ]; then
  echo "找不到 python3。先装 Python ≥ 3.8：https://www.python.org/downloads/" >&2
  exit 1
fi

echo "使用解释器：$($PY -V 2>&1)"
exec "$PY" "$DIR/paper-deck-pipeline/install/install.py" "$@"
