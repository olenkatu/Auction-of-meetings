import pytest

from auction.parsing import classify_comment


@pytest.mark.parametrize(
    ("text", "amount"),
    [
        ("5000", 5000),
        ("2000!!", 2000),
        ("@friend 500 грн 🔥", 500),
        ("5к", 5000),
        ("100к", 100_000),
        ("150 к", 150_000),
        ("1.5к", 1500),
        ("1,5 тис", 1500),
        ("10 000", 10_000),
        ("10.000 грн", 10_000),
        ("1,500", 1500),
        ("2.500", 2500),
        ("1 000 000", 1_000_000),
        ("500,50 грн", 500.5),
        ("500 грн 50 коп", 500.5),
    ],
)
def test_bids(text, amount):
    assert classify_comment(text) == ("bid", amount)


@pytest.mark.parametrize("text", ["+", "+500", "🔥🔥", "@friend", "!!!"])
def test_not_bids(text):
    assert classify_comment(text) == ("not_bid", None)


@pytest.mark.parametrize(
    "text",
    ["", "100-200", "50 10", "5 коп", "0", "1.500к", "ставлю 500", "п'ять тисяч", "1.000,000"],
)
def test_ambiguous_goes_to_review(text):
    assert classify_comment(text) == ("review", None)
