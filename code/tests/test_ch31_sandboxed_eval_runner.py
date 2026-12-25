"""Runs verification commands in tmp_path only. The listing applies no sandbox itself (its docstring says so),
so these tests use harmless `python -c` commands."""
import shutil
import subprocess
import sys

import pytest

from conftest import load_listing


@pytest.fixture(scope="module")
def mod():
    return load_listing("ch31/sandboxed_eval_runner.py")


@pytest.fixture
def git_env(monkeypatch, tmp_path):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "nogitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def py(code):
    return [sys.executable, "-I", "-c", code]


def test_passing_command(mod, tmp_path):
    r = mod.run_verification_command("t1", tmp_path, py("print('hello')"))
    assert (r.task_id, r.passed, r.exit_code) == ("t1", True, 0)
    assert r.stdout.strip() == "hello" and r.stderr == ""
    assert r.duration_seconds >= 0


def test_failing_command_captures_exit_code_and_stderr(mod, tmp_path):
    r = mod.run_verification_command(
        "t2", tmp_path, py("import sys; sys.stderr.write('bad'); sys.exit(3)"))
    assert r.passed is False and r.exit_code == 3 and r.stderr == "bad"


def test_output_is_tailed_to_2000_chars(mod, tmp_path):
    r = mod.run_verification_command("t3", tmp_path, py("print('a'*1500 + 'b'*1500)"))
    assert len(r.stdout) == 2000 and r.stdout.endswith("b\n") or r.stdout.endswith("b")
    assert r.stdout.count("a") == 500 - 0 or r.stdout.count("a") <= 500


def test_runs_in_repo_path(mod, tmp_path):
    r = mod.run_verification_command("t4", tmp_path, py("import os; print(os.getcwd())"))
    assert r.stdout.strip().lower() == str(tmp_path).lower()


def test_timeout_returns_124(mod, tmp_path):
    r = mod.run_verification_command("t5", tmp_path, py("import time; time.sleep(10)"), timeout_seconds=1)
    assert r.passed is False and r.exit_code == 124
    assert r.duration_seconds == 1 and r.stdout == "" and r.git_diff_stat == ""
    assert "TIMEOUT" in r.stderr


def test_timeout_message_reports_actual_limit(mod, tmp_path):
    r = mod.run_verification_command("t6", tmp_path, py("import time; time.sleep(10)"), timeout_seconds=1)
    assert "180" not in r.stderr


@pytest.mark.skipif(shutil.which("git") is None, reason="git executable not available")
def test_git_diff_stat_reported(mod, tmp_path, git_env):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    f = tmp_path / "f.txt"
    f.write_bytes(b"one\n")
    subprocess.run(["git", "add", "f.txt"], cwd=tmp_path, check=True)
    r = mod.run_verification_command(
        "t7", tmp_path, py("open('f.txt','ab').write(b'two\\n')"))
    assert r.passed and "f.txt" in r.git_diff_stat and "1 insertion" in r.git_diff_stat


@pytest.mark.skipif(shutil.which("git") is None, reason="git executable not available")
def test_no_changes_gives_empty_diff_stat(mod, tmp_path, git_env):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    r = mod.run_verification_command("t8", tmp_path, py("pass"))
    assert r.git_diff_stat == ""


def test_non_utf8_output_does_not_crash(mod, tmp_path):
    r = mod.run_verification_command(
        "t9", tmp_path, py("import sys; sys.stdout.buffer.write(b'caf\\xe9')"))
    assert r.passed and r.stdout.startswith("caf")
