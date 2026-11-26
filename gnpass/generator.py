"""Assemble the final candidate wordlist from a test subject's profile.

The generator works in layers of increasing size, selected with
``level``:

- ``basic``:  name parts and dates, with ordinary capitalization and a
  short list of common suffixes (1, 123, !, the current year, ...).
- ``medium``: everything in basic, plus leetspeak substitutions and
  name+date combinations (birthyear2026, 1998john, ...).
- ``full``:   everything in medium, plus two-word combinations
  (john+mary, petname+partnername, ...) and a longer suffix list.

Every layer only adds to the previous one, and the result is always
deduplicated. Candidate counts grow quickly, so ``max_candidates``
caps the output and ``min_length`` drops guesses too short to matter.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date

from gnpass import mutate
from gnpass.dates import date_tokens

LEVELS = ("basic", "medium", "full")

_MEDIUM_SUFFIXES = mutate.COMMON_SUFFIXES
_FULL_SUFFIXES = _MEDIUM_SUFFIXES + [
    "!@", "123!", "1!", "321", "00", "11", "88",
]


@dataclass
class Profile:
    """Known facts about a test subject used to build candidate passwords.

    Attributes:
        full_name: The subject's full name, including optional middle names.
        birthday: The subject's birthday, when available.
        nickname: An optional nickname or commonly used personal name.
        partner: An optional partner name.
        pet: An optional pet name.
        extra_words: Additional disclosed words or phrases.
        other_dates: Additional relevant dates, such as anniversaries.
    """

    full_name: str = ""
    birthday: date | None = None
    nickname: str | None = None
    partner: str | None = None
    pet: str | None = None
    extra_words: list[str] = field(default_factory=list)
    other_dates: list[date] = field(default_factory=list)

    def name_parts(self) -> list[str]:
        """Split the full name into cleaned, usable name components.

        Returns:
            A list containing one cleaned alphanumeric term per name part.
        """
        return [_clean(p) for p in self.full_name.split() if _clean(p)]

    def base_words(self) -> list[str]:
        """Collect and deduplicate all personal words used by the generator.

        Name parts, family terms, pet names, nicknames, and custom words are
        normalized and combined here. Deduplication is case-insensitive, but
        the casing from the first occurrence is retained.

        Returns:
            A deduplicated list of cleaned base words.
        """
        words: list[str] = list(self.name_parts())
        for extra in (self.nickname, self.partner, self.pet):
            if extra:
                words.extend(_term_parts(extra))
        for value in self.extra_words:
            words.extend(_term_parts(value))
        # Deduplicate case-insensitively while keeping first-seen casing.
        seen = set()
        unique = []
        for w in words:
            cleaned = _clean(w)
            if not cleaned:
                continue
            key = cleaned.lower()
            if key not in seen:
                seen.add(key)
                unique.append(cleaned)
        return unique


def _clean(text: str) -> str:
    """Strip accents and punctuation so words combine predictably.

    For example, ``O'Brien`` becomes ``OBrien`` and ``José`` becomes
    ``Jose``. The result is restricted to ASCII letters and digits.

    Args:
        text: Text to normalize.

    Returns:
        Cleaned alphanumeric text, or an empty string when none remains.
    """
    normalized = unicodedata.normalize("NFKD", text)
    ascii_only = normalized.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^A-Za-z0-9]", "", ascii_only)


def _term_parts(text: str) -> list[str]:
    """Split a phrase into individually useful alphanumeric terms.

    Args:
        text: A name or phrase containing one or more terms.

    Returns:
        Cleaned terms separated by whitespace or common punctuation.
    """
    parts = re.split(r"[\s/_.@+-]+", text)
    return [part for part in (_clean(part) for part in parts) if part]


def _word_forms(word: str, with_leet: bool) -> set[str]:
    """Build capitalization variants and optionally leetspeak variants.

    Args:
        word: The base word to transform.
        with_leet: Whether to include a leetspeak substitution pass.

    Returns:
        A set of generated casing and optional leetspeak forms.
    """
    forms = mutate.case_variants(word)
    if with_leet:
        leet = mutate.leetspeak(word)
        forms |= mutate.case_variants(leet)
    return forms


def generate(
    profile: Profile,
    level: str = "medium",
    max_candidates: int | None = 50_000,
    min_length: int = 4,
) -> list[str]:
    """Build a ranked, deduplicated candidate wordlist for a profile.

    Args:
        profile: The subject profile supplying words and dates.
        level: Candidate complexity: ``basic``, ``medium``, or ``full``.
        max_candidates: Maximum output entries, or ``None`` for no limit.
        min_length: Minimum candidate character count.

    Returns:
        Candidate passwords ordered by ascending length, then lexicographically.

    Raises:
        ValueError: If the level or numeric limits are invalid.
    """
    if level not in LEVELS:
        raise ValueError(f"level must be one of {LEVELS}, got {level!r}")
    if min_length < 0:
        raise ValueError("min_length must be zero or a positive integer")
    if max_candidates is not None and max_candidates <= 0:
        raise ValueError("max_candidates must be None or a positive integer")

    base_words = profile.base_words()
    dates = ([profile.birthday] if profile.birthday else []) + profile.other_dates
    tokens: set[str] = set()
    for birthday in dates:
        if birthday:
            tokens.update(date_tokens(birthday))
    token_list = sorted(tokens, key=lambda token: (len(token), token))
    use_leet = level in ("medium", "full")
    suffixes = _FULL_SUFFIXES if level == "full" else _MEDIUM_SUFFIXES

    candidates: set[str] = set()

    # Layer 1 (all levels): each word/date on its own, with affixes.
    for word in base_words:
        for form in _word_forms(word, with_leet=False):
            candidates |= mutate.with_affixes(form, suffixes=suffixes)
    for token in token_list:
        candidates.add(token)
        candidates |= mutate.with_affixes(token, suffixes=suffixes)

    if level in ("medium", "full"):
        # Layer 2: leetspeak variants, and word+date combinations.
        for word in base_words:
            for form in _word_forms(word, with_leet=True):
                candidates |= mutate.with_affixes(form, suffixes=suffixes)
            for form in mutate.case_variants(word):
                for token in token_list:
                    candidates.add(form + token)
                    candidates.add(token + form)

    if level == "full":
        # Layer 3: two-word combinations (name+pet, nickname+partner, ...).
        for i, word_a in enumerate(base_words):
            for word_b in base_words[i + 1:]:
                for form_a in mutate.case_variants(word_a):
                    for form_b in mutate.case_variants(word_b):
                        candidates.add(form_a + form_b)
                        candidates.add(form_b + form_a)

    filtered = [c for c in candidates if len(c) >= min_length]
    # Ranking by length first keeps the CLI output predictable and puts
    # the cheapest-looking candidates near the top of the wordlist.
    ranked = sorted(filtered, key=lambda pw: (len(pw), pw))

    if max_candidates is not None:
        ranked = ranked[:max_candidates]
    return ranked
