"""Input validation shared by forms. The database re-checks everything.

Each validator returns (cleaned_value, error_message). error_message is None when valid.
"""

import re

from config.constants import (
    DESCRIPTION_MAX,
    DESCRIPTION_MIN,
    NAME_MAX,
    NAME_MIN,
    PASSWORD_MIN,
    REMARKS_MAX,
    ROOM_NUMBER_EXAMPLE,
    ROOM_NUMBER_PATTERN,
)

# Pragmatic email check: something@domain.tld, no spaces.
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")

Result = tuple[str, str | None]


def validate_name(value: str | None) -> Result:
    name = " ".join((value or "").split())
    if not name:
        return name, "Please enter your full name."
    if len(name) < NAME_MIN or len(name) > NAME_MAX:
        return name, f"Name must be between {NAME_MIN} and {NAME_MAX} characters."
    return name, None


def validate_email(value: str | None) -> Result:
    email = (value or "").strip().lower()
    if not email:
        return email, "Please enter your email address."
    if len(email) > 254 or not _EMAIL_PATTERN.match(email):
        return email, "Please enter a valid email address, for example name@example.com."
    return email, None


def validate_password(value: str | None, confirm: str | None = None) -> Result:
    password = value or ""
    if not password:
        return password, "Please enter a password."
    if len(password) < PASSWORD_MIN:
        return password, f"Password must be at least {PASSWORD_MIN} characters."
    if len(password) > 72:
        return password, "Password must be 72 characters or fewer."
    if confirm is not None and password != confirm:
        return password, "Passwords do not match."
    return password, None


def validate_room_number(value: str | None) -> Result:
    room = (value or "").strip().upper()
    if not room:
        return room, "Please enter your room number."
    if not ROOM_NUMBER_PATTERN.match(room):
        return room, (
            f"Room number must be one letter, a hyphen and three digits, for example {ROOM_NUMBER_EXAMPLE}."
        )
    return room, None


def validate_description(value: str | None) -> Result:
    text = (value or "").strip()
    if not text:
        return text, "Please describe the problem."
    if len(text) < DESCRIPTION_MIN:
        return text, f"Please add more detail: at least {DESCRIPTION_MIN} characters."
    if len(text) > DESCRIPTION_MAX:
        return text, f"Description is too long: maximum {DESCRIPTION_MAX} characters."
    return text, None


def validate_remarks(value: str | None, max_len: int = REMARKS_MAX) -> Result:
    text = (value or "").strip()
    if len(text) > max_len:
        return text, f"Please keep this to {max_len} characters or fewer."
    return text, None
