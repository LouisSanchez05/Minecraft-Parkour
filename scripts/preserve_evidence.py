"""Copy compact historic evidence without changing the original Linux runs."""
from pathlib import Path
import shutil

source = Path.home() / 'minecraft-parkour' / 'outputs'
target = Path('docs/evidence/historical')
target.mkdir(parents=True, exist_ok=True)
for name in ('acceptance.json', 'random_s0.csv', 'random_s0.metadata.json',
             'scripted_live_demo_02.csv', 'scripted_live_demo_02.metadata.json',
             'runtime-lock.txt', 'environment.yml', 'smoke-launch.log', 'smoke-debug.log'):
    destination = target / name
    if not destination.exists():
        shutil.copy2(source / name, destination)
print('Historical evidence preserved at', target)
