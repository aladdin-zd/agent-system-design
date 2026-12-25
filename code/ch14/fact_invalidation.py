import hashlib
from pathlib import Path

def hash_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def is_fact_valid(db, fact_id: int, source_path: str, expected_sha: str) -> bool:
    """
    No-stale-memory check:
    If the source file on disk was modified, the fact is invalidated on read.
    """
    if not Path(source_path).exists():
        db.execute("UPDATE fact SET valid = 0 WHERE fact_id = ?", (fact_id,))
        return False

    current_sha = hash_file(source_path)
    if current_sha != expected_sha:
        # File has been modified by user since fact was discovered
        db.execute("UPDATE fact SET valid = 0 WHERE fact_id = ?", (fact_id,))
        return False

    return True
