"""Times checkpoint and restore on an invented workspace.

Run: python ch13/benchmark.py 5000
"""
import random
import statistics
import sys
import tempfile
import time
from pathlib import Path

from checkpoint_engine import ShadowCheckpointEngine


def show(what: str, seconds: list[float]):
    print(f"{what}: median {statistics.median(seconds) * 1000:.0f} ms, slowest {max(seconds) * 1000:.0f} ms")


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    r = random.Random(1)
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder) / "workspace"
        names = [f"d{i % 50}/f{i}.txt" for i in range(count)]
        for name in names:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("\n".join(r.randbytes(30).hex() for _ in range(330)))   # about 20 KB
        engine = ShadowCheckpointEngine(root, Path(folder) / "store")
        time.sleep(2.1)   # files younger than 2 seconds are read again

        start = time.perf_counter()
        engine.create_checkpoint("first")
        print(f"{count} files, first checkpoint: {time.perf_counter() - start:.1f} s")

        scan, save, undo, git = [], [], [], []
        for turn in range(15):
            engine.create_checkpoint(f"before-{turn}")
            touched = r.sample(names, 3)
            for name in touched:
                (root / name).write_bytes(r.randbytes(20_000))
            start = time.perf_counter()
            engine._scan()
            scan.append(time.perf_counter() - start)
            start = time.perf_counter()
            engine._git(["version"])
            git.append(time.perf_counter() - start)
            start = time.perf_counter()
            engine.create_checkpoint(f"after-{turn}")
            save.append(time.perf_counter() - start)
            start = time.perf_counter()
            report = engine.restore_checkpoint(f"before-{turn}", changed=touched, created=[])
            undo.append(time.perf_counter() - start)
            assert len(report["restored"]) == 3
        show("scan alone", scan)
        show("starting Git once", git)
        show("checkpoint, 3 files changed", save)
        show("undo of 3 files, with its safety checkpoint", undo)
