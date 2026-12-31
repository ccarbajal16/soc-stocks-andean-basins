import hashlib
import sys
import tarfile
import io
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from bundle_data import create_bundle
from extract_data import extract_verified


def test_verified_extract_in_space_path_and_refuse_overwrite(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "sample.csv").write_bytes(b"id,value\n1,3\n")
    archive = tmp_path / "data bundle.tar.gz"
    create_bundle(source, [Path("sample.csv")], archive)
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    dest = tmp_path / "raw data"
    extract_verified(archive, dest, checksum)
    assert (dest / "sample.csv").read_bytes() == b"id,value\n1,3\n"
    with pytest.raises(FileExistsError):
        extract_verified(archive, dest, checksum)


def test_wrong_hash_and_unsafe_path_do_not_create_destination(tmp_path):
    archive = tmp_path / "data.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        info = tarfile.TarInfo("../escape")
        info.size = 1
        tar.addfile(info, io.BytesIO(b"x"))
    dest = tmp_path / "raw"
    with pytest.raises(ValueError, match="SHA-256"):
        extract_verified(archive, dest, "0" * 64)
    with pytest.raises(ValueError, match="Unsafe"):
        extract_verified(archive, dest, hashlib.sha256(archive.read_bytes()).hexdigest())
    assert not dest.exists()
    assert not (tmp_path / "escape").exists()
