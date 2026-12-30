#!/usr/bin/env python3
"""Verify extracted Zenodo data files against data-manifest.json."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def file_sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(root: Path, manifest_path: Path) -> list[str]:
    document = json.loads(manifest_path.read_text(encoding="utf-8"))
    if document.get("format") != "socs-data-v1":
        raise ValueError("Unsupported data manifest format")
    entries = document.get("files")
    if not isinstance(entries, list) or not entries:
        raise ValueError("Data manifest has no files")
    seen = set()
    errors = []
    for entry in entries:
        relative = Path(entry["path"])
        if relative.is_absolute() or ".." in relative.parts or relative in seen:
            raise ValueError(f"Invalid or duplicated manifest path: {relative}")
        seen.add(relative)
        path = root / relative
        if not path.is_file():
            errors.append(f"missing: {relative}")
            continue
        if path.stat().st_size != entry["bytes"]:
            errors.append(f"size mismatch: {relative}")
        elif file_sha256(path) != entry["sha256"]:
            errors.append(f"SHA-256 mismatch: {relative}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."), help="Extraction directory containing data-manifest.json")
    parser.add_argument("--manifest", type=Path, default=None, help="Manifest path (default: ROOT/data-manifest.json)")
    args = parser.parse_args()
    root = args.root.resolve()
    manifest = (args.manifest or root / "data-manifest.json").resolve()
    errors = verify(root, manifest)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    count = len(json.loads(manifest.read_text(encoding="utf-8"))["files"])
    print(f"Verified {count} data files against {manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
