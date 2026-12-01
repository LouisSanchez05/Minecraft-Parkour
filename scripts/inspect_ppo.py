"""Inspect learning and deterministic evaluation without claiming generalization."""
import csv
import json
from pathlib import Path
from statistics import mean

root = Path('outputs/ppo_pilot_s0')
if (root / 'training.monitor.csv').exists():
    with (root / 'training.monitor.csv').open() as handle:
        next(handle)
        rows = list(csv.DictReader(handle))
    print('training episodes', len(rows))
    for label, subset in [('first10', rows[:10]), ('last10', rows[-10:])]:
        if subset:
            print(label, 'mean return', mean(float(r['r']) for r in subset),
                  'successes', sum(r['success'] == 'True' for r in subset),
                  'terminations', {reason: sum(r['termination_reason'] == reason for r in subset)
                                   for reason in ('success','fall','timeout','backend_terminated')})
if (root / 'progress.csv').exists():
    rows = list(csv.DictReader((root / 'progress.csv').open()))
    print('update records', len(rows))
    if rows: print('last update record', rows[-1])
