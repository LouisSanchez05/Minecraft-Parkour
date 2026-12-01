#!/usr/bin/env bash
# From PowerShell: wsl -d Ubuntu-22.04 -- bash scripts/run_wsl.sh <command> [args...]
set -euo pipefail
cd "$(dirname "$0")/.."
source "$HOME/miniforge3/etc/profile.d/conda.sh"
conda activate minecraft-parkour
export LIBGL_ALWAYS_SOFTWARE=1
exec "$@"
