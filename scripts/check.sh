#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
python -m unittest discover -s tests -p 'test_*.py'
# Check both architectures. The runtime container itself builds on the HA host.
for arch in x86_64 aarch64; do
  uv pip compile unifi_mcp/requirements.txt --no-deps --only-binary=:all: --python-version 3.13 \
     --python-platform "${arch}-manylinux_2_36" --no-header --no-annotate --quiet
done
uvx pip-audit==2.10.1 -r unifi_mcp/requirements.txt --disable-pip --require-hashes --progress-spinner off
if [[ "${AUDIT_ONLY:-0}" == 1 ]]; then exit 0; fi
docker build --pull --tag unifi-mcp-test unifi_mcp
docker run --rm unifi-mcp-test python -c 'import run, aiounifi, unifi_network_mcp'
uv venv --python 3.14 .venv-ha
uv pip install --python .venv-ha/bin/python -r tests/ha-test.txt
export HA_PYTHON="$PWD/.venv-ha/bin/python"
uv venv --seed --python 3.13 .venv-app
export PATH="$PWD/.venv-app/bin:$PATH"
(cd unifi_mcp && sh install.sh)
(cd tests && python -B smoke.py)
