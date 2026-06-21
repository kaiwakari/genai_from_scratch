from chatcore import Message, Role, SupportsTokens, total_tokens


class TestProtocol:
    def test_message_satisfies_protocol_structurally(self) -> None:
        assert isinstance(Message(Role.USER, "hi"), SupportsTokens)

    def test_any_duck_works_without_inheritance(self) -> None:
        class FakeChunk:  # no Message inheritance, no Protocol import
            def token_count(self) -> int:
                return 7

        items: list[SupportsTokens] = [Message(Role.USER, "hi"), FakeChunk()]
        assert total_tokens(items) == Message(Role.USER, "hi").token_count() + 7

    def test_non_conforming_object_fails_isinstance(self) -> None:
        assert not isinstance("just a string", SupportsTokens)
