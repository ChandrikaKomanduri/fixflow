"""Turn Supabase/network exceptions into plain-language messages.

Full details are logged on the server only; users never see stack traces,
SQL, or anything that could reveal configuration.
"""

import logging

import httpx
from postgrest.exceptions import APIError
from supabase_auth.errors import AuthApiError, AuthError, AuthRetryableError

log = logging.getLogger("fixflow")

GENERIC = "Something went wrong. Please try again."
NETWORK = "Can't reach the FixFlow server right now. Check your internet connection and try again."
SESSION_EXPIRED = "Your session has expired. Please log in again."


class FixFlowError(Exception):
    """An error whose message is safe to show to the user."""


class SessionExpiredError(FixFlowError):
    pass


_AUTH_MESSAGES = [
    # (substring or error code, friendly message)
    ("invalid_credentials", "Incorrect email or password."),
    ("invalid login credentials", "Incorrect email or password."),
    ("user_already_exists", "An account with this email already exists. Try logging in instead."),
    ("already registered", "An account with this email already exists. Try logging in instead."),
    ("email_exists", "An account with this email already exists. Try logging in instead."),
    ("email_not_confirmed", "Please confirm your email address before logging in."),
    ("weak_password", "That password is too weak. Use at least 8 characters, mixing letters and numbers."),
    ("password should", "That password is too weak. Use at least 8 characters, mixing letters and numbers."),
    ("email_address_invalid", "This email address isn't accepted. Please use a different one."),
    ("rate limit", "Too many attempts. Please wait a minute and try again."),
    ("over_request_rate_limit", "Too many attempts. Please wait a minute and try again."),
    ("over_email_send_rate_limit", "Too many attempts. Please wait a minute and try again."),
    ("signup_disabled", "New registrations are currently closed. Please contact the hostel office."),
    ("database error saving new user", "We couldn't create your account. Please check your details and try again."),
]

# Messages raised deliberately by our database functions are already user-friendly.
_SAFE_DB_CODES = {"22023", "42501", "P0002"}


def to_friendly(exc: Exception) -> FixFlowError:
    if isinstance(exc, FixFlowError):
        return exc

    log.warning("Backend error: %s: %s", type(exc).__name__, exc)

    if isinstance(exc, (AuthRetryableError, httpx.TransportError)):
        return FixFlowError(NETWORK)

    if isinstance(exc, AuthError):
        haystack = f"{getattr(exc, 'code', '') or ''} {exc}".lower()
        if isinstance(exc, AuthApiError) and getattr(exc, "status", None) == 429:
            return FixFlowError("Too many attempts. Please wait a minute and try again.")
        for needle, message in _AUTH_MESSAGES:
            if needle in haystack:
                return FixFlowError(message)
        if "jwt" in haystack or "refresh token" in haystack or "session" in haystack:
            return SessionExpiredError(SESSION_EXPIRED)
        return FixFlowError(GENERIC)

    if isinstance(exc, APIError):
        code = str(exc.code or "")
        message = exc.message or ""
        if code in {"PGRST301", "PGRST303"} or "jwt" in message.lower():
            return SessionExpiredError(SESSION_EXPIRED)
        if code in _SAFE_DB_CODES and message:
            return FixFlowError(message)
        if code == "42501":
            return FixFlowError("You don't have permission to do that.")
        return FixFlowError(GENERIC)

    return FixFlowError(GENERIC)
