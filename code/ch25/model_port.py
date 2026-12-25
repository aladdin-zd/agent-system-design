# runtime/cowork_rt/ipc/model_port.py
from typing import Protocol, AsyncIterator
from dataclasses import dataclass

import httpx

from .message import Message


@dataclass
class StreamEvent:
    event_type: str  # "token", "tool_call", "thinking_delta", "done"
    data: dict


class ModelClient(Protocol):
    def stream_turn(
        self,
        messages: list[Message],
        tools: list[dict]
    ) -> AsyncIterator[StreamEvent]:
        """Streams tokens and tool calls from any LLM provider."""
        ...


# Anthropic Implementation
class AnthropicAdapter:
    def __init__(self, transport_pipe):
        # Uses the standard SDK over the pipe transport
        from anthropic import AsyncAnthropic
        self.client = AsyncAnthropic(
            api_key="set-by-broker",  # placeholder; the broker adds the real key
            http_client=httpx.AsyncClient(transport=transport_pipe)
        )

    async def stream_turn(self, messages, tools):
        # Maps domain messages to Anthropic format, preserving provider_raw
        anthropic_msgs = self._to_anthropic(messages)
        async with self.client.messages.stream(
            model="frontier-model",
            max_tokens=16000,  # required by the Messages API
            messages=anthropic_msgs,
            tools=tools,
            thinking={"type": "adaptive"}
        ) as stream:
            async for event in stream:
                yield self._to_domain_event(event)


# Local Ollama Implementation
class OllamaAdapter:
    def __init__(self, endpoint="http://localhost:11434"):
        self.endpoint = endpoint

    async def stream_turn(self, messages, tools):
        # Local Ollama API, reached through the broker pipe; no cloud credentials needed
        ollama_msgs = self._to_ollama(messages)
        ...
