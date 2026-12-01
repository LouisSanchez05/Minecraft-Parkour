#!/usr/bin/env bash
set -euo pipefail
PYTHONWARNINGS=ignore xvfb-run -a python -m scripts.trace_policy > outputs/pilot-trace.log 2>&1
python scripts/plot_pilot.py
python -m scripts.package_evidence
python scripts/inspect_ppo.py > docs/evidence/current/pilot_inspection.txt
cat docs/evidence/current/pilot_inspection.txt
python - <<'PY'
import csv, json
from collections import Counter
from pathlib import Path
rows = list(csv.DictReader(Path('docs/evidence/current/pilot_trajectory.csv').open()))
print('Diagnostic action counts:', Counter(r['action'] for r in rows))
print('Initial diagnostic sample:', rows[0])
print('Final diagnostic sample:', rows[-1])
print(Path('docs/evidence/current/artifacts.json').read_text())
PY
