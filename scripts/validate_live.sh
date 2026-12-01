#!/usr/bin/env bash
set -euo pipefail
mkdir -p docs/evidence/current outputs
PYTHONWARNINGS=ignore python -m unittest discover -s tests -v > docs/evidence/current/tests.txt 2>&1
tail -5 docs/evidence/current/tests.txt
PYTHONWARNINGS=ignore xvfb-run -a python -m parkour smoke > outputs/current-smoke.log 2>&1
cp outputs/acceptance.json docs/evidence/current/acceptance.json
cat docs/evidence/current/acceptance.json
for policy in random scripted; do
  PYTHONWARNINGS=ignore xvfb-run -a python -m parkour evaluate --policy "$policy" --episodes 10 --seed 0 --output "outputs/current_${policy}_s0.csv" > "outputs/current_${policy}.log" 2>&1
  cp "outputs/current_${policy}_s0.csv" "outputs/current_${policy}_s0.metadata.json" docs/evidence/current/
  python -m parkour summarize "outputs/current_${policy}_s0.csv" > "docs/evidence/current/${policy}_summary.json"
done
