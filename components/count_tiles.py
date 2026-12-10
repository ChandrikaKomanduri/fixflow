"""Row of count tiles (wraps on small screens). Labels are always text."""

import html

import streamlit as st


def count_tiles(items: list[tuple[str, int, str]]) -> None:
    """items: (label, count, accent colour)."""
    tiles = "".join(
        f'<div class="ff-tile" style="--ff-accent:{colour}" role="group" aria-label="{html.escape(label)}: {count}">'
        f'<div class="ff-tile-num">{count}</div><div class="ff-tile-label">{html.escape(label)}</div></div>'
        for label, count, colour in items
    )
    st.html(f'<div class="ff-tiles">{tiles}</div>')
