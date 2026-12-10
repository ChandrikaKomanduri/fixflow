"""Reusable complaint summary card (used in the student list)."""

import html

import streamlit as st

from components.navigation import PAGES
from components.status_badge import status_chip_html
from config.constants import STATUS_AWAITING
from utils.formatters import format_complaint_id, format_date, truncate


def complaint_card(complaint: dict, detail_page: str = "student_complaint_detail") -> None:
    number = complaint["complaint_number"]
    with st.container(border=True):
        st.html(
            f"""
            <div style="display:flex;justify-content:space-between;align-items:center;gap:.5rem;flex-wrap:wrap">
              <strong style="color:#1E3A5F">{format_complaint_id(number)}</strong>
              {status_chip_html(complaint["status"])}
            </div>
            <div style="margin:.35rem 0 .1rem 0">{html.escape(truncate(complaint["description"], 110))}</div>
            <div style="color:#5F6B7A;font-size:.82rem">
              Submitted {format_date(complaint["created_at"])} · Room {html.escape(complaint["room_number"])}
            </div>
            """
        )
        if complaint["status"] == STATUS_AWAITING:
            st.caption(":material/notification_important: Repair done: please confirm whether it's fixed.")
        st.page_link(
            PAGES[detail_page].path,
            label="View details",
            icon=":material/chevron_right:",
            query_params={"id": str(number)},
        )
