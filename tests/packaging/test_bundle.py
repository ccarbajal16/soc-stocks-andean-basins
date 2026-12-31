import hashlib
import importlib.util
import json
from pathlib import Path
import tarfile

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / 'scripts' / 'bundle_data.py'


def module():
    spec = importlib.util.spec_from_file_location('bundle_data', SCRIPT)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def test_bundle_checks_manifest_and_refuses_overwrite(tmp_path):
    root = tmp_path / 'source'
    root.mkdir()
    (root / 'sample.csv').write_text('id,value\n1,3\n')
    output = tmp_path / 'data.tar.gz'
    module().create_bundle(root, [Path('sample.csv')], output)
    with tarfile.open(output) as archive:
        assert sorted(archive.getnames()) == ['data-manifest.json', 'sample.csv']
        manifest = json.load(archive.extractfile('data-manifest.json'))
        assert manifest['files'][0]['sha256'] == hashlib.sha256((root/'sample.csv').read_bytes()).hexdigest()
    before = output.read_bytes()
    with pytest.raises(FileExistsError):
        module().create_bundle(root, [Path('sample.csv')], output)
    assert output.read_bytes() == before


def test_missing_source_does_not_create_archive(tmp_path):
    output = tmp_path / 'bad.tar.gz'
    with pytest.raises(FileNotFoundError):
        module().create_bundle(tmp_path, [Path('missing.csv')], output)
    assert not output.exists()


def test_external_symlink_rejected(tmp_path):
    root = tmp_path / 'source'
    root.mkdir()
    outside = tmp_path / 'private.txt'
    outside.write_text('not part of dataset')
    try:
        (root / 'escape').symlink_to(outside)
    except OSError as error:
        if getattr(error, 'winerror', None) == 1314:
            pytest.skip("Windows requires Developer Mode or symlink privilege")
        raise
    with pytest.raises(ValueError):
        module().create_bundle(root, [Path('escape')], tmp_path/'bad.tar.gz')
    assert not (tmp_path/'bad.tar.gz').exists()


def test_data_members_are_portable_relative_paths(tmp_path):
    script = Path(__file__).resolve().parents[2] / 'scripts' / 'package_release.py'
    spec = importlib.util.spec_from_file_location('package_release', script)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    for folder in ['Torobamba/cov_torobamba', 'Coata/cov_coata']:
        directory = tmp_path / 'code_python' / folder
        directory.mkdir(parents=True)
        for index in range(21):
            (directory / f'v{index:02d}.tif').write_bytes(b'fixture')
    members = obj.data_members(tmp_path)
    assert len(members) > 46
    assert all(not path.is_absolute() for path in members)
    assert sum(path.suffix == '.tif' for path in members) == 42


def test_verify_data_detects_changes_and_accepts_intact_archive(tmp_path):
    script = Path(__file__).resolve().parents[2] / 'scripts' / 'verify_data.py'
    spec = importlib.util.spec_from_file_location('verify_data', script)
    verifier = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(verifier)
    bundle_module = module()
    source = tmp_path / 'source'
    source.mkdir()
    (source / 'sample.csv').write_text('id,value\n1,3\n')
    archive = tmp_path / 'data.tar.gz'
    bundle_module.create_bundle(source, [Path('sample.csv')], archive)
    extracted = tmp_path / 'extracted'
    extracted.mkdir()
    with tarfile.open(archive) as bundle:
        bundle.extractall(extracted, filter='data')
    assert verifier.verify(extracted, extracted / 'data-manifest.json') == []
    (extracted / 'sample.csv').write_text('Xd,value\n1,3\n')
    errors = verifier.verify(extracted, extracted / 'data-manifest.json')
    assert len(errors) == 1 and 'SHA-256 mismatch: sample.csv' in errors[0]
