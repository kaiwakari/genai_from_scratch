"""Run me: python examples/demo.py

A tiny end-to-end tour of chatcore: build a budgeted conversation, flood it,
trim it back to size while keeping the system prompt, then parse a batch of
untrusted inputs into Results and partition successes from failures.
"""
from chatcore import (
    Conversation,
    Message,
    Role,
    partition_results,
    safe_parse_message,
)


def main() -> None:
    convo = (
        Conversation(max_tokens=100)
        .append(Message(Role.SYSTEM, "You are a credit-risk analyst assistant."))
        .append(Message(Role.USER, "Summarize the DPD trends for segment B."))
        .append(Message(Role.ASSISTANT, "Segment B 30+ DPD rose 40bps QoQ, driven by..."))
    )
    print(f"tokens={convo.token_count}/{convo.max_tokens}")

    for _ in range(10):
        convo = convo.append(Message(Role.USER, "And segment C? " * 5))

    fitted = convo.fit_to_budget()
    print(f"after flood: {convo.token_count} tokens -> fitted: {fitted.token_count}")
    print(f"system prompt survived: {fitted.messages[0].role is Role.SYSTEM}")

    raws = [
        {"role": "user", "content": "hello"},
        {"role": "wizard", "content": "cast spell"},  # invalid role
        {"role": "tool", "content": "result"},  # tool without a name
    ]
    oks, errs = partition_results([safe_parse_message(r) for r in raws])
    print(f"\nparsed={len(oks)} failed={len(errs)}")
    for e in errs:
        print(f"  err: {e[:60]}...")


if __name__ == "__main__":
    main()
