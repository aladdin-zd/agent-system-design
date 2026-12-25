# runtime_shim/sitecustomize.py
import os
import sys

if sys.platform == "win32":
    orig_mkdir = os.mkdir
    def safe_mkdir(path, mode=0o777, *args, **kwargs):
        # Drop the mode bits on every os.mkdir call so new folders inherit the parent DACL.
        # Install this shim only in the sandboxed runtime, not in other Python processes.
        return orig_mkdir(path, *args, **kwargs)
    os.mkdir = safe_mkdir
