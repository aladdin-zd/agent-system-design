"""Prove that the task's graders can fail, without a model (Appendix F, section F.1).

    python grader_proof.py

Every grader must pass on the fixture with solution/ laid over it, and at least one must fail on the
untouched fixture. Each check runs on a fresh copy in a temporary folder; the task folder is not changed.
This runs the graders on the host with the current Python, not in a sandbox: use it only on fixtures you wrote.
"""
from __future__ import annotations

import filecmp
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

TASK = Path(__file__).resolve().parent / "task"


def grade(ws: Path, spec: dict) -> bool:
    if spec["kind"] == "command":
        cmd = spec["command"].replace("{python}", f'"{sys.executable}"')
        return subprocess.run(cmd, cwd=ws, shell=True, capture_output=True).returncode == 0
    if spec["kind"] == "file_unchanged":
        return filecmp.cmp(ws / spec["path"], TASK / "fixture" / spec["path"], shallow=False)
    raise ValueError(f"unknown grader kind {spec['kind']}")


def run(with_solution: bool) -> list[bool]:
    task = tomllib.loads((TASK / "task.toml").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp) / "ws"
        shutil.copytree(TASK / "fixture", ws)
        if with_solution:
            shutil.copytree(TASK / "solution", ws, dirs_exist_ok=True)
        return [grade(ws, g) for g in task["grade"]]


def main() -> int:
    on_solution, on_fixture = run(True), run(False)
    print("solution:", on_solution, " fixture:", on_fixture)
    ok = all(on_solution) and not all(on_fixture)
    print("graders proven" if ok else "graders NOT proven")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
