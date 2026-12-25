import asyncio
import dataclasses
import sys
import types

import pytest

from conftest import load_listing

PKG = "cowork_rt_fake"


@pytest.fixture
def pkg(monkeypatch):
    """Synthetic package so the listings' relative imports (.domain, .message) resolve."""
    root = types.ModuleType(PKG)
    root.__path__ = []
    domain = types.ModuleType(PKG + ".domain")

    @dataclasses.dataclass
    class ToolCall:
        id: str
        name: str
        arguments: dict

    domain.ToolCall = ToolCall
    monkeypatch.setitem(sys.modules, PKG, root)
    monkeypatch.setitem(sys.modules, PKG + ".domain", domain)
    message = load_listing("ch23/message.py", name=PKG + ".message", package=PKG)
    monkeypatch.setitem(sys.modules, PKG + ".message", message)
    return types.SimpleNamespace(ToolCall=ToolCall, message=message)


def test_message_defaults(pkg):
    m = pkg.message.Message(role="user", content="hi")
    assert m.tool_calls == [] and m.provider_raw is None


def test_tool_calls_default_not_shared(pkg):
    a, b = pkg.message.Message("user", "a"), pkg.message.Message("user", "b")
    a.tool_calls.append(pkg.ToolCall("1", "read_file", {}))
    assert b.tool_calls == []


def test_round_trip_preserves_provider_raw_thinking_block(pkg):
    raw = {"content": [{"type": "thinking", "thinking": "t", "signature": "SIG=="}]}
    m = pkg.message.Message("assistant", [{"type": "text", "text": "ok"}],
                            [pkg.ToolCall("1", "edit_exact", {"p": "x"})], raw)
    d = dataclasses.asdict(m)
    back = pkg.message.Message(role=d["role"], content=d["content"],
                               tool_calls=[pkg.ToolCall(**c) for c in d["tool_calls"]],
                               provider_raw=d["provider_raw"])
    assert back == m
    assert back.provider_raw["content"][0]["signature"] == "SIG=="


def test_equality_distinguishes_provider_raw(pkg):
    a = pkg.message.Message("assistant", "x", provider_raw={"k": 1})
    b = pkg.message.Message("assistant", "x")
    assert a != b


@pytest.fixture
def port(pkg):
    pytest.importorskip("httpx", reason="httpx is not installed")
    return load_listing("ch23/model_port.py", name=PKG + ".model_port", package=PKG)


def test_stream_event_fields(port):
    e = port.StreamEvent("token", {"text": "a"})
    assert (e.event_type, e.data) == ("token", {"text": "a"})


def test_any_class_with_stream_turn_satisfies_the_port(port, pkg):
    class Fake:
        async def stream_turn(self, messages, tools):
            for ch in "ab":
                yield port.StreamEvent("token", {"text": ch})
            yield port.StreamEvent("done", {})

    client: port.ModelClient = Fake()  # structural typing only; Protocol is not runtime-checkable

    async def collect():
        return [e.event_type async for e in client.stream_turn([pkg.message.Message("user", "x")], [])]

    assert asyncio.run(collect()) == ["token", "token", "done"]


def test_anthropic_adapter_uses_placeholder_key_and_pipe_transport(port):
    pytest.importorskip("anthropic", reason="anthropic SDK is not installed")
    import httpx

    def handler(request):  # never called here; guarantees no real network transport is used
        raise AssertionError("no request expected")

    ad = port.AnthropicAdapter(httpx.MockTransport(handler))
    assert ad.client.api_key == "set-by-broker"


def test_ollama_adapter_default_endpoint(port):
    assert port.OllamaAdapter().endpoint == "http://localhost:11434"
    assert port.OllamaAdapter("http://x:1").endpoint == "http://x:1"
