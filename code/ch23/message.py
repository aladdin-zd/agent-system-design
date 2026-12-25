from dataclasses import dataclass, field

from .domain import ToolCall


@dataclass
class Message:
    role: str
    content: str | list[dict]
    tool_calls: list[ToolCall] = field(default_factory=list)

    # Opaque container for vendor-specific blocks (for example thinking blocks)
    provider_raw: dict | None = None
