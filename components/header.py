"""FixFlow wordmark header shown at the top of every page."""

import streamlit as st

from config.constants import INSTITUTION, TAGLINE


def render_header() -> None:
    # Static content only: no user-supplied text is placed in this HTML.
    st.html(
        f"""
        <div class="ff-header" role="banner">
          <div class="ff-wordmark" aria-label="FixFlow">Fix<span>Flow</span></div>
          <div class="ff-header-sub">{INSTITUTION} · {TAGLINE}</div>
        </div>
        """
    )
