"""chatcore — typed domain models for LLM chat applications.

A tiny, dependency-free library that models the core objects every LLM app
passes around: roles, messages, conversations, and operation results — built
with modern, strictly typed Python (frozen dataclasses, enums, generics, and
Protocols).
"""
from __future__ import annotations

from .conversation import Conversation
from .message import Message
from .protocols import SupportsTokens, total_tokens
from .result import (
    Err,
    Ok,
    Result,
    UnwrapError,
    partition_results,
    safe_parse_message,
)
from .roles import Role, estimate_tokens

__version__ = "0.1.0"

__all__ = [
    "Role",
    "estimate_tokens",
    "Message",
    "Conversation",
    "Ok",
    "Err",
    "Result",
    "UnwrapError",
    "safe_parse_message",
    "partition_results",
    "SupportsTokens",
    "total_tokens",
]
