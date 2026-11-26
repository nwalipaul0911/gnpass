"""Parse birthdays in common written formats and expand them into
the short numeric tokens people tend to build passwords from.
"""

from __future__ import annotations

from datetime import date

# Formats checked in order. Keep day-first and month-first variants both
# available since real-world input is inconsistent.
_FORMATS = [
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%m-%d-%Y",
    "%m/%d/%Y",
    "%d.%m.%Y",
    "%d %B %Y",
    "%d %b %Y",
    "%B %d, %Y",
    "%B %d %Y",
    "%b %d, %Y",
    "%b %d %Y",
    "%Y%m%d",
]


class DateParseError(ValueError):
    """Raised when a birthday string matches none of the supported formats."""


def parse_birthday(raw: str) -> date:
    """Parse a birthday string using the supported date formats.

    Args:
        raw: A birthday as a non-empty date string.

    Returns:
        The parsed ``datetime.date`` value.

    Raises:
        DateParseError: If no configured format recognizes the input.
    """
    from datetime import datetime

    text = raw.strip()
    for fmt in _FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise DateParseError(
        f"Could not parse birthday {raw!r}. Try a format like 1998-07-21, "
        "21/07/1998, 07/21/1998, or '21 July 1998'."
    )


def date_tokens(d: date) -> list[str]:
    """Return the short numeric strings people build passwords from.

    Includes the full year, two-digit year, zero-padded and bare day and
    month, and common concatenations such as DDMM, MMDD and DDMMYYYY.
    """
    yyyy = f"{d.year:04d}"
    yy = yyyy[-2:]
    dd = f"{d.day:02d}"
    mm = f"{d.month:02d}"
    d_bare = str(d.day)
    m_bare = str(d.month)

    # Preserve multiple representations because users mix padded and bare
    # components, and some concatenate day/month in either order.
    tokens = {
        yyyy, yy, dd, mm, d_bare, m_bare,
        dd + mm, mm + dd, dd + mm + yyyy, mm + dd + yyyy,
        dd + mm + yy, mm + dd + yy, yyyy + mm + dd,
        d_bare + m_bare, m_bare + d_bare,
    }
    return sorted(tokens, key=len)
