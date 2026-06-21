import json

import pytest

from chatcore import Conversation, Message, Role


class TestConversation:
    def test_append_is_persistent(self) -> None:
        c1 = Conversation()
        c2 = c1.append(Message(Role.USER, "hi"))
        assert len(c1.messages) == 0  # old reference untouched
        assert len(c2.messages) == 1

    def test_system_must_be_first(self) -> None:
        with pytest.raises(ValueError):
            Conversation(
                messages=(
                    Message(Role.USER, "hi"),
                    Message(Role.SYSTEM, "be helpful"),
                )
            )

    def test_fit_to_budget_keeps_system_drops_oldest(self) -> None:
        c = Conversation(max_tokens=40).append(Message(Role.SYSTEM, "sys"))
        for i in range(10):
            c = c.append(Message(Role.USER, f"message number {i} with padding"))
        fitted = c.fit_to_budget()
        assert fitted.token_count <= 40
        assert fitted.messages[0].role is Role.SYSTEM
        # newest messages survive, oldest dropped
        assert "number 9" in fitted.messages[-1].content

    def test_round_trips_to_json(self) -> None:
        c = Conversation().append(Message(Role.USER, "hi"))
        assert json.loads(c.to_json()) == [{"role": "user", "content": "hi"}]
