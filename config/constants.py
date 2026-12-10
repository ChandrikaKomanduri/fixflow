"""FixFlow business constants.

Single source of truth for Python. Mirrored in database/setup.sql
(ff_* functions and CHECK constraints) - change both together.
"""

import re

APP_NAME = "FixFlow"
INSTITUTION = "XIME Chennai"
TAGLINE = "Hostel maintenance, tracked to the fix"

# --- Allowed values -----------------------------------------------------------
CATEGORIES = ["Electrical", "Plumbing", "Furniture", "Network/Wi-Fi", "General Maintenance", "Other"]
PRIORITIES = ["Low", "Medium", "High", "Urgent"]
TECHNICIAN_TYPES = [
    "Electrician", "Plumber", "Carpenter", "IT Support", "General Maintenance", "Manual Review Required",
]
# "Manual Review Required" is a classification outcome, not someone you can send.
ASSIGNABLE_TECHNICIAN_TYPES = [t for t in TECHNICIAN_TYPES if t != "Manual Review Required"]

FALLBACK_CATEGORY = "Other"
FALLBACK_PRIORITY = "Medium"
FALLBACK_TECHNICIAN = "Manual Review Required"

# --- Status lifecycle ------------------------------------------------------------
STATUS_SUBMITTED = "Submitted"
STATUS_ASSIGNED = "Assigned"
STATUS_IN_PROGRESS = "In Progress"
STATUS_AWAITING = "Awaiting Confirmation"
STATUS_RESOLVED = "Resolved"
STATUS_REOPENED = "Reopened"

STATUSES = [
    STATUS_SUBMITTED, STATUS_ASSIGNED, STATUS_IN_PROGRESS,
    STATUS_AWAITING, STATUS_RESOLVED, STATUS_REOPENED,
]

# Status steps the admin may trigger with admin_advance_status().
# (Submitted/Reopened -> Assigned happens via admin_assign_technician().)
ADMIN_NEXT_STATUS = {
    STATUS_ASSIGNED: STATUS_IN_PROGRESS,
    STATUS_IN_PROGRESS: STATUS_AWAITING,
}
STUDENT_REOPENABLE_STATUSES = [STATUS_AWAITING, STATUS_RESOLVED]

AI_STATUSES = ["Pending", "Completed", "Unavailable", "Error"]

# --- Validation limits ---------------------------------------------------------------
ROOM_NUMBER_PATTERN = re.compile(r"^[A-Z]-[0-9]{3}$")
ROOM_NUMBER_EXAMPLE = "A-101"
NAME_MIN, NAME_MAX = 2, 100
PASSWORD_MIN = 8
DESCRIPTION_MIN, DESCRIPTION_MAX = 10, 1000
REMARKS_MAX = 500

# --- Safety keywords (mirrors ff_has_safety_keywords in setup.sql) ---------------------
SAFETY_KEYWORDS = [
    "fire", "spark", "electrocution", "flooding", "gas leak", "smoke", "burning",
    "short circuit", "electric shock", "collapsed", "emergency", "power failure", "no power",
]
# Word forms matched. MUST equal the alternation inside ff_has_safety_keywords()
# in database/setup.sql (tests/test_safety_sync.py checks this).
SAFETY_TERMS_REGEX = (
    r"fires?|sparks?|sparking|electrocution|electrocuted|flood|floods|flooding|flooded"
    r"|gas\s+leak(s|ing)?|smoke|smoking|burning|burnt|short\s+circuit(s|ed)?"
    r"|electric\s+shock(s)?|collapsed?|collapsing|emergency"
    r"|power\s+failures?|no\s+power"
)
SAFETY_PATTERN = re.compile(rf"\b({SAFETY_TERMS_REGEX})\b", re.IGNORECASE)

SAFETY_NOTICE = (
    "If you are experiencing a potential fire, electrical hazard, flooding, or any safety "
    "emergency, please contact hostel staff immediately. FixFlow is not an emergency response service."
)

# --- Display ------------------------------------------------------------------------------
PRIMARY_COLOUR = "#1E3A5F"
TIMEZONE = "Asia/Kolkata"

# (text colour, background colour) - always rendered together with the text label.
STATUS_COLOURS = {
    STATUS_SUBMITTED: ("#1E3A5F", "#E3EAF3"),
    STATUS_ASSIGNED: ("#5B3A8C", "#EEE7F7"),
    STATUS_IN_PROGRESS: ("#8A5300", "#FDF0D9"),
    STATUS_AWAITING: ("#0E6371", "#DDF2F4"),
    STATUS_RESOLVED: ("#1D6B37", "#E0F2E6"),
    STATUS_REOPENED: ("#A1262B", "#FBE4E4"),
}
PRIORITY_COLOURS = {
    "Low": ("#3D4B5C", "#ECEFF3"),
    "Medium": ("#1E3A5F", "#E3EAF3"),
    "High": ("#8A5300", "#FDF0D9"),
    "Urgent": ("#A1262B", "#FBE4E4"),
}
