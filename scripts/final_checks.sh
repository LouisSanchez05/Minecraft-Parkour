#!/usr/bin/env bash
set -euo pipefail
mkdir -p docs/evidence/current
PYTHONWARNINGS=ignore python -m unittest discover -s tests -v > docs/evidence/current/tests.txt 2>&1
tail -5 docs/evidence/current/tests.txt
python -m compileall -q parkour tests scripts
python -m pip check > docs/evidence/current/pip-check.txt
python -m pip freeze > docs/evidence/current/training-lock.txt
python -m parkour --help > /dev/null
python -m parkour train --help > /dev/null
python -m scripts.package_evidence
python - <<'PY'
from parkour.__main__ import require_acceptance, fingerprint
require_acceptance()
print('Training gate passes with current fingerprint:', fingerprint())
PY
python scripts/inspect_ppo.py
git -c core.autocrlf=true diff --check
git -c core.autocrlf=true diff --stat
git -c core.autocrlf=true status --short
