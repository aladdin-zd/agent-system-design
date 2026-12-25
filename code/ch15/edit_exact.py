import ctypes
import os
from pathlib import Path

def _swap(new: Path, target: Path) -> None:
    """Puts the new file in the target's place; the target keeps its metadata."""
    if os.name != "nt":
        os.chmod(new, target.stat().st_mode)
        os.replace(new, target)
    elif not ctypes.windll.kernel32.ReplaceFileW(str(target), str(new), None, 0, None, None):
        raise ctypes.WinError()

def execute_edit_exact(file_path: Path, old_str: str, new_str: str) -> dict:
    """Surgically edits a file enforcing the assert count == 1 contract."""
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    # Read raw bytes to preserve CRLF / LF line endings
    raw_bytes = file_path.read_bytes()

    # Normalize line endings in search strings to match disk
    if b"\r\n" in raw_bytes:
        old_bytes = old_str.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")
        new_bytes = new_str.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")
    else:
        old_bytes = old_str.replace("\r\n", "\n").encode("utf-8")
        new_bytes = new_str.replace("\r\n", "\n").encode("utf-8")

    occurrence_count = raw_bytes.count(old_bytes)

    if occurrence_count == 0:
        raise ValueError(
            f"Target snippet not found in {file_path.name}. "
            f"Verify the exact whitespace and characters using read_file."
        )
    elif occurrence_count > 1:
        raise ValueError(
            f"Target snippet found {occurrence_count} times in {file_path.name}! "
            f"Ambiguous replacement. Include more surrounding lines to create a unique match."
        )

    # Perform exactly 1 replacement
    patched_bytes = raw_bytes.replace(old_bytes, new_bytes, 1)

    # Write to a temp file in the same directory, then swap it in
    tmp_path = file_path.with_name(f".{file_path.name}.tmp.{os.getpid()}")
    try:
        tmp_path.write_bytes(patched_bytes)
        _swap(tmp_path, file_path)
    finally:
        tmp_path.unlink(missing_ok=True)

    return {
        "status": "success",
        "file": str(file_path),
        "bytes_changed": len(new_bytes) - len(old_bytes)
    }
