"""Preserve compact current outputs and checksum separately stored artifacts."""
import hashlib
import json
from pathlib import Path
import shutil
from parkour.__main__ import summarize, fingerprint

target = Path('docs/evidence/current')
target.mkdir(parents=True, exist_ok=True)
for path in Path('outputs').glob('*.csv'):
    if path.name.startswith(('current_', 'ppo_pilot_')):
        shutil.copy2(path, target / path.name)
        meta = path.with_suffix('.metadata.json')
        if meta.exists(): shutil.copy2(meta, target / meta.name)
        result = summarize(path)
        (target / (path.stem + '_summary.json')).write_text(json.dumps(result, indent=2))
for path in Path('docs/evidence/historical').glob('*.csv'):
    result = summarize(path)
    (target / ('historical_' + path.stem + '_summary.json')).write_text(json.dumps(result, indent=2))
root = Path('outputs/ppo_pilot_s0')
if root.exists():
    dest = target / root.name
    dest.mkdir(exist_ok=True)
    for name in ('metadata.json','config.json','status.json','architecture.txt',
                 'progress.csv','training.monitor.csv','error.txt'):
        path = root / name
        if path.exists(): shutil.copy2(path, dest / name)
artifacts = []
for path in root.glob('*.zip'):
    artifacts.append(dict(path=path.as_posix(), bytes=path.stat().st_size,
                          sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
(target / 'artifacts.json').write_text(json.dumps(dict(code_sha256=fingerprint(),
    models=artifacts, external_download_url=None), indent=2))
if Path('outputs/acceptance.json').exists():
    shutil.copy2('outputs/acceptance.json', target / 'acceptance.json')
