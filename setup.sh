#!/usr/bin/env bash
# One-time setup on your Mac:   cd /Volumes/Bishwa/ae203 && bash setup.sh
# Creates .venv/ here, installs packages, runs the tests and regenerates the
# results of both projects. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
"$PY" -c 'import sys; assert sys.version_info >= (3, 9)' \
  || { echo "Install Python 3.9+ (e.g. brew install python) and retry"; exit 1; }
[ -x .venv/bin/python ] || { echo "==> creating .venv"; "$PY" -m venv .venv; }
VPY="$PWD/.venv/bin/python"
echo "==> installing requirements"
"$VPY" -m pip install --upgrade pip -q
"$VPY" -m pip install -r requirements.txt -q

for proj in j79_afterburner ramjet_rj43; do
  echo; echo "==> $proj: tests"
  (cd "$proj" && "$VPY" -m pytest -q -p no:cacheprovider)
  echo "==> $proj: results"
  (cd "$proj" && "$VPY" scripts/run_analysis.py && "$VPY" scripts/enginesim_compare.py make)
done

if command -v node >/dev/null 2>&1; then
  echo "==> visualisations"
  node ramjet_rj43/visualization/ramjet-stand/build.mjs
  node ramjet_rj43/visualization/ramjet-stand/build.mjs --light
  node j79_afterburner/visualization/j79-stand/build.mjs
  node j79_afterburner/visualization/j79-stand/build.mjs --light
fi
echo; echo "Done. Activate with:  source .venv/bin/activate"
