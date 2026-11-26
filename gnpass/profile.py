"""Load and validate test-subject profiles from JSON."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from gnpass.dates import DateParseError, parse_birthday
from gnpass.generator import Profile


class ProfileLoadError(ValueError):
    """Raised when a profile file cannot be read or fails validation."""


def _string_values(value: Any) -> list[str]:
    """Flatten a JSON scalar or nested container into string values.

    Args:
        value: A JSON-like value from a profile document.

    Returns:
        Plain, non-empty string values; booleans are intentionally ignored.
    """
    if isinstance(value, str):
        stripped = value.strip()
        return [stripped] if stripped else []
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return [str(value)]
    if isinstance(value, list):
        result = []
        for item in value:
            result.extend(_string_values(item))
        return result
    if isinstance(value, dict):
        result = []
        for item in value.values():
            result.extend(_string_values(item))
        return result
    return []


def _mapping(value: Any, field: str) -> dict[str, Any]:
    """Validate that an optional profile section is a JSON object.

    Args:
        value: The section value to validate.
        field: The dotted field name used in validation errors.

    Returns:
        The mapping, or an empty dictionary for an omitted section.

    Raises:
        ProfileLoadError: If the value is present but not a JSON object.
    """
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ProfileLoadError(f"{field} must be a JSON object")
    return value


def _list_or_string(value: Any, field: str) -> list[str]:
    """Normalize an optional string or string-array profile field.

    Args:
        value: The field value to normalize.
        field: The dotted field name used in validation errors.

    Returns:
        A list of non-empty string values.

    Raises:
        ProfileLoadError: If the value has an unsupported shape or item type.
    """
    if value is None:
        return []
    if isinstance(value, str):
        return [value] if value.strip() else []
    if isinstance(value, list):
        result = []
        for index, item in enumerate(value):
            if not isinstance(item, str):
                raise ProfileLoadError(f"{field}[{index}] must be a string")
            if item.strip():
                result.append(item)
        return result
    raise ProfileLoadError(f"{field} must be a string or a JSON array of strings")


def _extract_terms(document: dict[str, Any]) -> list[str]:
    """Flatten arbitrary JSON values into useful candidate search terms.

    Date-like keys and known identifier or registration keys receive special
    handling so numeric identifiers are retained but date values are avoided.

    Args:
        document: The complete profile JSON object.

    Returns:
        A list of string terms discovered throughout the document.
    """
    excluded_keys = {
        "schema_version",
        "birthday",
        "birthdate",
        "anniversary",
    }
    date_key_fragments = ("date", "dates", "year")

    def visit(value: Any, key: str = "") -> list[str]:
        """Recursively collect terms below a JSON key.

        Args:
            value: The JSON value to inspect.
            key: The closest object key associated with the value.

        Returns:
            Search terms found in this value and its nested descendants.
        """
        lowered = key.lower()
        if lowered in excluded_keys:
            if lowered not in {"graduation_year", "class_year"}:
                return []
        if lowered in {"employee_id", "student_id", "postcode", "registration"}:
            return _string_values(value)
        if isinstance(value, dict):
            result = []
            for child_key, child_value in value.items():
                result.extend(visit(child_value, str(child_key)))
            return result
        if isinstance(value, list):
            result = []
            for item in value:
                result.extend(visit(item, key))
            return result
        if isinstance(value, str):
            if any(fragment in lowered for fragment in date_key_fragments):
                return []
            return [value]
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return [str(value)]
        return []

    terms = visit(document)
    return terms


def _extract_birthday(document: dict[str, Any]) -> date | None:
    """Extract and validate the primary birthday from a profile.

    Args:
        document: The complete profile JSON object.

    Returns:
        The parsed birthday, or ``None`` when it is omitted.

    Raises:
        ProfileLoadError: If the birthday is not a string or cannot be parsed.
    """
    identity = _mapping(document.get("identity"), "identity")
    raw = identity.get("birthday") or identity.get("birthdate")
    if raw is None:
        raw = document.get("birthday")
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise ProfileLoadError("birthday must be a string")
    try:
        return parse_birthday(raw)
    except DateParseError as exc:
        raise ProfileLoadError(str(exc)) from exc


def _extract_extra_dates(document: dict[str, Any]) -> list[date]:
    """Extract and validate anniversary or important-date entries.

    Args:
        document: The complete profile JSON object.

    Returns:
        A list of parsed additional dates.

    Raises:
        ProfileLoadError: If a date entry is not a string or cannot be parsed.
    """
    dates: list[date] = []
    date_sections = (
        document.get("dates"),
        document.get("identity"),
    )
    for section in date_sections:
        if not isinstance(section, dict):
            continue
        candidates = []
        for key in ("anniversary", "other_important_dates", "important_dates"):
            value = section.get(key)
            candidates.extend(value if isinstance(value, list) else [value] if value else [])
        for raw in candidates:
            if not isinstance(raw, str):
                raise ProfileLoadError("all dates must be strings")
            try:
                dates.append(parse_birthday(raw))
            except DateParseError as exc:
                raise ProfileLoadError(str(exc)) from exc
    return dates


def load_profile(path: str | Path) -> Profile:
    """Load a JSON profile and normalize it for candidate generation.

    Args:
        path: Path to a UTF-8 JSON profile document.

    Returns:
        A normalized ``Profile`` ready for candidate generation.

    Raises:
        ProfileLoadError: If reading, JSON decoding, or profile validation fails.
    """
    profile_path = Path(path)
    try:
        with profile_path.open("r", encoding="utf-8") as fh:
            document = json.load(fh)
    except json.JSONDecodeError as exc:
        raise ProfileLoadError(
            f"invalid JSON in {profile_path}: line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc
    except OSError as exc:
        raise ProfileLoadError(f"could not read profile {profile_path}: {exc}") from exc

    if not isinstance(document, dict):
        raise ProfileLoadError("the profile JSON root must be an object")

    identity = _mapping(document.get("identity"), "identity")
    family = _mapping(document.get("family"), "family")
    work = _mapping(document.get("work"), "work")
    interests = _mapping(document.get("interests"), "interests")
    custom = _mapping(document.get("custom"), "custom")

    full_name = identity.get("full_name")
    if full_name is not None and not isinstance(full_name, str):
        raise ProfileLoadError("identity.full_name must be a string")

    nickname = identity.get("nickname")
    if nickname is not None and not isinstance(nickname, str):
        raise ProfileLoadError("identity.nickname must be a string")

    partner_values = family.get("partner")
    partner = None
    if isinstance(partner_values, str):
        partner = partner_values
    elif isinstance(partner_values, list) and partner_values:
        partner = partner_values[0] if isinstance(partner_values[0], str) else None
    elif partner_values is not None:
        raise ProfileLoadError("family.partner must be a string or array of strings")

    pet_values = document.get("pets")
    pet = None
    if isinstance(pet_values, list):
        for item in pet_values:
            if isinstance(item, dict) and isinstance(item.get("name"), str):
                pet = item["name"]
                break
            if isinstance(item, str):
                pet = item
                break
    elif isinstance(pet_values, str):
        pet = pet_values
    elif pet_values is not None:
        raise ProfileLoadError("pets must be a string or JSON array")

    custom_extra = _list_or_string(custom.get("extra_words"), "custom.extra_words")
    terms = _extract_terms(document)
    terms.extend(custom_extra)

    return Profile(
        full_name=full_name or "",
        birthday=_extract_birthday(document),
        nickname=nickname,
        partner=partner,
        pet=pet,
        extra_words=terms,
        other_dates=_extract_extra_dates(document),
    )
