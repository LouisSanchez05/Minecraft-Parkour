"""Read-only progress report, including reset timings when a run is incomplete."""
from pathlib import Path
import csv
import json
import time

print(time.ctime())
for name in ('current-smoke.log', 'current_random.log', 'current_scripted.log',
             'ppo_pilot_s0.log', 'ppo_pilot_s0_eval.log'):
    path = Path('outputs') / name
    if path.exists():
        print(name, path.stat().st_size, path.read_text(errors='replace')[-2200:])
for path in Path('outputs').glob('current_*.csv'):
    rows = list(csv.DictReader(path.open()))
    print(path.name, 'recorded', len(rows))
    if rows:
        print('last', rows[-1])
        print('mean reset seconds', sum(float(r['reset_wall_seconds']) for r in rows)/len(rows))
for path in (Path('outputs/acceptance.json'), Path('outputs/ppo_pilot_s0/status.json')):
    if path.exists(): print(path, path.read_text())
