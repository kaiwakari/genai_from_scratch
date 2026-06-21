import pytest

from chatcore import Err, Ok, UnwrapError, partition_results, safe_parse_message


class TestResult:
    def test_ok_unwrap(self) -> None:
        assert Ok(5).unwrap() == 5
        assert Ok(5).unwrap_or(0) == 5

    def test_err_unwrap_raises(self) -> None:
        with pytest.raises(UnwrapError):
            Err("bad").unwrap()
        assert Err("bad").unwrap_or(42) == 42

    def test_map_chains_on_ok_short_circuits_on_err(self) -> None:
        assert Ok(2).map(lambda x: x * 10).unwrap() == 20
        e = Err("boom")
        assert e.map(lambda x: x * 10) is e

    def test_throwing_mapper_becomes_err(self) -> None:
        r = Ok(0).map(lambda x: 1 / x)
        assert not r.is_ok()
        assert isinstance(r.error, ZeroDivisionError)  # type: ignore[union-attr]

    def test_safe_parse_and_partition(self) -> None:
        raws = [
            {"role": "user", "content": "a"},
            {"role": "nope", "content": "b"},
            {"role": "assistant", "content": "c"},
        ]
        oks, errs = partition_results([safe_parse_message(r) for r in raws])
        assert [m.content for m in oks] == ["a", "c"]
        assert len(errs) == 1 and "nope" in errs[0]
