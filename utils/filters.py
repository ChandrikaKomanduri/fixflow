"""Pure filtering/sorting for the admin complaint list (unit-tested, no Streamlit)."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from config.constants import PRIORITIES
from utils.formatters import parse_complaint_id, to_ist

ALL = "All"
NOT_CLASSIFIED = "Not yet classified"

DATE_PRESETS = ["All time", "Today", "Last 7 days", "Last 30 days", "Custom range"]
SORT_OPTIONS = ["Newest first", "Oldest first", "Priority (Urgent first)"]


@dataclass(frozen=True)
class Filters:
    search: str = ""
    status: str = ALL
    category: str = ALL
    priority: str = ALL          # a priority, NOT_CLASSIFIED, or ALL
    date_from: date | None = None  # inclusive, IST calendar date
    date_to: date | None = None    # inclusive, IST calendar date


def preset_range(preset: str, today: date) -> tuple[date | None, date | None]:
    if preset == "Today":
        return today, today
    if preset == "Last 7 days":
        return today - timedelta(days=6), today
    if preset == "Last 30 days":
        return today - timedelta(days=29), today
    return None, None


def matches(c: dict, f: Filters) -> bool:
    if f.status != ALL and c["status"] != f.status:
        return False
    if f.category != ALL and c.get("admin_approved_category") != f.category:
        return False
    if f.priority == NOT_CLASSIFIED:
        if c.get("admin_approved_priority"):
            return False
    elif f.priority != ALL and c.get("admin_approved_priority") != f.priority:
        return False
    if f.date_from or f.date_to:
        day = to_ist(c["created_at"]).date()
        if f.date_from and day < f.date_from:
            return False
        if f.date_to and day > f.date_to:
            return False
    query = f.search.strip()
    if query:
        number = parse_complaint_id(query)
        q = query.lower()
        if not (
            (number is not None and c["complaint_number"] == number)
            or q in c["room_number"].lower()
            or q in c["description"].lower()
        ):
            return False
    return True


def apply(complaints: list[dict], f: Filters, sort: str = SORT_OPTIONS[0]) -> list[dict]:
    rows = [c for c in complaints if matches(c, f)]
    newest = lambda c: datetime.fromisoformat(c["created_at"].replace("Z", "+00:00"))  # noqa: E731
    if sort == "Oldest first":
        return sorted(rows, key=newest)
    rows = sorted(rows, key=newest, reverse=True)
    if sort == "Priority (Urgent first)":
        rank = {p: i for i, p in enumerate(reversed(PRIORITIES))}  # Urgent=0 ... Low=3
        # Unclassified last; stable sort keeps newest-first within each priority.
        rows = sorted(rows, key=lambda c: rank.get(c.get("admin_approved_priority"), len(PRIORITIES)))
    return rows
