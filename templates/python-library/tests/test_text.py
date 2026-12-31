import pytest

from python_library import slugify


@pytest.mark.parametrize(
    ("text", "expected"),
    [("  Two  words ", "two-words"), ("50% off!", "50-off"), ("日本", ""), ("", "")],
)
def test_slugify(text: str, expected: str) -> None:
    assert slugify(text) == expected


def test_a_cut_never_ends_with_a_dash() -> None:
    assert slugify("one two", max_length=4) == "one"


def test_max_length_must_make_sense() -> None:
    with pytest.raises(ValueError, match="at least 1"):
        slugify("text", max_length=0)
