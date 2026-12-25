import importlib.metadata as md
from pathlib import Path

import pytest

from conftest import load_listing


@pytest.fixture
def br():
    return load_listing("ch08/build_runtime.py", name="build_runtime_under_test")


class FakeDist:
    def __init__(self, root, files):
        self.root = root
        self.files = [Path(f) for f in files]
        self.version, self.requires = "1.0", ["helper>=1", "extra; platform_system == 'Linux'"]

    def locate_file(self, f):
        return self.root / f


def make_base(base: Path):
    (base / "Lib" / "test").mkdir(parents=True)
    (base / "Lib" / "test" / "t.py").write_text("x")
    (base / "Lib" / "idlelib").mkdir()
    (base / "Lib" / "idlelib" / "i.py").write_text("x")
    (base / "Lib" / "keep.py").write_text("keep")
    (base / "Lib" / "__pycache__").mkdir()
    (base / "Lib" / "__pycache__" / "keep.cpython-312.pyc").write_bytes(b"x")
    (base / "DLLs").mkdir()
    for n in ("_tkinter.pyd", "tcl86t.dll", "tk86t.dll", "_ssl.pyd"):
        (base / "DLLs" / n).write_text("x")
    (base / "include").mkdir()
    (base / "python.exe").write_text("fake")


def test_prune_lists_cover_gui_and_dev_subsystems(br):
    assert "**/tkinter" in br.PRUNE_GLOBS and "**/idlelib" in br.PRUNE_GLOBS
    assert br.PRUNE_DLLS == {"_tkinter.pyd", "tcl86t.dll", "tk86t.dll"}
    assert {"anthropic", "lxml", "typing-extensions"} <= set(br.PINNED)


def test_assemble_prunes_copies_deps_and_compiles(br, tmp_path, monkeypatch):
    base, out = tmp_path / "base", tmp_path / "out"
    make_base(base)
    env_root = tmp_path / "env"
    (env_root / "pkg").mkdir(parents=True)
    (env_root / "pkg" / "mod.py").write_text("code")
    (env_root / "pkg" / "mod.pyc").write_bytes(b"x")
    dist = FakeDist(env_root, ["pkg/mod.py", "pkg/mod.pyc", "pkg/__pycache__/m.py", "pkg/missing.py"])

    dist.files.append(Path("../../Scripts/tool.exe"))
    monkeypatch.setattr(br, "PINNED", {"pkg": "1.0", "helper": "1.0"})
    empty = FakeDist(env_root, [])

    def fake_distribution(name):
        return dist if name == "pkg" else empty

    ran = []
    monkeypatch.setattr(br.md, "distribution", fake_distribution)
    monkeypatch.setattr(br.subprocess, "run", lambda cmd, **kw: ran.append((cmd, kw)))
    br.assemble_hardened_runtime(base, out)

    assert (out / "Lib" / "keep.py").read_text() == "keep"
    assert not (out / "Lib" / "test").exists()
    assert not (out / "Lib" / "idlelib").exists()
    assert not (out / "include").exists()
    assert not (out / "Lib" / "__pycache__").exists()
    assert not (out / "DLLs" / "_tkinter.pyd").exists()
    assert not (out / "DLLs" / "tcl86t.dll").exists()
    assert (out / "DLLs" / "_ssl.pyd").exists()
    sp = out / "Lib" / "site-packages"
    assert (sp / "pkg" / "mod.py").read_text() == "code"
    assert not (sp / "pkg" / "mod.pyc").exists()  # .pyc skipped
    assert not (sp / "pkg" / "missing.py").exists()  # absent source skipped

    ((cmd, kw),) = ran
    assert cmd[0].endswith("python.exe") and "-I" in cmd
    assert cmd[cmd.index("--invalidation-mode") + 1] == "unchecked-hash"
    assert kw["check"] is True
    assert (base / "Lib" / "test" / "t.py").exists()  # source tree untouched


def test_assemble_replaces_existing_output(br, tmp_path, monkeypatch):
    base, out = tmp_path / "base", tmp_path / "out"
    make_base(base)
    out.mkdir()
    (out / "stale.txt").write_text("old")

    monkeypatch.setattr(br, "PINNED", {})
    monkeypatch.setattr(br.subprocess, "run", lambda *a, **k: None)
    br.assemble_hardened_runtime(base, out)
    assert not (out / "stale.txt").exists()
    assert (out / "python.exe").exists()


@pytest.mark.parametrize("pins, message", [
    ({"pkg": "1.0"}, "needs helper, which is not pinned"),
    ({"pkg": "2.0", "helper": "1.0"}, "found 1.0, pinned 2.0"),
    ({"gone": "1.0"}, "not installed"),
])
def test_a_wrong_or_missing_package_stops_the_build_before_anything_is_deleted(br, tmp_path, monkeypatch, pins, message):
    out = tmp_path / "out"
    out.mkdir()
    (out / "old.txt").write_text("old")

    def fake_distribution(name):
        if name == "gone":
            raise md.PackageNotFoundError(name)
        d = FakeDist(tmp_path, [])
        if name == "helper":
            d.requires = []
        return d

    monkeypatch.setattr(br, "PINNED", pins)
    monkeypatch.setattr(br.md, "distribution", fake_distribution)
    with pytest.raises(SystemExit, match=message):
        br.assemble_hardened_runtime(tmp_path, out)
    assert (out / "old.txt").exists()
