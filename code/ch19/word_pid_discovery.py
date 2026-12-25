import time

import win32gui
import win32process


def get_isolated_word_pid(word, token: str) -> int:
    """Finds the PID of this Word instance without touching the user's Word."""
    word.Caption = token  # Set unique GUID caption on hidden OpusApp window
    for _ in range(50):
        hwnd = win32gui.FindWindow("OpusApp", token)
        if hwnd:
            # Extract PID from window thread
            return win32process.GetWindowThreadProcessId(hwnd)[1]
        time.sleep(0.02)
    return 0
