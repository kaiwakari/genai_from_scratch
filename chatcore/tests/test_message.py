import pytest

from chatcore import Message, Role, estimate_tokens


class TestMessage:
    def test_basic_construction(self) -> None:
        m = Message(Role.USER, "hi")
        assert m.role is Role.USER and m.content == "hi"

    def test_string_role_coerced(self) -> None:
        m = Message("user", "hi")  # type: ignore[arg-type]
        assert m.role is Role.USER

    def test_rejects_empty_content(self) -> None:
        with pytest.raises(ValueError):
            Message(Role.USER, "   ")

    def test_tool_requires_name(self) -> None:
        with pytest.raises(ValueError):
            Message(Role.TOOL, "result")
        assert Message(Role.TOOL, "result", name="calculator").name == "calculator"

    def test_immutable(self) -> None:
        m = Message(Role.USER, "hi")
        with pytest.raises(AttributeError):  # frozen dataclass
            m.content = "changed"  # type: ignore[misc]

    def test_equality_ignores_timestamp(self) -> None:
        a = Message(Role.USER, "hi", created_at=1.0)
        b = Message(Role.USER, "hi", created_at=2.0)
        assert a == b  # compare=False on created_at

    def test_to_api_wire_format(self) -> None:
        m = Message(Role.TOOL, "42", name="calc")
        assert m.to_api() == {"role": "tool", "content": "42", "name": "calc"}

    def test_token_estimate_rounds_up(self) -> None:
        assert estimate_tokens("a") == 1
        assert estimate_tokens("abcde") == 2  # ceil(5/4)
