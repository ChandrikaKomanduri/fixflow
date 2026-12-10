"""Status history list (newest first), shared by student and admin detail pages."""

import html
from collections.abc import Callable

import streamlit as st

from utils.formatters import format_datetime


def status_history(history: list[dict], who: Callable[[str], str]) -> None:
    """history rows: old_status, new_status, changed_by, remarks, created_at.
    who(changed_by_id) returns the display name for the person who made the change."""
    st.markdown("**Status history**")
    if not history:
        st.caption("No history recorded yet.")
        return
    items = []
    for h in history:
        change = (f"{html.escape(h['old_status'])} → {html.escape(h['new_status'])}"
                  if h["old_status"] else html.escape(h["new_status"]))
        remarks = f'<div>{html.escape(h["remarks"])}</div>' if h.get("remarks") else ""
        items.append(
            f'<li><div><strong>{change}</strong> · {html.escape(who(h["changed_by"]))}</div>{remarks}'
            f'<div class="ff-when">{format_datetime(h["created_at"])}</div></li>'
        )
    st.html(f'<ol class="ff-history">{"".join(reversed(items))}</ol>')
    st.caption("Newest first.")
