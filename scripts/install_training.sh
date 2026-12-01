#!/usr/bin/env bash
set -euo pipefail
mkdir -p outputs
python -m pip install torch==1.13.1+cpu --index-url https://download.pytorch.org/whl/cpu > outputs/training-install.log 2>&1
python -m pip install -r requirements-training.txt >> outputs/training-install.log 2>&1
python -m pip check | tee docs/evidence/current/pip-check.txt
python -m pip freeze > docs/evidence/current/training-lock.txt
if command -v pdftotext >/dev/null; then
  for pdf in /mnt/c/Personal/Fall2026/AI/slides_export/Lec{7,9,10,16,17,19}*.pdf /mnt/c/Personal/Fall2026/AI/*proposal.pdf; do
    pdftotext -layout "$pdf" "outputs/$(basename "$pdf" .pdf).txt"
  done
fi
