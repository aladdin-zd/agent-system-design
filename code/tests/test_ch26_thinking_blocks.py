import copy
import json

import pytest

from conftest import CODE_DIR, listing_source

CH26 = CODE_DIR / "ch26"


def load_json(name):
    return json.loads((CH26 / name).read_text(encoding="utf-8"))


def run_strip(history):
    exec(compile(listing_source("ch26/strip_thinking_bug.py"), "strip_thinking_bug.py", "exec"),
         {"history": history})
    return history


def prefix_bytes(history, n):
    return json.dumps(history[:n], sort_keys=True).encode()


def test_counterexample_stripping_thinking_changes_cached_prefix():
    req = load_json("request_structure.json")
    before = copy.deepcopy(req["messages"])
    after = run_strip(copy.deepcopy(req["messages"]))
    # The assistant turn lost its thinking block ...
    assert before[1]["content"][0]["type"] == "thinking"
    assert [c["type"] for c in after[1]["content"]] == ["text"]
    # ... so every prefix that covers that turn (what prompt caching hashes) is different,
    assert prefix_bytes(before, 2) != prefix_bytes(after, 2)
    assert prefix_bytes(before, 3) != prefix_bytes(after, 3)
    # while the prefix before the stripped turn is unaffected.
    assert prefix_bytes(before, 1) == prefix_bytes(after, 1)


def test_counterexample_leaves_empty_assistant_content_list():
    """An assistant message holding only a thinking block becomes empty - an invalid message for the API."""
    h = run_strip([{"role": "assistant", "content": [{"type": "thinking", "thinking": "x", "signature": "s"}]}])
    assert h[0]["content"] == []


def test_counterexample_crashes_on_plain_string_assistant_content():
    with pytest.raises(TypeError):
        run_strip([{"role": "assistant", "content": "plain text answer"}])


def test_counterexample_keeps_other_blocks_and_user_messages():
    h = run_strip([
        {"role": "user", "content": [{"type": "thinking"}]},
        {"role": "assistant", "content": [{"type": "thinking"}, {"type": "text", "text": "a"},
                                           {"type": "tool_use", "id": "1"}]},
    ])
    assert h[0]["content"] == [{"type": "thinking"}]  # only assistant turns are touched
    assert [c["type"] for c in h[1]["content"]] == ["text", "tool_use"]


def test_thinking_block_fixture_is_complete():
    block = load_json("thinking_block.json")
    assert block["type"] == "thinking" and block["thinking"] and block["signature"]


def test_request_structure_matches_proxy_cache_policy():
    req = load_json("request_structure.json")
    names = [t["name"] for t in req["tools"]]
    assert names == sorted(names)  # deterministic tool order
    assert req["tools"][-1]["cache_control"] == {"type": "ephemeral"}
    assert req["system"][-1]["cache_control"] == {"type": "ephemeral"}
    for msg in req["messages"]:
        if msg["role"] == "assistant":
            for b in msg["content"]:
                if b["type"] == "thinking":
                    assert "signature" in b
