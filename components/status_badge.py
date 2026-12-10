"""Status and priority chips. Always text + colour, never colour alone."""

import html

import streamlit as st

from config.constants import PRIORITY_COLOURS, STATUS_COLOURS

_NEUTRAL = ("#3D4B5C", "#ECEFF3")


def _chip(text: str, colours: tuple[str, str], label: str) -> str:
    fg, bg = colours
    safe = html.escape(text)
    return (
        f'<span class="ff-chip" style="color:{fg};background:{bg}" '
        f'aria-label="{html.escape(label)}: {safe}">{safe}</span>'
    )


def status_chip_html(status: str) -> str:
    return _chip(status, STATUS_COLOURS.get(status, _NEUTRAL), "Status")


def priority_chip_html(priority: str | None) -> str:
    if not priority:
        return _chip("Not yet classified", _NEUTRAL, "Priority")
    return _chip(priority, PRIORITY_COLOURS.get(priority, _NEUTRAL), "Priority")


def status_chip(status: str) -> None:
    st.html(status_chip_html(status))


def priority_chip(priority: str | None) -> None:
    st.html(priority_chip_html(priority))
