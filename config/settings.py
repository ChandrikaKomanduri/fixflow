"""Load configuration from Streamlit Secrets (production) or .env (local).

Secrets are read on the server only; nothing here is ever sent to the browser.
"""

import os

from dotenv import load_dotenv

load_dotenv()  # no-op when .env is absent (e.g. on Streamlit Cloud)


class ConfigError(RuntimeError):
    """A required setting is missing."""


def _from_streamlit_secrets(name: str) -> str | None:
    try:
        import streamlit as st

        value = st.secrets.get(name)
    except Exception:  # no secrets.toml locally, or not running under Streamlit
        return None
    return str(value) if value else None


def get_setting(name: str, default: str | None = None, required: bool = True) -> str | None:
    value = _from_streamlit_secrets(name) or os.environ.get(name) or default
    if required and not value:
        raise ConfigError(
            f"Missing configuration value {name}. Add it to .env (local) "
            "or to the app's Secrets (Streamlit Cloud). See .env.example."
        )
    return value


def supabase_url() -> str:
    return get_setting("SUPABASE_URL")


def supabase_publishable_key() -> str:
    key = get_setting("SUPABASE_PUBLISHABLE_KEY")
    if key.startswith("sb_secret_"):
        # Guard rail: the secret key bypasses RLS and must never be used by the app.
        raise ConfigError("SUPABASE_PUBLISHABLE_KEY contains a secret key. Use the sb_publishable_ key.")
    return key


def gemini_api_key() -> str | None:
    return get_setting("GEMINI_API_KEY", required=False)


def gemini_model() -> str:
    return get_setting("GEMINI_MODEL", default="gemini-3.5-flash")


def gemini_fallback_model() -> str | None:
    """Backup model used when the main one is rate-limited or over its daily quota.
    Set GEMINI_FALLBACK_MODEL to an empty value to disable."""
    value = os.environ.get("GEMINI_FALLBACK_MODEL")
    secret = _from_streamlit_secrets("GEMINI_FALLBACK_MODEL")
    if secret is not None:
        return secret or None
    if value is not None:
        return value.strip() or None
    return "gemini-3.5-flash-lite"
