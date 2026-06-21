"""An immutable sequence of messages with a token budget."""
from __future__ import annotations

import json
from dataclasses import dataclass, replace

from .message import Message
from .roles import Role


@dataclass(frozen=True, slots=True)
class Conversation:
    """An immutable sequence of messages with a token budget.

    ``append`` returns a NEW Conversation (persistent data-structure style),
    which is cheap at chat sizes and makes time-travel debugging trivial:
    every old reference still sees the exact old state.
    """

    messages: tuple[Message, ...] = ()
    max_tokens: int = 8192

    def __post_init__(self) -> None:
        if self.max_tokens < 1:
            raise ValueError("max_tokens must be positive")
        system_positions = [
            i for i, m in enumerate(self.messages) if m.role is Role.SYSTEM
        ]
        if system_positions and system_positions != [0]:
            raise ValueError("system message must be unique and first")

    @property
    def token_count(self) -> int:
        """Total estimated tokens across all messages."""
        return sum(m.token_count() for m in self.messages)

    def append(self, message: Message) -> "Conversation":
        """Return a new Conversation with ``message`` added to the end."""
        return replace(self, messages=(*self.messages, message))

    def fit_to_budget(self) -> "Conversation":
        """Sliding-window truncation: drop the oldest non-system messages
        until the conversation fits ``max_tokens``.

        The system prompt is always kept — losing it is a classic production
        bug ("why did the bot forget its instructions after a long chat?").
        """
        msgs = list(self.messages)
        system = [m for m in msgs if m.role is Role.SYSTEM]
        rest = [m for m in msgs if m.role is not Role.SYSTEM]
        while rest and sum(m.token_count() for m in system + rest) > self.max_tokens:
            rest.pop(0)  # drop oldest first
        return replace(self, messages=tuple(system + rest))

    def to_api(self) -> list[dict[str, str]]:
        """Convert to the list-of-dicts payload an LLM API expects."""
        return [m.to_api() for m in self.messages]

    def to_json(self) -> str:
        """Serialize the API payload to a JSON string."""
        return json.dumps(self.to_api())
