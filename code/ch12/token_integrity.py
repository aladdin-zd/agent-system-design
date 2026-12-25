import ctypes
from ctypes import wintypes

TOKEN_QUERY = 0x0008
TokenIntegrityLevel = 25
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)

class SID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", wintypes.DWORD)]

class TOKEN_MANDATORY_LABEL(ctypes.Structure):
    _fields_ = [("Label", SID_AND_ATTRIBUTES)]

advapi32.GetSidSubAuthorityCount.restype = ctypes.POINTER(ctypes.c_ubyte)
advapi32.GetSidSubAuthority.restype = ctypes.POINTER(wintypes.DWORD)
advapi32.GetSidSubAuthorityCount.argtypes = [ctypes.c_void_p]
advapi32.GetSidSubAuthority.argtypes = [ctypes.c_void_p, wintypes.DWORD]

# pid: process id of the agent or IDE process to inspect
hProcess = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
# Win32 Token Integrity Resolution
hToken = wintypes.HANDLE()
if advapi32.OpenProcessToken(hProcess, TOKEN_QUERY, ctypes.byref(hToken)):
    cb = wintypes.DWORD(0)
    advapi32.GetTokenInformation(hToken, TokenIntegrityLevel, None, 0, ctypes.byref(cb))
    if cb.value > 0:
        buf = (ctypes.c_ubyte * cb.value)()
        if advapi32.GetTokenInformation(hToken, TokenIntegrityLevel, ctypes.byref(buf), cb, ctypes.byref(cb)):
            tml = ctypes.cast(buf, ctypes.POINTER(TOKEN_MANDATORY_LABEL)).contents
            count = advapi32.GetSidSubAuthorityCount(tml.Label.Sid).contents.value
            rid = advapi32.GetSidSubAuthority(tml.Label.Sid, count - 1).contents.value
            # rid 0x2000 = Medium IL, 0x3000 = High IL (Admin)
