#!/usr/bin/env python3
"""Safely extract the unchanged versioned Zenodo archive to a fresh directory."""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import tarfile
import tempfile

from verify_data import file_sha256, verify

DATA_SHA256 = "f1bb6215732cd8443abea172b988b12a549ea45e6710aab419318644a73e71ac"


def extract_verified(archive: Path, root: Path, expected_sha: str = DATA_SHA256) -> int:
    archive = archive.resolve()
    root = root.resolve()
    if root.exists():
        raise FileExistsError(f"Refusing to overwrite data directory: {root}")
    if file_sha256(archive) != expected_sha:
        raise ValueError("Data archive SHA-256 mismatch")
    root.parent.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix=".socs-data-", dir=root.parent))
    try:
        with tarfile.open(archive, "r:gz") as bundle:
            # The published data archive contains normal files only. Reject
            # symlinks, devices, hardlinks and traversal on every OS.
            seen = set()
            for member in bundle.getmembers():
                name = member.name
                path = Path(name)
                if (path.is_absolute() or path.drive or "\\" in name or ".." in path.parts
                        or not (member.isfile() or member.isdir()) or name in seen):
                    raise ValueError(f"Unsafe or duplicate archive member: {name}")
                seen.add(name)
            bundle.extractall(scratch, filter="data")
        errors = verify(scratch, scratch / "data-manifest.json")
        if errors:
            raise ValueError("Extracted dataset failed manifest verification: " + "; ".join(errors))
        scratch.rename(root)
    finally:
        if scratch.exists():
            shutil.rmtree(scratch)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--root", required=True, type=Path)
    args = parser.parse_args()
    extract_verified(args.archive, args.root)
    print(f"Verified archive and manifest; extracted to {args.root.resolve()}")


if __name__ == "__main__":
    main()
