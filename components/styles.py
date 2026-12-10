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

  /* Count tiles: wrap into as many columns as fit (2-3 on phones) */
  .ff-tiles {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: .5rem;
               margin: .25rem 0 1rem 0; }}
  .ff-tile {{ border: 1px solid var(--ff-border); border-left: 4px solid var(--ff-accent, var(--ff-primary));
              border-radius: 8px; padding: .45rem .65rem; background: #fff; }}
  .ff-tile-num {{ font-size: 1.35rem; font-weight: 700; color: #1F2933; line-height: 1.2; }}
  .ff-tile-label {{ font-size: .78rem; color: var(--ff-muted); }}

  /* Status history timeline (plain list) */
  .ff-history {{ list-style: none; padding-left: 0; margin: 0; }}
  .ff-history li {{ border-left: 2px solid var(--ff-border); padding: 0 0 .8rem .9rem; position: relative; }}
  .ff-history li::before {{ content: ""; width: 10px; height: 10px; border-radius: 50%; background: var(--ff-primary);
                           position: absolute; left: -6px; top: .3rem; }}
  .ff-history .ff-when {{ color: var(--ff-muted); font-size: .8rem; }}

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
