#!/usr/bin/env bash
set -u
source ~/miniforge3/etc/profile.d/conda.sh
conda activate minecraft-parkour
python -m parkour doctor
cat ~/minecraft-parkour/outputs/acceptance.json
cat ~/minecraft-parkour/outputs/*.csv
tail -60 ~/minecraft-parkour/outputs/smoke-debug.log
tail -40 ~/minecraft-parkour/outputs/smoke-launch.log
diff -qr parkour ~/minecraft-parkour/parkour
python - <<'PY'
import importlib.util
for name in ('pypdf', 'PyPDF2', 'stable_baselines3'):
    print(name, importlib.util.find_spec(name))
PY
