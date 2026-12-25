"""ch08/test_runtime_budget.py is a CI test for an installed runtime; here its logic runs against fake measurements."""
import sys
import types
from pathlib import Path

import pytest

from conftest import load_listing


def load_with_fake_measure(monkeypatch, byte_size, lzma_mb):
    pkg = types.ModuleType("runtime_tools")
    meas = types.ModuleType("runtime_tools.measure")
    seen = {}

    def tree_size(p):
        seen["dir"] = p
        return 10, byte_size

    meas.tree_size = tree_size
    meas.compressed = lambda p: {"lzma9_mb": lzma_mb}
    pkg.measure = meas
    monkeypatch.setitem(sys.modules, "runtime_tools", pkg)
    monkeypatch.setitem(sys.modules, "runtime_tools.measure", meas)
    return load_listing("ch08/test_runtime_budget.py", name="runtime_budget_listing"), seen


def test_within_budget_passes(monkeypatch):
    mod, seen = load_with_fake_measure(monkeypatch, 90_000_000, 25.0)  # exactly at both limits
    mod.test_runtime_size_budget()
    assert seen["dir"] == Path("C:/Program Files/<App>/runtime")


def test_disk_over_budget_fails(monkeypatch):
    mod, _ = load_with_fake_measure(monkeypatch, 90_000_001, 1.0)
    with pytest.raises(AssertionError, match="disk size over budget"):
        mod.test_runtime_size_budget()


def test_lzma_over_budget_fails(monkeypatch):
    mod, _ = load_with_fake_measure(monkeypatch, 1_000_000, 25.1)
    with pytest.raises(AssertionError, match="Installer payload over budget"):
        mod.test_runtime_size_budget()
