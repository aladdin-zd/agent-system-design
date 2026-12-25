# Evaluation runner (sandboxed_eval_runner.py)
import subprocess
import json
import time
from pathlib import Path
from dataclasses import dataclass

@dataclass
class EvalResult:
    task_id: str
    passed: bool
    exit_code: int
    duration_seconds: float
    stdout: str
    stderr: str
    git_diff_stat: str

def run_verification_command(
    task_id: str,
    repo_path: Path,
    verification_command: list[str],
    timeout_seconds: int = 180
) -> EvalResult:
    """Grade one task by the exit code of its verification command. Applies no sandbox:
    call it from inside the Job Object and AppContainer of Chapters 4 and 6."""
    start_time = time.monotonic()

    # 1. Run the verification command in the task workspace
    try:
        proc = subprocess.run(
            verification_command,
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            encoding="utf-8",
            errors="replace"
        )
        duration = time.monotonic() - start_time
        exit_code = proc.returncode
        passed = (exit_code == 0)

        # 2. Capture diff stats
        diff_res = subprocess.run(
            ["git", "diff", "--stat"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            encoding="utf-8"
        )
        diff_stat = diff_res.stdout.strip()

        return EvalResult(
            task_id=task_id,
            passed=passed,
            exit_code=exit_code,
            duration_seconds=duration,
            stdout=proc.stdout[-2000:],  # Tail output
            stderr=proc.stderr[-2000:],
            git_diff_stat=diff_stat
        )
    except subprocess.TimeoutExpired:
        return EvalResult(
            task_id=task_id,
            passed=False,
            exit_code=124,  # Standard timeout exit code
            duration_seconds=timeout_seconds,
            stdout="",
            stderr=f"EXECUTION TIMEOUT EXCEEDED ({timeout_seconds}s)",
            git_diff_stat=""
        )
