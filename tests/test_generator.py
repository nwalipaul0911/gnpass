"""Tests for profile normalization and candidate generation behavior."""

from datetime import date

import pytest

from gnpass.generator import Profile, generate


def test_profile_base_words_cleans_and_dedupes():
    """Verify punctuation cleaning and case-insensitive deduplication."""
    profile = Profile(full_name="Jane O'Brien", nickname="jane", pet="Rex")
    # "jane" (from nickname) duplicates "Jane" case-insensitively and is dropped;
    # punctuation in "O'Brien" is stripped.
    assert profile.base_words() == ["Jane", "OBrien", "Rex"]


def test_generate_basic_contains_name_with_suffix():
    """Verify that basic generation combines names with ordinary affixes."""
    profile = Profile(full_name="John Smith")
    candidates = generate(profile, level="basic", max_candidates=None, min_length=1)
    assert "John123" in candidates
    assert "john" in candidates
    assert "JOHN!" in candidates


def test_generate_includes_birthday_based_candidates():
    """Verify that birthday components are emitted as standalone candidates."""
    profile = Profile(full_name="John Smith", birthday=date(1998, 7, 21))
    candidates = generate(profile, level="basic", max_candidates=None, min_length=1)
    assert "1998" in candidates
    assert "21071998" in candidates


def test_generate_medium_adds_leetspeak_and_name_date_combo():
    """Verify that medium generation adds leetspeak and name-date combinations."""
    profile = Profile(full_name="John Smith", birthday=date(1998, 7, 21))
    candidates = generate(profile, level="medium", max_candidates=None, min_length=1)
    assert "J0hn" in candidates  # leetspeak variant of "John"
    assert "John1998" in candidates  # name + birth year combination


def test_generate_full_adds_two_word_combination():
    """Verify that full generation combines pairs of personal words."""
    profile = Profile(full_name="John", pet="Rex")
    candidates = generate(profile, level="full", max_candidates=None, min_length=1)
    assert "JohnRex" in candidates
    assert "RexJohn" in candidates


def test_generate_levels_are_increasingly_inclusive():
    """Verify that candidate sets grow monotonically across complexity levels."""
    profile = Profile(full_name="John Smith", pet="Rex", birthday=date(1998, 7, 21))
    basic = set(generate(profile, level="basic", max_candidates=None, min_length=1))
    medium = set(generate(profile, level="medium", max_candidates=None, min_length=1))
    full = set(generate(profile, level="full", max_candidates=None, min_length=1))
    assert basic <= medium <= full
    assert len(basic) < len(medium) < len(full)


def test_generate_respects_min_length():
    """Verify that the minimum length filter removes short candidates."""
    profile = Profile(full_name="Jo", birthday=date(1998, 7, 21))
    candidates = generate(profile, level="basic", max_candidates=None, min_length=6)
    assert all(len(c) >= 6 for c in candidates)
    assert "Jo" not in candidates


def test_generate_respects_max_candidates_cap():
    """Verify that the result count does not exceed the configured cap."""
    profile = Profile(full_name="John Smith", pet="Rex", birthday=date(1998, 7, 21))
    candidates = generate(profile, level="full", max_candidates=10, min_length=1)
    assert len(candidates) == 10


def test_generate_output_has_no_duplicates():
    """Verify that the final candidate list contains unique values."""
    profile = Profile(full_name="John Smith", pet="Rex", birthday=date(1998, 7, 21))
    candidates = generate(profile, level="full", max_candidates=None, min_length=1)
    assert len(candidates) == len(set(candidates))


def test_generate_is_ranked_shortest_first():
    """Verify that candidates are ordered from shortest to longest."""
    profile = Profile(full_name="John Smith", birthday=date(1998, 7, 21))
    candidates = generate(profile, level="basic", max_candidates=None, min_length=1)
    lengths = [len(c) for c in candidates]
    assert lengths == sorted(lengths)


def test_generate_rejects_unknown_level():
    """Verify that an unsupported complexity level raises an error."""
    profile = Profile(full_name="John")
    with pytest.raises(ValueError):
        generate(profile, level="extreme")


def test_generate_with_no_birthday_still_works():
    """Verify that name-only profiles produce candidates without dates."""
    profile = Profile(full_name="John Smith")
    candidates = generate(profile, level="medium", max_candidates=None, min_length=1)
    assert len(candidates) > 0


def test_generate_includes_extra_profile_terms():
    """Verify that custom profile phrases contribute individual terms."""
    profile = Profile(full_name="John", extra_words=["Acme", "Liverpool FC", "Software Engineer"])
    candidates = generate(profile, level="basic", max_candidates=None, min_length=1)
    assert "Acme" in candidates
    assert "Liverpool" in candidates
    assert "Engineer" in candidates


def test_generate_rejects_invalid_limits():
    """Verify that zero candidate caps and negative lengths are rejected."""
    profile = Profile(full_name="John")
    with pytest.raises(ValueError):
        generate(profile, max_candidates=0)
    with pytest.raises(ValueError):
        generate(profile, min_length=-1)
