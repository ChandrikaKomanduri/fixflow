"""Display formatting: IST dates (DD/MM/YYYY, 12-hour clock) and complaint IDs."""

import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from config.constants import TIMEZONE

IST = ZoneInfo(TIMEZONE)


def to_ist(value: str | datetime | None) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if value.tzinfo is None:  # treat naive values as UTC (database default)
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(IST)


def format_date(value: str | datetime | None) -> str:
    dt = to_ist(value)
    return dt.strftime("%d/%m/%Y") if dt else "—"


def format_datetime(value: str | datetime | None) -> str:
    """e.g. 11/12/2026, 03:45 PM IST"""
    dt = to_ist(value)
    return dt.strftime("%d/%m/%Y, %I:%M %p IST") if dt else "—"


def format_complaint_id(number: int | None) -> str:
    return f"FF-{number:04d}" if number is not None else "FF-????"


def parse_complaint_id(text: str) -> int | None:
    """Accepts 'FF-0007', 'ff7', '7' → 7. Returns None if not an ID."""
    cleaned = text.strip().upper().removeprefix("FF").lstrip("-").strip()
    return int(cleaned) if cleaned.isdigit() else None


def truncate(text: str | None, length: int = 80) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= length else text[: length - 1].rstrip() + "…"


_MD_SPECIAL = re.compile(r"([\\`*_{}\[\]()#+\-.!|<>~$])")


def escape_md(text: str | None) -> str:
    """Escape user text before placing it inside st.markdown."""
    return _MD_SPECIAL.sub(r"\\\1", text or "")
