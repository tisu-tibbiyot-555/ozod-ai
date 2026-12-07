#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONUTF8=1
if [ ! -x .venv/bin/python ]; then
  python3 -c 'import sys; sys.exit(0 if sys.version_info[:2] >= (3,11) else 1)'
  python3 -m venv .venv
fi
.venv/bin/python -c 'import sys; sys.exit(0 if sys.version_info[:2] >= (3,11) else 1)'
.venv/bin/python -m pip install -r requirements-documents.txt
.venv/bin/python cli.py doctor
