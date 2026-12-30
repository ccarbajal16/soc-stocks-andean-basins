#!/usr/bin/env python3
"""Create a portable, checksummed scientific data archive without touching inputs."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import tarfile


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def create_bundle(root: Path, members: list[Path], output: Path) -> None:
    root = root.resolve()
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite archive: {output}")
    selected = []
    for member in members:
        if member.is_absolute() or ".." in member.parts:
            raise ValueError(f"Member must be repository-relative: {member}")
        source = root / member
        if source.is_symlink():
            resolved = source.resolve(strict=True)
            if not resolved.is_relative_to(root):
                raise ValueError(f"Symlink outside source root: {member}")
        if not source.is_file():
            raise FileNotFoundError(source)
        selected.append((member, source))
    manifest = {
        "format": "socs-data-v1",
        "files": [{"path": member.as_posix(), "bytes": source.stat().st_size, "sha256": sha256(source)} for member, source in selected],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(output, "x:gz") as archive:
        for member, source in selected:
            archive.add(source, arcname=member.as_posix(), recursive=False)
        payload = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
        import io
        info = tarfile.TarInfo("data-manifest.json")
        info.size = len(payload)
        archive.addfile(info, io.BytesIO(payload))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--member", action="append", required=True, help="Repository-relative file to include")
    args = parser.parse_args()
    create_bundle(args.source_root, [Path(item) for item in args.member], args.output)


if __name__ == "__main__":
    main()
