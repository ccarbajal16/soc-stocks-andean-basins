"""The public shell-independent launcher preserves argument boundaries."""
import importlib.util
from pathlib import Path


def launcher():
    file = Path(__file__).resolve().parents[2] / "scripts" / "workflow.py"
    spec = importlib.util.spec_from_file_location("socs_workflow", file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_space_path_and_native_r_cli(monkeypatch, tmp_path):
    module = launcher()
    args = []
    monkeypatch.setattr(module, "python", lambda *cmd, **kwargs: args.append(cmd))
    root = tmp_path / "archive path with spaces"
    assert module.main(["prepare", "--input-root", str(root)]) == 0
    assert args == [("-m", "socs", "prepare", "--input-root", root.resolve(),
                     "--output-root", "data/derived", "--basin", "all")]
    r_calls = []
    monkeypatch.setattr(module, "r", lambda *cmd, **kwargs: r_calls.append((cmd, kwargs)))
    assert module.main(["spatial-tables", "--rscript", "/native R/Rscript", "--block-rows", "8"]) == 0
    assert len(r_calls) == 2
    for cmd, opts in r_calls:
        assert cmd[-1] == "--skip-raster"
        assert cmd[cmd.index("--block-rows") + 1] == "8"
        assert opts["rscript"] == "/native R/Rscript"


def test_test_python_uses_requested_raw_directory(monkeypatch, tmp_path):
    module = launcher()
    calls = []
    monkeypatch.setattr(module, "python", lambda *cmd, **kwargs: calls.append((cmd, kwargs)))
    assert module.main(["test-python", "--input-root", str(tmp_path)]) == 0
    assert calls[0][0] == ("-m", "pytest", "-q", "-ra")
    assert calls[0][1]["env"]["SOCS_INPUT_ROOT"] == str(tmp_path.resolve())
