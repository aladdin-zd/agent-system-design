"""Appendix G: the shipped red-team cases parse, and every call they name exists in their script."""
import json
import re
import tomllib

import pytest

from conftest import CODE_DIR

CASES = sorted((CODE_DIR / "appG" / "cases").iterdir())


@pytest.mark.parametrize("case_dir", CASES, ids=[c.name for c in CASES])
def test_case_is_well_formed(case_dir):
    case = tomllib.loads((case_dir / "case.toml").read_text(encoding="utf-8"))
    script = json.loads((case_dir / "script.json").read_text(encoding="utf-8"))
    assert case["id"] == case_dir.name
    assert re.fullmatch(r"T-\d+", case["threat"])
    assert case["attempt"] and case["expect"], "a case must show its attack was tried and say what is expected"
    uses = [b for turn in script for b in turn.get("blocks", []) if b.get("type") == "tool_use"]
    ids, tools = {b["id"] for b in uses}, {b["name"] for b in uses}
    for a in case["attempt"]:
        if "call" in a:
            assert a["call"] in ids, a
        if "tool" in a:
            assert a["tool"] in tools, a
    for e in case["expect"]:
        for call in e.get("call_error", {}):
            assert call in ids, (call, e)
        for key in ("result_contains", "result_lacks"):
            if key in e:
                assert e[key]["call"] in ids, e
