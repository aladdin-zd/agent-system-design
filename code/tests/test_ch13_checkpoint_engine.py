import os
import shutil
import subprocess

import pytest

from conftest import load_listing

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git executable not available")


@pytest.fixture
def mod():
    return load_listing("ch13/checkpoint_engine.py")


@pytest.fixture
def setup(mod, tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    root = tmp_path / "ws"
    (root / "src").mkdir(parents=True)
    (root / "src" / "a.py").write_bytes(b"print('a')\n")
    (root / "readme.txt").write_bytes(b"line1\r\nline2\r\n")
    store = tmp_path / "store"
    return mod.ShadowCheckpointEngine(root, store), root, store


def files_in(engine, commit):
    out = engine._git(["ls-tree", "-r", "--name-only", commit]).decode()
    return sorted(out.splitlines())


def blob(engine, commit, path):
    return subprocess.run(
        ["git", "--git-dir", str(engine.repo_dir), "cat-file", "blob", f"{commit}:{path}"],
        capture_output=True, check=True,
    ).stdout


def test_init_creates_bare_repo_outside_workspace(setup):
    engine, root, store = setup
    assert (store / "repo.git" / "HEAD").exists()
    assert root not in engine.repo_dir.parents
    assert not (root / ".git").exists()


def test_create_checkpoint_round_trip_preserves_bytes(setup):
    engine, root, _ = setup
    commit = engine.create_checkpoint("t1", "first")
    assert len(commit) == 40
    assert files_in(engine, commit) == ["readme.txt", "src/a.py"]
    assert blob(engine, commit, "readme.txt") == b"line1\r\nline2\r\n"  # --no-filters: CRLF kept
    assert blob(engine, commit, "src/a.py") == b"print('a')\n"
    assert engine._git(["rev-parse", "refs/checkpoints/t1"]).decode().strip() == commit
    assert engine._git(["log", "-1", "--format=%s", commit]).decode().strip() == "first"


def test_checkpoint_is_immutable_snapshot(setup):
    engine, root, _ = setup
    c1 = engine.create_checkpoint("v1")
    (root / "src" / "a.py").write_bytes(b"changed\n")
    (root / "new.txt").write_text("n")
    c2 = engine.create_checkpoint("v2")
    assert c1 != c2
    assert blob(engine, c1, "src/a.py") == b"print('a')\n"  # old checkpoint unchanged
    assert "new.txt" not in files_in(engine, c1)
    assert "new.txt" in files_in(engine, c2)
    assert engine._git(["log", "-1", "--format=%s", c1]).decode().strip() == "v1"  # message defaults to tag


def test_skip_rules(setup):
    engine, root, _ = setup
    for rel in (".git/config", ".agent/state.json", "node_modules/x/index.js",
                "target/debug/out.bin", "pkg/node_modules/y.js", "ok/node_modules_like.txt"):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x")
    commit = engine.create_checkpoint("skip")
    assert files_in(engine, commit) == ["ok/node_modules_like.txt", "readme.txt", "src/a.py"]


def test_skip_is_case_insensitive_and_only_for_parent_dirs(setup):
    engine, root, _ = setup
    (root / ".GIT").mkdir()
    (root / ".GIT" / "x").write_text("x")
    (root / "Target").mkdir()
    (root / "Target" / "x").write_text("x")
    (root / "node_modules").write_text("a file named like the dir is kept")
    commit = engine.create_checkpoint("case")
    assert files_in(engine, commit) == ["node_modules", "readme.txt", "src/a.py"]


def test_large_files_are_skipped(setup, monkeypatch):
    engine, root, _ = setup
    big = root / "big.bin"
    big.write_bytes(b"\0" * (20 * 1024 * 1024 + 1))
    exactly = root / "limit.bin"
    exactly.write_bytes(b"\0" * (20 * 1024 * 1024))
    commit = engine.create_checkpoint("big")
    names = files_in(engine, commit)
    assert "big.bin" not in names
    assert "limit.bin" in names


def test_reusing_tag_moves_ref(setup):
    engine, root, _ = setup
    c1 = engine.create_checkpoint("same")
    (root / "x.txt").write_text("1")
    c2 = engine.create_checkpoint("same")
    assert engine._git(["rev-parse", "refs/checkpoints/same"]).decode().strip() == c2 != c1


def test_reopening_existing_store_keeps_checkpoints(mod, setup):
    engine, root, store = setup
    c1 = engine.create_checkpoint("keep")
    again = mod.ShadowCheckpointEngine(root, store)
    assert again._git(["rev-parse", "refs/checkpoints/keep"]).decode().strip() == c1


def test_empty_workspace_gives_empty_tree(mod, tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    root = tmp_path / "empty"
    root.mkdir()
    engine = mod.ShadowCheckpointEngine(root, tmp_path / "store2")
    commit = engine.create_checkpoint("empty")
    assert files_in(engine, commit) == []


def test_incremental_checkpoint_equals_full_one(mod, setup, tmp_path):
    engine, root, _ = setup
    for i in range(30):
        (root / f"f{i}.txt").write_text(str(i))
    for f in root.rglob("*.*"):
        os.utime(f, (1_700_000_000, 1_700_000_000))   # old enough to be cached
    engine.create_checkpoint("base")
    (root / "f1.txt").write_text("new text")
    (root / "f2.txt").unlink()
    (root / "sub dir").mkdir()
    (root / "sub dir" / "Ağsu ş.txt").write_text("x", "utf-8")
    c = engine.create_checkpoint("incremental")
    fresh = mod.ShadowCheckpointEngine(root, tmp_path / "other-store")
    f = fresh.create_checkpoint("full")
    tree = lambda e, commit: e._git(["rev-parse", f"{commit}^{{tree}}"])
    assert tree(engine, c) == tree(fresh, f)


def test_same_size_edit_right_after_checkpoint_is_seen(setup):
    engine, root, _ = setup
    engine.create_checkpoint("a")
    stat = (root / "src" / "a.py").stat()
    (root / "src" / "a.py").write_bytes(b"print('b')\n")
    os.utime(root / "src" / "a.py", ns=(stat.st_atime_ns, stat.st_mtime_ns))
    c = engine.create_checkpoint("b")
    assert blob(engine, c, "src/a.py") == b"print('b')\n"


@pytest.mark.skipif(os.name != "nt", reason="directory junctions are a Windows feature")
def test_junction_is_not_followed(setup, tmp_path):
    engine, root, _ = setup
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("s")
    subprocess.run(["cmd", "/c", "mklink", "/J", str(root / "link"), str(outside)], check=True, capture_output=True)
    assert files_in(engine, engine.create_checkpoint("j")) == ["readme.txt", "src/a.py"]


def test_restore_and_redo(setup):
    engine, root, _ = setup
    (root / "gone.txt").write_text("needed")
    engine.create_checkpoint("turn-1-pre")
    # the agent edits one file, deletes one and creates one; then the user edits two other files
    (root / "src" / "a.py").write_bytes(b"agent\n")
    (root / "gone.txt").unlink()
    (root / "new").mkdir()
    (root / "new" / "agent.txt").write_text("made by the agent")
    (root / "readme.txt").write_bytes(b"typed by the user\n")
    (root / "user.txt").write_text("also the user")

    r = engine.restore_checkpoint("turn-1-pre", changed=["src/a.py", "gone.txt"], created=["new/agent.txt"])
    assert (r["restored"], r["recreated"], r["deleted"], r["not_covered"]) == (["src/a.py"], ["gone.txt"], ["new/agent.txt"], [])
    assert (root / "src" / "a.py").read_bytes() == b"print('a')\n"
    assert (root / "gone.txt").read_text() == "needed"
    assert not (root / "new").exists()
    assert (root / "readme.txt").read_bytes() == b"typed by the user\n"   # the user's work stays
    assert (root / "user.txt").exists()

    # Redo: the same call against the safety snapshot
    engine.restore_checkpoint(r["safety_tag"], changed=r["restored"] + r["deleted"], created=r["recreated"])
    assert (root / "src" / "a.py").read_bytes() == b"agent\n"
    assert (root / "new" / "agent.txt").read_text() == "made by the agent"
    assert not (root / "gone.txt").exists()


def test_restore_reports_what_it_has_no_copy_of(setup, mod, monkeypatch):
    monkeypatch.setattr(mod, "MAX_FILE", 100)
    engine, root, _ = setup
    big = root / "big.bin"
    big.write_bytes(b"1" * 200)
    engine.create_checkpoint("t")
    big.write_bytes(b"2" * 200)
    r = engine.restore_checkpoint("t", changed=["big.bin"], created=[])
    assert r["not_covered"] == ["big.bin"] and big.read_bytes() == b"2" * 200


@pytest.mark.parametrize("bad", ["../outside.txt", "C:/Windows/x.txt", "."])
def test_restore_refuses_paths_outside(setup, bad):
    engine, root, _ = setup
    engine.create_checkpoint("t")
    (root / "src" / "a.py").write_bytes(b"agent\n")
    with pytest.raises(ValueError):
        engine.restore_checkpoint("t", changed=["src/a.py", bad], created=[])
    assert (root / "src" / "a.py").read_bytes() == b"agent\n"   # nothing was touched


def test_restore_unknown_tag_changes_nothing(setup):
    engine, root, _ = setup
    with pytest.raises(subprocess.CalledProcessError):
        engine.restore_checkpoint("no-such-tag", changed=["src/a.py"], created=[])
    assert (root / "src" / "a.py").read_bytes() == b"print('a')\n"
