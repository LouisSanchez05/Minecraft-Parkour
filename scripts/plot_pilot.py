"""Export training evidence; returns are not a substitute for completion rate."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

path = Path('outputs/ppo_pilot_s0/training.monitor.csv')
with path.open() as handle:
    next(handle)
    rows = list(csv.DictReader(handle))
steps = []
total = 0
for row in rows:
    total += int(row['l'])
    steps.append(total)
returns = [float(row['r']) for row in rows]
success = [int(row['success'] == 'True') for row in rows]
colors = ['#188452' if value else '#b54b40' for value in success]
rolling = [sum(success[max(0, i-9):i+1])/len(success[max(0, i-9):i+1])
           for i in range(len(rows))]
figure, axes = plt.subplots(2, 1, figsize=(8, 5), sharex=True, constrained_layout=True)
axes[0].scatter(steps, returns, c=colors, s=20)
axes[0].set_ylabel('Attempt return')
axes[0].set_title('Seed 0 development pilot: sampled training attempts')
axes[0].text(0.02, 0.95, 'Green: success; red: other outcome',
             transform=axes[0].transAxes, va='top', fontsize=9)
axes[1].plot(steps, rolling, color='#335b8e')
axes[1].set_ylabel('Trailing ≤10 attempts\ncompletion fraction')
axes[1].set_xlabel('Cumulative completed-attempt simulator actions')
axes[1].set_ylim(-0.02, 1.02)
for axis in axes: axis.grid(alpha=0.2)
figure.savefig('docs/evidence/current/pilot_learning.png', dpi=160)
