"""Roles and token estimation — the smallest building blocks."""
from __future__ import annotations

from enum import Enum


class Role(str, Enum):
    """A closed, typo-proof set of chat roles.

    Subclassing ``str`` means each member *is* a real string, so it
    serializes cleanly with ``json.dumps`` while still being a fixed set.
    ``Role("user")`` round-trips back to ``Role.USER``.
    """

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


def estimate_tokens(text: str) -> int:
    """Crude token estimate: ~4 characters per token for English.

    This is OpenAI's rule of thumb. A real tokenizer is more accurate, but
    for *budgeting* the bias matters more than the noise — so we round UP
    (ceiling division) to never under-count and blow the context window.
    """
    return max(1, -(-len(text) // 4))  # ceil division trick
