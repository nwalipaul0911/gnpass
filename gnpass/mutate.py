"""Mutations that turn a plain base word into common password variants
type: different capitalization, leetspeak substitutions, and the
handful of prefixes and suffixes people tack on to satisfy a password
policy.
"""

from __future__ import annotations

# Common "complexity rule" suffixes, roughly ordered by how often they
# show up in leaked password studies.
COMMON_SUFFIXES = [
    "", "1", "12", "123", "1234", "2023", "2024", "2025", "2026",
    "!", "!!", "@", "#", "$", "01", "007", "99", "69",
]

COMMON_PREFIXES = ["", "!", "@", "#"]

# One substitution per letter, chosen to match the most common leetspeak
# convention. Kept to a single mapping (not multiple options per letter)
# to avoid a combinatorial explosion; see generator.leet_variants for
# how multiple letters are combined.
_LEET_MAP = str.maketrans({
    "a": "4", "A": "4",
    "e": "3", "E": "3",
    "i": "1", "I": "1",
    "o": "0", "O": "0",
    "s": "5", "S": "5",
    "t": "7", "T": "7",
})


def case_variants(word: str) -> set[str]:
    """Generate common capitalization variants for a word.

    Args:
        word: The base word to transform.

    Returns:
        A set containing lowercase, uppercase, and capitalized forms. Empty
        input produces an empty set.
    """
    if not word:
        return set()
    return {
        word.lower(),
        word.upper(),
        word.capitalize(),
    }


def leetspeak(word: str) -> str:
    """Apply the project's standard leetspeak substitutions.

    The mapping replaces A/a, E/e, I/i, O/o, S/s, and T/t with their
    commonly used numeric equivalents. Characters without a mapping are
    preserved unchanged.

    Args:
        word: The text to transform.

    Returns:
        The text after a single leetspeak substitution pass.
    """
    return word.translate(_LEET_MAP)


def with_affixes(word: str, suffixes=None, prefixes=None) -> set[str]:
    """Attach every configured prefix and suffix to a word.

    Args:
        word: The base text to decorate.
        suffixes: Optional suffix values; defaults to ``COMMON_SUFFIXES``.
        prefixes: Optional prefix values; defaults to ``COMMON_PREFIXES``.

    Returns:
        A set containing every prefix-word-suffix combination.
    """
    suffixes = COMMON_SUFFIXES if suffixes is None else suffixes
    prefixes = COMMON_PREFIXES if prefixes is None else prefixes
    # Every prefix/suffix combination is retained in a set to remove
    # accidental duplicates when the caller supplies overlapping values.
    return {p + word + s for p in prefixes for s in suffixes}
