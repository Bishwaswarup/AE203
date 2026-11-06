#!/usr/bin/env bash
# One-time setup:  bash setup.sh   (creates .venv, installs, tests, runs the ramjet analysis)
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
[ -x .venv/bin/python ] || "$PY" -m venv .venv
VPY="$PWD/.venv/bin/python"
"$VPY" -m pip install --upgrade pip -q
"$VPY" -m pip install -r requirements.txt -q
(cd ramjet_rj43 && "$VPY" -m pytest -q -p no:cacheprovider && "$VPY" scripts/run_analysis.py)
echo "Done. Activate with:  source .venv/bin/activate"
