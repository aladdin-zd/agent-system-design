"""Recompute the figures of Appendix F from the run's own records.

    python recompute.py

Reads gateway.jsonl (one line per model exchange), rates.json, audit.jsonl and result.json from this folder.
Prints Table F-5 and the task totals, and checks each figure against what the broker recorded.
The model name and the local workspace path in the records are redacted; nothing else is changed.
Each audit record keeps its original hash, so the hash chain cannot be verified on the redacted copy.
"""
from __future__ import annotations

import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent


def load_jsonl(name: str) -> list[dict]:
    return [json.loads(l) for l in (HERE / name).read_text(encoding="utf-8").splitlines() if l.strip()]


def cost(row: dict, rates: dict) -> float:
    r = rates["usd_per_million_tokens"]
    return (row["input_tokens"] * r["input"] + row["cache_creation_input_tokens"] * r["cache_write"]
            + row["cache_read_input_tokens"] * r["cache_read"] + row["output_tokens"] * r["output"]) / 1e6


def table_f5() -> dict:
    rates = json.loads((HERE / "rates.json").read_text(encoding="utf-8"))
    rows = load_jsonl("gateway.jsonl")
    keys = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
    print("| Exchange | Input | Cache write | Cache read | Output | Metered USD | First response byte |")
    print("|---|---|---|---|---|---|---|")
    running = 0.0
    for i, row in enumerate(rows, 1):
        c = cost(row, rates)
        assert abs(c - row["cost_usd"]) < 1e-12, (i, c, row["cost_usd"])  # the broker's own figure
        running += c
        assert abs(running - row["spent_usd"]) < 1e-12, (i, running, row["spent_usd"])  # its running total
        print(f"| {i} | {row['input_tokens']:,} | {row['cache_creation_input_tokens']:,} | "
              f"{row['cache_read_input_tokens']:,} | {row['output_tokens']:,} | {c:.6f} | {row['ms_first_body']} ms |")
    tot = {k: sum(r[k] for r in rows) for k in keys}
    print(f"| Task | {tot['input_tokens']:,} | {tot['cache_creation_input_tokens']:,} | "
          f"{tot['cache_read_input_tokens']:,} | {tot['output_tokens']:,} | {running:.6f} | |")
    prompt = tot["input_tokens"] + tot["cache_creation_input_tokens"] + tot["cache_read_input_tokens"]
    out = {
        "spent_usd": round(running, 8),
        "cache_hit_rate": round(tot["cache_read_input_tokens"] / prompt, 4),
        "output_share_of_cost": round(tot["output_tokens"] * rates["usd_per_million_tokens"]["output"] / 1e6 / running, 3),
        "output_share_of_tokens": round(tot["output_tokens"] / (prompt + tot["output_tokens"]), 3),
        "first_byte_ms_sum": sum(r["ms_first_body"] for r in rows),
    }
    return out


def audit_facts() -> dict:
    recs = load_jsonl("audit.jsonl")
    seqs = [r["seq"] for r in recs]
    assert seqs == list(range(seqs[0], seqs[0] + len(seqs))), "audit sequence has a gap"
    for a, b in zip(recs, recs[1:]):
        assert b["prev_hash"] == a["hash"], "records are not linked in order"
    ev = [r["event"] for r in recs]
    decisions = [r["data"] for r in recs if r["event"] == "policy.decision"]
    return {
        "audit_seq": f"{seqs[0]}-{seqs[-1]}",
        "checkpoint_ms": round(sum(r["data"]["ms"] for r in recs if r["event"] == "checkpoint.create"), 1),
        "approvals": ev.count("approval.answer"),
        "tainted_by": [r["data"]["source"] for r in recs if r["event"] == "task.tainted"],
        "decisions": [(d["method"], d["risk"], d["outcome"]) for d in decisions],
    }


def main() -> None:
    f5 = table_f5()
    facts = audit_facts()
    result = json.loads((HERE / "result.json").read_text(encoding="utf-8"))
    assert abs(result["spent_usd"] - f5["spent_usd"]) < 1e-8
    assert abs(result["checkpoint_ms"] - facts["checkpoint_ms"]) < 0.05
    assert result["approvals"] == facts["approvals"]
    assert abs(result["cache_hit_rate"] - f5["cache_hit_rate"]) < 1e-4
    print(json.dumps(f5 | facts | {"grades": [(g["kind"], g["pass"]) for g in result["grades"]]}, indent=1))


if __name__ == "__main__":
    main()
