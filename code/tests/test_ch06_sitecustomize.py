import os
import sys

from conftest import listing_source


def _exec_shim(monkeypatch, platform):
    """Run sitecustomize.py's code with os.mkdir replaced by a recorder; return (calls, recorder)."""
    calls = []

    def recorder(path, *args, **kwargs):
        calls.append((path, args, kwargs))

    monkeypatch.setattr(os, "mkdir", recorder)
    src = listing_source("ch06/sitecustomize.py")
    with monkeypatch.context() as m:
        m.setattr(sys, "platform", platform)
        exec(compile(src, "sitecustomize.py", "exec"), {"__name__": "sitecustomize_test"})
    return calls, recorder


def test_win32_shim_drops_mode_bits(monkeypatch):
    calls, recorder = _exec_shim(monkeypatch, "win32")
    assert os.mkdir is not recorder  # shim installed
    os.mkdir("some_dir", 0o700)
    assert calls == [("some_dir", (), {})]  # mode was not forwarded


def test_win32_shim_forwards_other_arguments(monkeypatch):
    calls, _ = _exec_shim(monkeypatch, "win32")
    os.mkdir("d", 0o777, dir_fd=None)
    assert calls == [("d", (), {"dir_fd": None})]


def test_shim_not_installed_on_other_platforms(monkeypatch):
    _, recorder = _exec_shim(monkeypatch, "linux")
    assert os.mkdir is recorder
