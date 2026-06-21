"""Result[T, E] -- return errors as values instead of raising.

In a 10k-prompt batch job you want 9,990 successes and 10 typed failures,
not one exception killing the whole run. A ``Result`` is either an ``Ok``
holding a value or an ``Err`` holding an error, and both share the same
small interface so callers can handle them uniformly.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Generic, NoReturn, TypeVar

from .message import Message
from .roles import Role

T = TypeVar("T")  # success payload type
E = TypeVar("E")  # error payload type
U = TypeVar("U")


class UnwrapError(Exception):
    """Raised when ``unwrap()`` is called on an ``Err``."""

    def __init__(self, error: object) -> None:
        super().__init__(f"called unwrap() on Err({error!r})")
        self.error = error


@dataclass(frozen=True, slots=True)
class Ok(Generic[T]):
    """The success arm of a Result."""

    value: T

    def is_ok(self) -> bool:
        return True

    def unwrap(self) -> T:
        return self.value

    def unwrap_or(self, default: T) -> T:
        return self.value

    def map(self, fn: Callable[[T], U]) -> "Ok[U] | Err[Exception]":
        """Apply fn to the value. A throwing mapper becomes an Err,
        keeping map total (it never raises)."""
        try:
            return Ok(fn(self.value))
        except Exception as exc:  # noqa: BLE001 - intentional: turn into Err
            return Err(exc)


@dataclass(frozen=True, slots=True)
class Err(Generic[E]):
    """The failure arm of a Result."""

    error: E

    def is_ok(self) -> bool:
        return False

    def unwrap(self) -> NoReturn:
        raise UnwrapError(self.error)

    def unwrap_or(self, default: T) -> T:
        return default

    def map(self, fn: Callable[..., object]) -> "Err[E]":
        return self  # errors short-circuit: map is a no-op


# The modern union syntax IS the Result type.
Result = Ok[T] | Err[E]


def safe_parse_message(raw: dict[str, Any]) -> "Result[Message, str]":
    """Parse untrusted input into a Message, returning a Result.

    Batch callers can then partition successes from failures with zero
    try/except at the call site.
    """
    try:
        return Ok(
            Message(
                role=Role(raw["role"]),
                content=raw["content"],
                name=raw.get("name"),
            )
        )
    except (KeyError, ValueError) as exc:
        return Err(f"invalid message {raw!r}: {exc}")


def partition_results(
    results: "list[Result[T, E]]",
) -> tuple[list[T], list[E]]:
    """Split a pile of Results into (values, errors) -- the batch workhorse."""
    oks: list[T] = []
    errs: list[E] = []
    for r in results:
        if isinstance(r, Ok):
            oks.append(r.value)
        else:
            errs.append(r.error)
    return oks, errs
