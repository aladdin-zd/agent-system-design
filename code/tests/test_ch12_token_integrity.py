"""ch12/token_integrity.py is a script: it runs at import and needs a `pid` global (it is a book fragment)."""
import os
import sys

import pytest

from conftest import load_listing

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="uses kernel32/advapi32 via ctypes (Windows only)")

KNOWN_RIDS = {0x0000, 0x1000, 0x2000, 0x3000, 0x4000, 0x5000}


def test_reads_own_integrity_level():
    # Read-only query of the test process's own token; no handles of other processes.
    mod = load_listing("ch12/token_integrity.py", extra_globals={"pid": os.getpid()})
    assert mod.rid in KNOWN_RIDS
    assert mod.rid >= 0x1000  # a normal user process is at least Low IL


def test_structures_declared():
    mod = load_listing("ch12/token_integrity.py", extra_globals={"pid": os.getpid()})
    assert mod.TokenIntegrityLevel == 25
    assert [f[0] for f in mod.TOKEN_MANDATORY_LABEL._fields_] == ["Label"]
    assert [f[0] for f in mod.SID_AND_ATTRIBUTES._fields_] == ["Sid", "Attributes"]


def test_fragment_needs_pid_defined_by_caller():
    """Without the `pid` the book says the caller supplies, the fragment fails immediately."""
    with pytest.raises(NameError, match="pid"):
        load_listing("ch12/token_integrity.py")
