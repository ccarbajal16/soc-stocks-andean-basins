#!/usr/bin/env python3
"""Cross-platform local entry point for the SOCS workflow (Python 3.12)."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
R_LIBRARY = ROOT / ".Rlibrary"


def run(args, env=None):
    subprocess.run([str(arg) for arg in args], cwd=ROOT, env=env, check=True)


def setup_python():
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError("Run setup with Python 3.12.")
    if not PYTHON.exists():
        if VENV.exists():
            raise RuntimeError("Existing .venv is not usable on this OS. Rename it and recreate the environment.")
        venv.EnvBuilder(with_pip=True).create(VENV)
    run([PYTHON, "-m", "pip", "install", "--only-binary=:all:", "-r", "requirements.lock.txt"])
    run([PYTHON, "-m", "pip", "install", "--no-deps", "-e", "."])
    run([PYTHON, "-m", "pip", "check"])


def python(*args, env=None):
    if not PYTHON.is_file():
        raise RuntimeError("Python environment is missing; run setup-python first.")
    run([PYTHON, *args], env)


def r(*args, rscript=None):
    configured = rscript or os.environ.get("SOCS_RSCRIPT") or "Rscript"
    executable = shutil.which(configured)
    if executable is None:
        raise RuntimeError("Rscript not found. Install native R or pass --rscript with its full path.")
    R_LIBRARY.mkdir(exist_ok=True)
    env = dict(os.environ, R_LIBS_USER=str(R_LIBRARY))
    # Let the native R geospatial packages select their own matching PROJ data.
    # Do not set Linux-specific .Renv/share/proj for other platforms.
    run([executable, "--vanilla", *args], env=env)


COMMANDS = (
    "setup", "setup-python", "setup-r", "extract-data", "verify-data", "prepare",
    "test", "test-python", "test-r", "ml-smoke", "ml-full", "spatial-smoke",
    "spatial-tables", "spatial-torobamba", "spatial-coata", "compare", "release-code",
)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("--input-root", type=Path, default=ROOT / "data/raw",
                        help="Extracted Zenodo data directory (default: data/raw)")
    parser.add_argument("--archive", type=Path, help="Downloaded data archive; extract-data only")
    parser.add_argument("--rscript", help="Native Rscript executable; alternatively set SOCS_RSCRIPT")
    parser.add_argument("--block-rows", type=int, default=256)
    opts = parser.parse_args(argv)
    command = opts.command
    raw = opts.input_root.resolve()
    if opts.block_rows < 1:
        parser.error("--block-rows must be positive")
    if command == "extract-data":
        if opts.archive is None:
            parser.error("extract-data requires --archive")
        run([sys.executable, "scripts/extract_data.py", "--archive", opts.archive.resolve(), "--root", raw])
    if command == "verify-data":
        run([sys.executable, "scripts/verify_data.py", "--root", raw])
    if command in ("setup", "setup-python"):
        setup_python()
    if command in ("setup", "setup-r"):
        r("scripts/setup_r_native.R", rscript=opts.rscript)
    if command == "prepare":
        python("-m", "socs", "prepare", "--input-root", raw, "--output-root", "data/derived", "--basin", "all")
    if command in ("test", "test-python"):
        python("-m", "pytest", "-q", "-ra", env=dict(os.environ, SOCS_INPUT_ROOT=str(raw)))
    if command in ("test", "test-r", "spatial-smoke"):
        r("tests/r/test_spatial.R", rscript=opts.rscript)
    if command in ("ml-smoke", "ml-full"):
        python("-m", "socs", "ml", "--input-root", "data/derived", "--output-root", "outputs/ml",
               "--basin", "all", "--model", "all", "--profile", command.removeprefix("ml-"), "--jobs", "1")
    if command in ("spatial-tables", "spatial-torobamba", "spatial-coata"):
        tables = command == "spatial-tables"
        basins = ("torobamba", "coata") if tables else (command.removeprefix("spatial-"),)
        for basin in basins:
            args = ["scripts/run_spatial.R", "--input", f"data/derived/{basin}",
                    "--output", f"outputs/{'spatial-tables' if tables else 'spatial'}/{basin}",
                    "--method", "all", "--profile", "full", "--block-rows", str(opts.block_rows)]
            if tables:
                args.append("--skip-raster")
            r(*args, rscript=opts.rscript)
    if command == "compare":
        python("scripts/compare_results.py")
    if command == "release-code":
        python("scripts/package_release.py", "--root", ".", "--version", "1.0.1", "--skip-data")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Error: {error}", file=sys.stderr)
        raise SystemExit(1)
