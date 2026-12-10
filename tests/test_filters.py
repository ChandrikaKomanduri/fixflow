from datetime import date

from utils.filters import ALL, NOT_CLASSIFIED, Filters, apply, preset_range


def c(num, status="Submitted", cat=None, pri=None, room="A-101", desc="fan broken", created="2026-12-10T06:00:00+00:00"):
    return {"complaint_number": num, "status": status, "admin_approved_category": cat,
            "admin_approved_priority": pri, "room_number": room, "description": desc, "created_at": created}


ROWS = [
    c(1, "Submitted", None, None, "A-101", "Ceiling fan not working", "2026-12-01T05:00:00+00:00"),
    c(2, "Assigned", "Plumbing", "High", "B-205", "No water in taps", "2026-12-05T05:00:00+00:00"),
    c(3, "Resolved", "Electrical", "Urgent", "C-312", "Sparks from socket", "2026-12-10T05:00:00+00:00"),
    # 20:00 UTC on 10 Dec is 01:30 IST on 11 Dec
    c(4, "Reopened", "Electrical", "Low", "A-102", "Loose switch plate", "2026-12-10T20:00:00+00:00"),
]


def nums(rows):
    return [r["complaint_number"] for r in rows]


def test_no_filters_newest_first():
    assert nums(apply(ROWS, Filters())) == [4, 3, 2, 1]


def test_status_category_priority_combined():
    assert nums(apply(ROWS, Filters(category="Electrical"))) == [4, 3]
    assert nums(apply(ROWS, Filters(category="Electrical", priority="Urgent"))) == [3]
    assert nums(apply(ROWS, Filters(category="Electrical", status="Reopened"))) == [4]
    assert nums(apply(ROWS, Filters(priority=NOT_CLASSIFIED))) == [1]


def test_search_by_id_room_and_text():
    assert nums(apply(ROWS, Filters(search="FF-0002"))) == [2]
    assert nums(apply(ROWS, Filters(search="3"))) == [3]
    assert nums(apply(ROWS, Filters(search="a-10"))) == [4, 1]
    assert nums(apply(ROWS, Filters(search="SPARKS"))) == [3]
    assert nums(apply(ROWS, Filters(search="sparks", status="Submitted"))) == []


def test_date_range_uses_ist_calendar_days():
    assert nums(apply(ROWS, Filters(date_from=date(2026, 12, 11), date_to=date(2026, 12, 11)))) == [4]
    assert nums(apply(ROWS, Filters(date_from=date(2026, 12, 5), date_to=date(2026, 12, 10)))) == [3, 2]
    assert nums(apply(ROWS, Filters(date_to=date(2026, 12, 4)))) == [1]


def test_presets():
    today = date(2026, 12, 11)
    assert preset_range("Today", today) == (today, today)
    assert preset_range("Last 7 days", today) == (date(2026, 12, 5), today)
    assert preset_range("All time", today) == (None, None)


def test_sorting():
    assert nums(apply(ROWS, Filters(), "Oldest first")) == [1, 2, 3, 4]
    assert nums(apply(ROWS, Filters(), "Priority (Urgent first)")) == [3, 2, 4, 1]


def test_all_constant_means_no_filter():
    assert len(apply(ROWS, Filters(status=ALL, category=ALL, priority=ALL))) == 4
