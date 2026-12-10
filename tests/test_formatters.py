from datetime import datetime, timezone

from utils.formatters import (
    escape_md, format_complaint_id, format_date, format_datetime, parse_complaint_id, truncate,
)


def test_ist_conversion_and_indian_format():
    # 10:15 UTC = 15:45 IST
    assert format_datetime("2026-12-11T10:15:30.123456+00:00") == "11/12/2026, 03:45 PM IST"
    assert format_date("2026-12-11T20:00:00+00:00") == "12/12/2026"   # crosses midnight in IST
    assert format_datetime(datetime(2026, 1, 5, 0, 0, tzinfo=timezone.utc)) == "05/01/2026, 05:30 AM IST"
    assert format_datetime(None) == "—"


def test_complaint_ids():
    assert format_complaint_id(7) == "FF-0007"
    assert format_complaint_id(12345) == "FF-12345"
    assert parse_complaint_id("FF-0007") == 7
    assert parse_complaint_id("ff7") == 7
    assert parse_complaint_id(" 12 ") == 12
    assert parse_complaint_id("fan") is None


def test_truncate_and_escape():
    assert truncate("short") == "short"
    assert truncate("a" * 100, 10) == "a" * 9 + "…"
    assert escape_md("**bold** [link](x)") == r"\*\*bold\*\* \[link\]\(x\)"
