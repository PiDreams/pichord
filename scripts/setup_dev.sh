#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

python -m venv .venv
if [ -f .venv/bin/activate ]; then
    source .venv/bin/activate
else
    source .venv/Scripts/activate
fi

python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
python -m pytest
echo "PiChord development environment ready."
