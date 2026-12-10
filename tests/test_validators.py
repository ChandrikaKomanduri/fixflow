import pytest

from config.constants import SAFETY_PATTERN
from utils.validators import (
    validate_description, validate_email, validate_name, validate_password,
    validate_remarks, validate_room_number,
)


@pytest.mark.parametrize("room", ["A-101", "B-205", "C-312", " a-101 ", "z-999"])
def test_valid_room_numbers_are_normalised(room):
    cleaned, err = validate_room_number(room)
    assert err is None
    assert cleaned == room.strip().upper()


@pytest.mark.parametrize("room", ["", "101", "A101", "AA-101", "A-10", "A-1011", "A_101", "1-101", "A-1O1"])
def test_invalid_room_numbers(room):
    assert validate_room_number(room)[1] is not None


@pytest.mark.parametrize("email", ["student@example.com", "Name.Surname@XIME.org", " a.b+c@mail.co.in "])
def test_valid_emails_lowercased(email):
    cleaned, err = validate_email(email)
    assert err is None and cleaned == email.strip().lower()


@pytest.mark.parametrize("email", ["", "plainaddress", "a@b", "a b@example.com", "@example.com", "a@@example.com"])
def test_invalid_emails(email):
    assert validate_email(email)[1] is not None


def test_name_rules():
    assert validate_name("  Priya   Sharma ") == ("Priya Sharma", None)
    assert validate_name("")[1] is not None
    assert validate_name("A")[1] is not None
    assert validate_name("x" * 101)[1] is not None


def test_password_rules():
    assert validate_password("longenough1")[1] is None
    assert validate_password("short")[1] is not None
    assert validate_password("")[1] is not None
    assert validate_password("longenough1", "different1")[1] == "Passwords do not match."
    assert validate_password("x" * 73)[1] is not None


def test_description_boundaries():
    assert validate_description("")[1] is not None
    assert validate_description("too short")[1] is not None          # 9 chars
    assert validate_description("0123456789")[1] is None             # exactly 10
    assert validate_description("x" * 1000)[1] is None
    assert validate_description("x" * 1001)[1] is not None
    assert validate_description("   0123456789   ")[0] == "0123456789"


def test_remarks_limit():
    assert validate_remarks("ok")[1] is None
    assert validate_remarks("x" * 501)[1] is not None


@pytest.mark.parametrize("text", [
    "Sparks coming from the switch board", "There is a FIRE in the corridor", "Bathroom flooding",
    "smell of gas leak near kitchen", "short circuit in socket", "got an electric shock from tap",
    "ceiling collapsed", "smoke from fan regulator", "burning smell", "This is an emergency",
])
def test_safety_keywords_detected(text):
    assert SAFETY_PATTERN.search(text)


@pytest.mark.parametrize("text", [
    "Ceiling fan makes a squeaking noise", "Wi-Fi is slow in the evening", "Cupboard handle is loose",
    "The tap is dripping", "Firewall blocks the hostel portal",   # 'firewall' must not match 'fire'
])
def test_safety_keywords_not_detected(text):
    assert not SAFETY_PATTERN.search(text)
