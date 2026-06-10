#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-/root/miniconda3/bin/python}"

cd "$ROOT"

old_8010="$(lsof -tiTCP:8010 -sTCP:LISTEN -n -P 2>/dev/null || true)"
if [ -n "$old_8010" ]; then
  kill $old_8010 || true
  sleep 1
fi

(
  cd "$ROOT/dataEval"
  nohup "$PYTHON_BIN" -m uvicorn dataeval.api.app:app --host 0.0.0.0 --port 8010 > "$ROOT/dataeval-8010.log" 2> "$ROOT/dataeval-8010.err.log" &
)

old_5173="$(lsof -tiTCP:5173 -sTCP:LISTEN -n -P 2>/dev/null || true)"
if [ -n "$old_5173" ]; then
  kill $old_5173 || true
  sleep 1
fi

(
  cd "$ROOT/frontend"
  nohup npm run dev -- --host 0.0.0.0 --port 5173 > "$ROOT/frontend-5173.log" 2>&1 &
)

sleep 3
"$PYTHON_BIN" "$ROOT/scripts/check_quality_eval.py"
