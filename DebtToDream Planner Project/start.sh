#!/usr/bin/env bash
# DebtToDream Planner - start script for macOS / Linux
# Developer: Syed Abue Tayeb Al-Zeyed
#   ./start.sh          normal mode
#   ./start.sh --demo   demo mode
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3.12}"
command -v "$PY" >/dev/null 2>&1 || PY=python3
[ -x .venv/bin/python ] || "$PY" -m venv .venv
if [ ! -f .venv/.deps-1.1.0 ]; then
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements.txt
  touch .venv/.deps-1.1.0
fi
if [ ! -f .env ]; then
  if [ "${1:-}" = "--demo" ]; then .venv/bin/python tools/make_env.py --demo; else .venv/bin/python tools/make_env.py; fi
fi
exec .venv/bin/python tools/run_server.py
