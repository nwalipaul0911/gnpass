"""Tests for birthday parsing and date-token generation."""

from datetime import date

import pytest

from gnpass.dates import DateParseError, date_tokens, parse_birthday


@pytest.mark.parametrize(
    "raw",
    [
        "1998-07-21",
        "1998/07/21",
        "21-07-1998",
        "21/07/1998",
        "07/21/1998",
        "21.07.1998",
        "21 July 1998",
        "21 Jul 1998",
        "July 21, 1998",
        "Jul 21 1998",
        "19980721",
    ],
)
def test_parse_birthday_accepts_common_formats(raw):
    """Verify that supported day/month/year representations parse correctly."""
    assert parse_birthday(raw) == date(1998, 7, 21)


def test_parse_birthday_rejects_garbage():
    """Verify that invalid birthday text raises the project-specific error."""
    with pytest.raises(DateParseError):
        parse_birthday("not a date")


def test_date_tokens_contains_expected_values():
    """Verify that complete, concatenated, and year-shortened tokens exist."""
    tokens = date_tokens(date(1998, 7, 21))
    assert "1998" in tokens
    assert "98" in tokens
    assert "21" in tokens
    assert "07" in tokens
    assert "2107" in tokens
    assert "0721" in tokens
    assert "21071998" in tokens
    assert "07211998" in tokens


def test_date_tokens_zero_pads_single_digit_day_and_month():
    """Verify that zero-padded and bare day/month values are both included."""
    tokens = date_tokens(date(2001, 2, 3))
    assert "02" in tokens
    assert "03" in tokens
    # bare (non-padded) forms should also be present
    assert "2" in tokens
    assert "3" in tokens


def test_date_tokens_has_no_duplicates():
    """Verify that date token generation does not return duplicate values."""
    tokens = date_tokens(date(2000, 1, 1))
    assert len(tokens) == len(set(tokens))
