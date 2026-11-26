"""Tests for JSON profile loading and validation."""

import json

import pytest

from gnpass.profile import ProfileLoadError, load_profile


def test_load_profile_normalizes_rich_json(tmp_path):
    """Verify that rich profile sections normalize into a usable profile."""
    path = tmp_path / "profile.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "identity": {
                    "full_name": "Jane Alice Doe",
                    "nickname": "Janie",
                    "birthday": "1998-07-21",
                },
                "family": {"partner": ["Mark Doe"], "siblings": ["Tom Doe"]},
                "work": {
                    "company": "Acme",
                    "company_aliases": ["AcmeCorp"],
                    "job_title": "Software Engineer",
                },
                "interests": {"hobbies": ["football", "gaming"]},
                "pets": [{"name": "Rex", "species": "dog"}],
                "custom": {"extra_words": ["Liverpool"]},
            }
        ),
        encoding="utf-8",
    )

    profile = load_profile(path)

    words = profile.base_words()
    assert "Jane" in words
    assert "Janie" in words
    assert "Mark" in words
    assert "Tom" in words
    assert "Acme" in words
    assert "Engineer" in words
    assert "Rex" in words
    assert "Liverpool" in words
    assert profile.birthday.isoformat() == "1998-07-21"


def test_load_profile_accepts_arbitrary_custom_fields(tmp_path):
    """Verify that custom JSON values contribute arbitrary search terms."""
    path = tmp_path / "profile.json"
    path.write_text(
        json.dumps({"custom": {"club": "Chess Club", "motto": "Never Give Up"}}),
        encoding="utf-8",
    )

    profile = load_profile(path)

    assert "Chess" in profile.base_words()
    assert "Never" in profile.base_words()


def test_load_profile_rejects_invalid_json(tmp_path):
    """Verify that malformed JSON produces a profile-loading error."""
    path = tmp_path / "profile.json"
    path.write_text("{not json", encoding="utf-8")

    with pytest.raises(ProfileLoadError, match="invalid JSON"):
        load_profile(path)


def test_load_profile_rejects_invalid_birthday(tmp_path):
    """Verify that an invalid birthday is reported through profile validation."""
    path = tmp_path / "profile.json"
    path.write_text(
        json.dumps({"identity": {"full_name": "Jane", "birthday": "not-a-date"}}),
        encoding="utf-8",
    )

    with pytest.raises(ProfileLoadError, match="Could not parse birthday"):
        load_profile(path)


def test_load_profile_rejects_non_object_root(tmp_path):
    """Verify that the JSON profile root must be an object."""
    path = tmp_path / "profile.json"
    path.write_text(json.dumps(["Jane"]), encoding="utf-8")

    with pytest.raises(ProfileLoadError, match="root must be an object"):
        load_profile(path)
