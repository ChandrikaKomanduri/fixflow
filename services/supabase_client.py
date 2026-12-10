"""One Supabase client per browser session.

The client holds the signed-in user's tokens, so it lives in st.session_state
(private to one browser session). It must NEVER be put in st.cache_resource,
which is shared by every visitor and would leak one user's login to another.
"""

import streamlit as st
from supabase import Client, ClientOptions, create_client

from config.settings import supabase_publishable_key, supabase_url

_STATE_KEY = "_ff_supabase_client"


def get_client() -> Client:
    client = st.session_state.get(_STATE_KEY)
    if client is None:
        client = create_client(
            supabase_url(),
            supabase_publishable_key(),
            options=ClientOptions(auto_refresh_token=True, persist_session=False),
        )
        st.session_state[_STATE_KEY] = client
    return client


def reset_client() -> None:
    st.session_state.pop(_STATE_KEY, None)
