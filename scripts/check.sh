#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

if [ -x .venv/bin/python ]; then
    PYTHON=.venv/bin/python
else
    PYTHON=.venv/Scripts/python.exe
fi

"$PYTHON" -m pytest
"$PYTHON" -m ruff check app tests
"$PYTHON" -m ruff format --check app tests
