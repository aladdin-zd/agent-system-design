"""Shared helpers: load book listings by path without importing them as packages.

Listings are compiled and executed in a fresh module object (no .pyc is written next to
them, nothing is added to sys.modules unless a test asks for it), so top-level side effects
can be controlled by each test.
"""
import os
import sys
import types
from pathlib import Path

import pytest

sys.dont_write_bytecode = True

CODE_DIR = Path(__file__).resolve().parent.parent


def listing_path(rel: str) -> Path:
    p = CODE_DIR / rel
    assert p.is_file(), f"missing listing {p}"
    return p


def listing_source(rel: str) -> str:
    return listing_path(rel).read_text(encoding="utf-8")


def load_listing(rel: str, name: str | None = None, package: str | None = None,
                 extra_globals: dict | None = None) -> types.ModuleType:
    """Execute a listing in a fresh module. `extra_globals` are injected before execution."""
    path = listing_path(rel)
    mod_name = name or ("listing_" + rel.replace("/", "_").replace(".", "_"))
    mod = types.ModuleType(mod_name)
    mod.__file__ = str(path)
    if package is not None:
        mod.__package__ = package
    if extra_globals:
        mod.__dict__.update(extra_globals)
    code = compile(path.read_text(encoding="utf-8"), str(path), "exec")
    sys.modules[mod_name] = mod  # dataclasses / typing look the module up by name
    try:
        exec(code, mod.__dict__)
    except BaseException:
        sys.modules.pop(mod_name, None)
        raise
    return mod


@pytest.fixture
def load():
    """Loader that unregisters every module it created at teardown."""
    created = []

    def _load(rel, name=None, **kw):
        mod = load_listing(rel, name=name, **kw)
        created.append(mod.__name__)
        return mod

    yield _load
    for n in created:
        sys.modules.pop(n, None)


# --- tmp_path robustness -------------------------------------------------------------
# If the default pytest temp root (<TEMP>/pytest-of-<user>) exists but is not accessible
# (stale ACLs from another run), fall back to a private per-run base temp directory.
_fallback_base = None


def pytest_configure(config):
    global _fallback_base
    import getpass
    import tempfile

    if config.option.basetemp is not None:
        return
    root = Path(tempfile.gettempdir()) / f"pytest-of-{getpass.getuser()}"
    try:
        if root.exists():
            with os.scandir(root):
                pass
    except OSError:
        _fallback_base = tempfile.mkdtemp(prefix="book-code-tests-")
        config.option.basetemp = Path(_fallback_base) / "base"


def pytest_unconfigure(config):
    if _fallback_base:
        import shutil

        shutil.rmtree(_fallback_base, ignore_errors=True)
