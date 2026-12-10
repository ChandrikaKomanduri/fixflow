"""Global CSS: FixFlow wordmark, chips, cards and phone-width tweaks."""

import streamlit as st

from config.constants import PRIMARY_COLOUR

_CSS = f"""
<style>
  :root {{ --ff-primary: {PRIMARY_COLOUR}; --ff-muted: #5F6B7A; --ff-border: #E2E6EC; }}

  /* Header / wordmark */
  .ff-header {{ display: flex; align-items: baseline; gap: .75rem; flex-wrap: wrap;
               border-bottom: 1px solid var(--ff-border); padding-bottom: .6rem; margin-bottom: 1.25rem; }}
  .ff-wordmark {{ font-size: 1.6rem; font-weight: 800; letter-spacing: -.02em; color: var(--ff-primary);
                  line-height: 1; }}
  .ff-wordmark span {{ font-weight: 500; opacity: .75; }}
  .ff-header-sub {{ color: var(--ff-muted); font-size: .85rem; }}

  /* Status / priority chips: always text + colour */
  .ff-chip {{ display: inline-block; padding: .12rem .55rem; border-radius: 999px; font-size: .78rem;
              font-weight: 600; white-space: nowrap; border: 1px solid currentColor; line-height: 1.5; }}

  /* Tighter layout on phones */
  @media (max-width: 640px) {{
    .block-container {{ padding: 1rem .9rem 3rem .9rem !important; }}
    .ff-wordmark {{ font-size: 1.35rem; }}
    .ff-header-sub {{ font-size: .78rem; }}
    h1 {{ font-size: 1.5rem !important; }}
    h2, h3 {{ font-size: 1.2rem !important; }}
  }}
</style>
"""


def inject_css() -> None:
    st.html(_CSS)
