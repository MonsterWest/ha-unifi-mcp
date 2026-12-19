#!/bin/sh
set -eu
wheels=$(mktemp -d)
trap 'rm -rf "$wheels"' EXIT
python -m pip download --no-cache-dir --disable-pip-version-check --require-hashes --no-deps --only-binary=:all: --dest "$wheels" -r requirements.txt
python prepare_wheels.py "$wheels"
python -m pip install --no-index --no-cache-dir "$wheels"/*.whl
python -m pip check
if grep -q '^aiounifi==95 ' requirements.txt; then
    python -c 'from importlib.util import find_spec; assert find_spec("orjson") is None'
fi
