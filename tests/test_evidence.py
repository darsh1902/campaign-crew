import pytest

from evidence import is_quoted_from

SOURCES = ["RivalCup costs $75 and it’s dishwasher safe.", "Keeps coffee warm"]


@pytest.mark.parametrize(
    "quote",
    [
        "RivalCup costs $75",
        "$75",
        "rivalcup   COSTS",
        '"it\'s dishwasher safe."',
        "Keeps coffee warm",
    ],
)
def test_accepts_real_quotes(quote):
    assert is_quoted_from(quote, SOURCES)


@pytest.mark.parametrize(
    "quote",
    [
        "RivalCup costs $80",
        "$7",
        "RivalCup ... dishwasher safe",
        "dishwasher safe. Keeps coffee",
        "wash",
        "",
        "...",
    ],
)
def test_rejects_quotes_that_are_not_in_the_text(quote):
    assert not is_quoted_from(quote, SOURCES)
