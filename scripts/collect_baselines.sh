#!/usr/bin/env bash
set -euo pipefail
mkdir -p docs/evidence/current
cp outputs/acceptance.json docs/evidence/current/acceptance.json
for policy in random scripted; do
  PYTHONWARNINGS=ignore xvfb-run -a python -u -m parkour evaluate --policy "$policy" --episodes 10 --seed 0 --output "outputs/current_${policy}_s0.csv" > "outputs/current_${policy}.log" 2>&1
  cp "outputs/current_${policy}_s0.csv" "outputs/current_${policy}_s0.metadata.json" docs/evidence/current/
  python -m parkour summarize "outputs/current_${policy}_s0.csv" > "docs/evidence/current/current_${policy}_s0_summary.json"
done
