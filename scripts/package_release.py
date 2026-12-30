#!/usr/bin/env python3
"""Package code and input data separately for GitHub releases and Zenodo."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bundle_data import create_bundle, sha256


def data_members(root: Path) -> list[Path]:
    members = [
        Path("code_python/Torobamba/data/RESULTADOS MUESTREO TOROBAMBA.xlsx"),
        Path("code_python/Coata/data/RESULTADOS COATA ILLPA 11.03.xlsx"),
        Path("code_python/Torobamba/data/soil_table_torobamba.csv"),
        Path("code_python/Coata/data/soil_table_coata.csv"),
        Path("code_R/Torobamba/data/soil_table_torobamba.csv"),
        Path("code_R/Coata/data/soil_table_coata.csv"),
        Path("reproducibility/DATA_README.md"),
        Path("LICENSE"),
    ]
    for prefix in ["borde_uh", "uh_bcoata_utm"]:
        members.extend(path.relative_to(root) for path in sorted((root / "code_python").glob(f"*/data/{prefix}.*")))
    for folder in ["Torobamba/cov_torobamba", "Coata/cov_coata"]:
        rasters = sorted((root / "code_python" / folder).glob("*.tif"))
        if len(rasters) != 21:
            raise ValueError(f"Expected 21 covariates in {folder}, found {len(rasters)}")
        members.extend(path.relative_to(root) for path in rasters)
    return members


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Git repository root")
    parser.add_argument("--version", default="1.0.0")
    parser.add_argument("--skip-code", action="store_true", help="Only build data archive")
    parser.add_argument("--skip-data", action="store_true", help="Only build source archive")
    args = parser.parse_args()
    root = args.root.resolve()
    dist = root / "dist"
    dist.mkdir(exist_ok=True)
    code = dist / f"socs-andean-basins-v{args.version}-code.tar.gz"
    data = dist / f"socs-andean-basins-v{args.version}-data.tar.gz"
    if (not args.skip_code and code.exists()) or (not args.skip_data and data.exists()):
        raise FileExistsError("A release archive already exists; choose a fresh dist directory")
    if not args.skip_code:
        dirty = subprocess.run(["git", "-C", str(root), "status", "--porcelain"], check=True, text=True, capture_output=True).stdout.strip()
        if dirty:
            raise ValueError("Commit the source first; the code archive is generated from a clean Git HEAD, not uncommitted files")
        prefix = f"socs-andean-basins-v{args.version}/"
        subprocess.run(["git", "-C", str(root), "archive", "--format=tar.gz", f"--prefix={prefix}", "-o", str(code), "HEAD"], check=True)
    if not args.skip_data:
        members = data_members(root)
        create_bundle(root, members, data)
    manifest_file = dist / f"release-v{args.version}.json"
    manifest = json.loads(manifest_file.read_text()) if manifest_file.exists() else {"version": args.version}
    manifest["version"] = args.version
    for kind, path in [("code", code), ("data", data)]:
        if path.exists():
            manifest[kind] = {"file": path.name, "bytes": path.stat().st_size, "sha256": sha256(path)}
    manifest_file.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
