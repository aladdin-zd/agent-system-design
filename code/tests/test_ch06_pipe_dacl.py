"""Listing 6-4: the pipe DACL lets a client connect but not create a second server instance."""
import ctypes
import subprocess
import sys
import uuid

import pytest

from conftest import CODE_DIR

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows named pipes")

ALL_APP_PACKAGES = "S-1-15-2-1"  # stands in for the worker's container SID
GENERIC_READ, GENERIC_WRITE = 0x80000000, 0x40000000


def _create_pipe(sddl_template):
    import ctypes.wintypes as w
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    a = ctypes.WinDLL("advapi32", use_last_error=True)
    k.CreateNamedPipeW.restype = w.HANDLE
    k.CreateFileW.restype = w.HANDLE

    class SA(ctypes.Structure):
        _fields_ = [("nLength", w.DWORD), ("lpSecurityDescriptor", ctypes.c_void_p), ("bInheritHandle", w.BOOL)]

    out = subprocess.run(["whoami", "/user", "/fo", "csv", "/nh"], capture_output=True, text=True).stdout
    user_sid = out.strip().split(",")[1].strip('"')
    sddl = sddl_template.replace("{user_sid}", user_sid).replace("{container_sid}", ALL_APP_PACKAGES)
    sd = ctypes.c_void_p()
    assert a.ConvertStringSecurityDescriptorToSecurityDescriptorW(sddl, 1, ctypes.byref(sd), None)
    sa = SA(ctypes.sizeof(SA), sd, False)
    name = rf"\\.\pipe\book-dacl-{uuid.uuid4()}"
    first = k.CreateNamedPipeW(name, 0x3 | 0x00080000, 0, 255, 4096, 4096, 0, ctypes.byref(sa))  # FIRST_PIPE_INSTANCE
    assert first != w.HANDLE(-1).value, ctypes.get_last_error()
    return k, name, first, w.HANDLE(-1).value


def test_listing_6_4_refuses_a_second_instance_and_admits_a_client():
    k, name, first, invalid = _create_pipe((CODE_DIR / "ch06" / "pipe_dacl.txt").read_text().strip())
    try:
        squat = k.CreateNamedPipeW(name, 0x3, 0, 255, 4096, 4096, 0, None)
        err = ctypes.get_last_error()
        if squat != invalid:
            k.CloseHandle(squat)
        assert squat == invalid and err == 5, "a client of the pipe could create a server instance"
        client = k.CreateFileW(name, GENERIC_READ | GENERIC_WRITE, 0, None, 3, 0, None)
        assert client != invalid, ctypes.get_last_error()
        k.CloseHandle(client)
    finally:
        k.CloseHandle(first)


def test_generic_write_would_allow_a_second_instance():
    """The counter-case: GW includes FILE_CREATE_PIPE_INSTANCE, so GRGW lets a client squat."""
    k, name, first, invalid = _create_pipe("D:P(A;;GRGW;;;{user_sid})(A;;GRGW;;;{container_sid})(A;;GA;;;SY)S:(ML;;NW;;;LW)")
    try:
        squat = k.CreateNamedPipeW(name, 0x3, 0, 255, 4096, 4096, 0, None)
        assert squat != invalid
        k.CloseHandle(squat)
    finally:
        k.CloseHandle(first)
