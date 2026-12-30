#!/usr/bin/env bash
# Recreate local environments without administrator privileges. Network required.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# Python 3.12 and pip are required. Dependencies and versions are pinned.
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock.txt
.venv/bin/python -m pip check

if [[ ! -x .Renv/bin/Rscript ]]; then
  mkdir -p .tools
  curl --fail --location --retry 2 \
    https://micro.mamba.pm/api/micromamba/linux-64/latest -o .tools/micromamba.tar.bz2
  tar -xjf .tools/micromamba.tar.bz2 -C .tools bin/micromamba
  MAMBA_ROOT_PREFIX="$ROOT/.tools/mamba" .tools/bin/micromamba create -y -p "$ROOT/.Renv" \
    -f environment/r-environment.yml
fi
if [[ ! -x .Renv/bin/Rscript ]]; then echo "R environment creation failed" >&2; exit 1; fi
PROJ_DATA="$ROOT/.Renv/share/proj" PATH="$ROOT/.Renv/bin:$PATH" \
  .Renv/bin/Rscript --vanilla scripts/install_r_packages.R
.venv/bin/python -m pip freeze > /tmp/socs-installed-python.txt
PROJ_DATA="$ROOT/.Renv/share/proj" .Renv/bin/Rscript --vanilla -e \
  'for (p in c("sp","spgwr","GWmodel","sf","terra","gstat","automap","jsonlite")) stopifnot(requireNamespace(p, quietly=TRUE)); cat("R spatial imports OK\n")'
