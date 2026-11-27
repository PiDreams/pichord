#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

if [ -x .venv/bin/python ]; then
    exec .venv/bin/python run.py "$@"
fi

if [ -x .venv/Scripts/python.exe ]; then
    exec .venv/Scripts/python.exe run.py "$@"
fi

exec python run.py "$@"
