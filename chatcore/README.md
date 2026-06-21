# chatcore

Typed domain models for LLM chat applications — **messages, conversations, and operation results** — built with modern, strictly-typed Python (frozen dataclasses, string enums, generics, and `Protocol`-based structural typing). Zero third-party dependencies.

This folder is a self-contained module within my learning repo. It's the "do it properly" version of week 1's typing exercise: the same objects every LLM app passes around, modeled the way production code (and interviews) expect.

## What's the idea

Most tutorials pass chat messages around as raw `dict`s. That works until a typo'd key, a mutated shared conversation, or one bad prompt crashing a 10,000-item batch job. `chatcore` shows the safer alternative:

- **Immutable, self-validating types.** A `Message` is a fact: once created it can't be mutated, can't be empty, and a `tool` message must name its tool. If a `Message` exists, it's valid.
- **Errors as values, not exceptions.** `Result[T, E]` lets a batch job return 9,990 successes and 10 typed failures instead of dying on the first bad input.
- **Structural typing.** `SupportsTokens` is a `Protocol`: anything with a `token_count()` fits a pipeline, no inheritance required.

## Run it

From inside this folder:

```bash
pip install -e ".[dev]"   # install with dev tools
pytest                    # run the 20 tests
python examples/demo.py   # end-to-end walkthrough
```

Requires Python 3.10+ (uses `X | Y` union syntax and `slots=True` dataclasses).

## Quick look

```python
from chatcore import Conversation, Message, Role

convo = (
    Conversation(max_tokens=8192)
    .append(Message(Role.SYSTEM, "You are a helpful assistant."))
    .append(Message(Role.USER, "What's the capital of France?"))
)

print(convo.token_count)   # estimated tokens across all messages
print(convo.to_api())      # the list-of-dicts payload an LLM API expects

# Conversations are immutable — append returns a NEW conversation:
convo2 = convo.append(Message(Role.ASSISTANT, "Paris."))
assert len(convo.messages) == 2   # the original is untouched
assert len(convo2.messages) == 3

# Drop oldest turns to stay under the context window — but never the system prompt:
fitted = convo.fit_to_budget()
assert fitted.messages[0].role is Role.SYSTEM
```

Parse a batch of untrusted input without `try/except` at the call site:

```python
from chatcore import safe_parse_message, partition_results

raws = [
    {"role": "user", "content": "hello"},
    {"role": "wizard", "content": "cast spell"},  # invalid role
    {"role": "tool", "content": "result"},          # tool without a name
]
oks, errs = partition_results([safe_parse_message(r) for r in raws])
print(len(oks), "parsed,", len(errs), "failed")   # 1 parsed, 2 failed
```

## The decisions behind it

| Decision | What & why |
|---|---|
| `frozen=True` dataclass | Messages are facts; facts don't mutate. Prevents silent corruption of shared conversation state. |
| `tuple` not `list` for messages | The container itself is immutable too, so nothing can `.append()` into shared state behind your back. |
| `str, Enum` for `Role` | A closed, typo-proof set that still serializes as a plain string for JSON. |
| Validation in `__post_init__` | Dataclasses don't validate by default. Doing it by hand shows exactly what Pydantic gives you for free. |
| `Result[T, E]` over exceptions | Errors become values you can collect and partition — composable across pipelines and batch jobs. |
| `Protocol` not `ABC` | Structural typing: any object with `token_count()` qualifies, including classes you don't own — no inheritance needed. |

## Layout

```
chatcore/
├── src/chatcore/
│   ├── roles.py           # Role enum + estimate_tokens()
│   ├── message.py         # Message (immutable, validated)
│   ├── conversation.py    # Conversation (budgeting + truncation)
│   ├── result.py          # Ok / Err / Result + batch helpers
│   └── protocols.py       # SupportsTokens protocol + total_tokens()
├── tests/                 # pytest suite, one file per module
├── examples/demo.py       # end-to-end walkthrough
└── pyproject.toml
```
