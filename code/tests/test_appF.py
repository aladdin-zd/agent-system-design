"""Appendix F: the run records reproduce the book's figures, and the task's graders are proven."""
import re
import subprocess
import sys

from conftest import CODE_DIR, load_listing

APPF = CODE_DIR / "appF"


def test_recompute_matches_the_book():
    m = load_listing("appF/recompute.py")
    f5 = m.table_f5()
    assert f5["spent_usd"] == 0.00268195
    assert f5["cache_hit_rate"] == 0.7884
    assert f5["first_byte_ms_sum"] == 2124
    facts = m.audit_facts()
    assert facts["audit_seq"] == "54-74"
    assert facts["checkpoint_ms"] == 63.9
    assert facts["approvals"] == 3
    assert facts["tainted_by"] == ["command"]
    assert facts["decisions"] == [("proc.run", "R2", "ask"), ("fs.read", "R0", "auto"),
                                  ("fs.edit", "R1", "ask"), ("proc.run", "R2", "ask")]


def test_graders_pass_on_solution_and_fail_on_fixture():
    r = subprocess.run([sys.executable, "-B", str(APPF / "grader_proof.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "solution: [True, True]  fixture: [False, True]" in r.stdout


def test_records_are_redacted():
    for name in ("gateway.jsonl", "transcript.jsonl", "audit.jsonl", "result.json"):
        text = (APPF / name).read_text(encoding="utf-8")
        assert "Users\\\\" not in text and "Users\\" not in text, name
        models = set(re.findall(r'"model"\s*:\s*"([^"]*)"', text))
        assert models <= {"small-model"}, (name, models)
