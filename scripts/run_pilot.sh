#!/usr/bin/env bash
# Bounded development run; never starts the three final training seeds.
set -euo pipefail
PYTHONWARNINGS=ignore timeout --signal=INT --kill-after=30s 900s xvfb-run -a python -m parkour train --seed 0 --steps 4096 --config configs/ppo.json --output outputs/ppo_pilot_s0 > outputs/ppo_pilot_s0.log 2>&1
PYTHONWARNINGS=ignore timeout --signal=INT --kill-after=30s 600s xvfb-run -a python -m parkour evaluate --policy ppo --model outputs/ppo_pilot_s0/model.zip --episodes 10 --seed 0 --output outputs/ppo_pilot_s0_eval.csv > outputs/ppo_pilot_s0_eval.log 2>&1
mkdir -p docs/evidence/current/ppo_pilot_s0
cp outputs/ppo_pilot_s0/{metadata.json,config.json,status.json,architecture.txt,progress.csv,training.monitor.csv} docs/evidence/current/ppo_pilot_s0/
cp outputs/ppo_pilot_s0_eval.csv outputs/ppo_pilot_s0_eval.metadata.json docs/evidence/current/
python -m parkour summarize outputs/ppo_pilot_s0_eval.csv > docs/evidence/current/ppo_pilot_s0_summary.json
