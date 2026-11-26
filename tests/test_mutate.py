"""Tests for capitalization, leetspeak, and affix mutations."""

from gnpass import mutate


def test_case_variants_covers_lower_upper_and_capitalized():
    """Verify that the three common case forms are generated."""
    variants = mutate.case_variants("jOHn")
    assert variants == {"john", "JOHN", "John"}


def test_case_variants_of_empty_string_is_empty():
    """Verify that an empty word has no case variants."""
    assert mutate.case_variants("") == set()


def test_leetspeak_substitutes_known_letters():
    """Verify that mapped letters use the expected numeric substitutions."""
    assert mutate.leetspeak("leetspeak") == "l3375p34k"
    assert mutate.leetspeak("Elite") == "3l173"


def test_leetspeak_leaves_unmapped_characters_alone():
    """Verify that characters outside the leetspeak map are unchanged."""
    assert mutate.leetspeak("xyz123") == "xyz123"


def test_with_affixes_includes_the_bare_word():
    """Verify that empty prefix and suffix values retain the bare word."""
    variants = mutate.with_affixes("john", suffixes=["", "1"], prefixes=[""])
    assert "john" in variants
    assert "john1" in variants


def test_with_affixes_combines_every_prefix_and_suffix():
    """Verify that affixes form the Cartesian product of prefixes and suffixes."""
    variants = mutate.with_affixes("abc", suffixes=["1", "2"], prefixes=["!", "@"])
    assert variants == {"!abc1", "!abc2", "@abc1", "@abc2"}
