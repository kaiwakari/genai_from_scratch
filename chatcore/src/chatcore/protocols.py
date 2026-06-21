"""Structural ("duck") typing with a Protocol."""
from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class SupportsTokens(Protocol):
    """Anything with ``token_count() -> int`` satisfies this — no inheritance
    required. ``Message`` fits, and so would any future ``Document`` or
    ``Chunk`` class. This is how you type heterogeneous pipelines without
    forcing everything into one class hierarchy.
    """

    def token_count(self) -> int: ...


def total_tokens(items: list[SupportsTokens]) -> int:
    """Sum the token cost of any mix of token-bearing objects."""
    return sum(item.token_count() for item in items)
