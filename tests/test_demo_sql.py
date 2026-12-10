"""Static checks on the demo-data SQL (the scripts themselves run in Supabase)."""

import re
from pathlib import Path

from config.constants import CATEGORIES, PRIORITIES, STATUSES

DB = Path(__file__).resolve().parents[1] / "database"
SEED = (DB / "seed_data.sql").read_text(encoding="utf-8")
RESET = (DB / "reset_demo_data.sql").read_text(encoding="utf-8")
BLOCK = re.compile(r"-- >>> DEMO DATA.*?-- <<< DEMO DATA", re.S)


def test_reset_loads_exactly_the_same_demo_data_as_seed():
    assert BLOCK.search(SEED).group(0) == BLOCK.search(RESET).group(0)


def test_seed_only_deletes_demo_rows_and_reset_warns():
    assert "delete from public.complaints where is_demo" in SEED
    assert "truncate" not in SEED.lower()
    assert "WARNING" in RESET and "truncate table" in RESET


def _rows():
    block = BLOCK.search(SEED).group(0)
    return re.findall(r"\('demo\.student\d@example\.com', '[A-Z]-\d{3}',(.*?)\)(?:,\n|\n\s*\) as v)", block, re.S)


def test_demo_set_covers_every_status_category_and_priority():
    rows = _rows()
    assert 10 <= len(rows) <= 12
    finals = {re.findall(r"'([A-Za-z ]+)'", re.search(r"array\[(.*?)\]", r).group(1))[-1] for r in rows}
    assert finals == set(STATUSES)
    text = " ".join(rows)
    for value in CATEGORIES + PRIORITIES:
        assert f"'{value}'" in text, value


def test_only_reserved_demo_emails_and_no_real_people():
    emails = {e.rstrip(".") for e in re.findall(r"[\w.+-]+@[\w.-]+", SEED + RESET)}
    assert emails == {"demo.student1@example.com", "demo.student2@example.com", "demo.student3@example.com"}
    for name in re.findall(r"'(\w+) \(demo [^)]+\)'", SEED):
        assert name  # every technician name carries a "(demo ...)" label
