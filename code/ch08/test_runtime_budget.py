# tests/ci/test_runtime_budget.py
import pytest
from pathlib import Path
from runtime_tools.measure import tree_size, compressed

RUNTIME_DIR = Path("C:/Program Files/<App>/runtime")
MAX_DISK_MB = 90.0
MAX_LZMA_MB = 25.0

def test_runtime_size_budget():
    """Enforce the size limits on the sandboxed runtime payload."""
    file_count, byte_size = tree_size(RUNTIME_DIR)
    disk_mb = byte_size / 1e6
    comp = compressed(RUNTIME_DIR)
    lzma_mb = comp["lzma9_mb"]

    assert disk_mb <= MAX_DISK_MB, (
        f"Runtime disk size over budget. Current: {disk_mb:.2f} MB, Budget: {MAX_DISK_MB} MB. "
        "Raising this budget needs a written review."
    )

    assert lzma_mb <= MAX_LZMA_MB, (
        f"Installer payload over budget. Current: {lzma_mb:.2f} MB, Budget: {MAX_LZMA_MB} MB."
    )
