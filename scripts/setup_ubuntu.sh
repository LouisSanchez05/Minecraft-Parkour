#!/usr/bin/env bash
# Run inside Ubuntu 22.04: bash scripts/setup_ubuntu.sh
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "$(uname -s)" != "Linux" ]]; then
  echo 'Run this script inside Ubuntu/WSL, not PowerShell.' >&2
  exit 1
fi
sudo apt-get update
sudo apt-get install -y openjdk-8-jdk build-essential git unzip xvfb xauth \
  libgl1-mesa-dri libgl1-mesa-glx curl ca-certificates
# Bootstrap Conda locally if it is not already installed in this Linux account.
if ! command -v conda >/dev/null 2>&1; then
  if [[ -f "$HOME/miniforge3/etc/profile.d/conda.sh" ]]; then
    source "$HOME/miniforge3/etc/profile.d/conda.sh"
  else
    if [[ -e "$HOME/miniforge3" ]]; then
      echo 'Existing ~/miniforge3 is incomplete; inspect it before retrying.' >&2
      exit 1
    fi
    mkdir -p .runtime
    # Checksum assets use versioned filenames; unversioned installer aliases
    # do not have matching .sha256 assets. Pin both downloads to one release.
    miniforge_version='26.9.4-2'
    installer="Miniforge3-${miniforge_version}-Linux-$(uname -m).sh"
    release="https://github.com/conda-forge/miniforge/releases/download/${miniforge_version}"
    curl -fL --retry 3 "$release/$installer" -o ".runtime/$installer"
    curl -fL --retry 3 "$release/$installer.sha256" -o ".runtime/$installer.sha256"
    (cd .runtime && sha256sum -c "$installer.sha256")
    bash ".runtime/$installer" -b -p "$HOME/miniforge3"
    source "$HOME/miniforge3/etc/profile.d/conda.sh"
    conda init bash
  fi
fi
source "$(conda info --base)/etc/profile.d/conda.sh"
if ! conda run -n minecraft-parkour python --version >/dev/null 2>&1; then
  conda create -n minecraft-parkour python=3.8 -y
fi
conda activate minecraft-parkour
python -c 'import sys; assert sys.version_info[:2] == (3, 8), "Expected Python 3.8"'
java8_compiler="$(find /usr/lib/jvm -path '*/java-8-*/bin/javac' -print -quit)"
if [[ -z "$java8_compiler" ]]; then
  echo 'Could not locate Java 8 javac under /usr/lib/jvm.' >&2
  exit 1
fi
export JAVA_HOME="$(dirname "$(dirname "$java8_compiler")")"
export PATH="$JAVA_HOME/bin:$PATH"
mkdir -p outputs
# Persist Java selection for this Conda environment only.
mkdir -p "$CONDA_PREFIX/etc/conda/activate.d"
printf 'export JAVA_HOME=%q\nexport PATH="$JAVA_HOME/bin:$PATH"\n' "$JAVA_HOME" \
  > "$CONDA_PREFIX/etc/conda/activate.d/parkour-java.sh"
python -m pip install 'pip==23.3.2' 'setuptools==65.5.0' 'wheel==0.38.4'
python -m pip install -v -r requirements-runtime.txt 2>&1 | tee outputs/install.log
python -m pip check
python -m pip freeze > outputs/runtime-lock.txt
conda env export > outputs/environment.yml
python -m parkour doctor
echo 'Next: xvfb-run -a python -m parkour smoke'

