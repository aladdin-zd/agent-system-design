"""word_pid_discovery needs pywin32; the Win32 calls are replaced by fakes, no Word is started."""
import sys
import types

import pytest

from conftest import load_listing


class FakeWord:
    Caption = ""


@pytest.fixture
def mod(monkeypatch):
    gui = types.ModuleType("win32gui")
    proc = types.ModuleType("win32process")
    gui.calls = []
    gui.windows = {}  # (class, title) -> hwnd
    gui.FindWindow = lambda cls, title: (gui.calls.append((cls, title)), gui.windows.get((cls, title), 0))[1]
    proc.GetWindowThreadProcessId = lambda hwnd: (111, 4242)
    monkeypatch.setitem(sys.modules, "win32gui", gui)
    monkeypatch.setitem(sys.modules, "win32process", proc)
    m = load_listing("ch19/word_pid_discovery.py")
    return m, gui


def test_pid_found_via_unique_caption(mod, monkeypatch):
    m, gui = mod
    monkeypatch.setattr(m.time, "sleep", lambda s: None)
    gui.windows[("OpusApp", "token-123")] = 77
    word = FakeWord()
    assert m.get_isolated_word_pid(word, "token-123") == 4242
    assert word.Caption == "token-123"  # the caption was set before searching


def test_returns_zero_after_50_polls_when_not_found(mod, monkeypatch):
    m, gui = mod
    sleeps = []
    monkeypatch.setattr(m.time, "sleep", sleeps.append)
    assert m.get_isolated_word_pid(FakeWord(), "nope") == 0
    assert len(gui.calls) == 50 and sleeps == [0.02] * 50


def test_found_on_later_poll(mod, monkeypatch):
    m, gui = mod
    monkeypatch.setattr(m.time, "sleep", lambda s: None)
    state = {"n": 0}

    def find(cls, title):
        state["n"] += 1
        return 5 if state["n"] == 4 else 0

    gui.FindWindow = find
    assert m.get_isolated_word_pid(FakeWord(), "t") == 4242 and state["n"] == 4
