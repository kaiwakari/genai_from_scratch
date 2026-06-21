"""The immutable, self-validating chat message."""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from .roles import Role, estimate_tokens


@dataclass(frozen=True, slots=True)
class Message:
    """One chat message.

    Immutable on purpose: a message is a *fact that already happened*.
    "Edits" create new objects via :func:`dataclasses.replace`, so a
    conversation shared across your app can never be silently corrupted.

    ``frozen=True`` blocks mutation; ``slots=True`` drops the per-instance
    ``__dict__`` for lower memory and faster attribute access.
    """

    role: Role
    content: str
    name: str | None = None  # for TOOL messages: which tool produced this
    created_at: float = field(default_factory=time.time, compare=False)

    def __post_init__(self) -> None:
        # Coerce a plain string role ("user") into the enum (Role.USER).
        # The object is frozen, so we set the field via the low-level hook.
        if not isinstance(self.role, Role):
            object.__setattr__(self, "role", Role(self.role))
        if not self.content.strip():
            raise ValueError("message content must be non-empty")
        if self.role is Role.TOOL and not self.name:
            raise ValueError("tool messages require a name")

    def token_count(self) -> int:
        """Estimated tokens for this message (+4 fixed per-message overhead)."""
        return estimate_tokens(self.content) + 4

    def to_api(self) -> dict[str, str]:
        """Convert to the plain-dict wire format every provider roughly shares."""
        d = {"role": self.role.value, "content": self.content}
        if self.name:
            d["name"] = self.name
        return d
