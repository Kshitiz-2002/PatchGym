#!/bin/sh
# Everything CI checks except the Docker jobs. Pass extra arguments on to pytest.
set -e
PY=python
[ -x .venv/Scripts/python ] && PY=.venv/Scripts/python
[ -x .venv/bin/python ] && PY=.venv/bin/python
$PY -m ruff check .
$PY -m ruff format --check .
$PY -m mypy
$PY -m pytest -q -m "not docker" "$@"
