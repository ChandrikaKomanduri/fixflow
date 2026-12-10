"""The Python and database safety-keyword lists must never drift apart."""

import re
from pathlib import Path

from config.constants import SAFETY_TERMS_REGEX

ROOT = Path(__file__).resolve().parents[1]


def _sql_terms(sql_text: str) -> str:
    body = re.search(r"function public\.ff_has_safety_keywords.*?\$\$(.*?)\$\$", sql_text, re.S).group(1)
    joined = "".join(re.findall(r"'((?:[^']|'')*)'", body))      # concatenate the string pieces
    return re.fullmatch(r"\\m\((.*)\)\\M", joined).group(1)


def test_setup_sql_matches_python():
    assert _sql_terms((ROOT / "database/setup.sql").read_text(encoding="utf-8")) == SAFETY_TERMS_REGEX


def test_latest_migration_matches_python():
    migration = ROOT / "database/migrations/001_power_failure_safety_keywords.sql"
    assert _sql_terms(migration.read_text(encoding="utf-8")) == SAFETY_TERMS_REGEX
