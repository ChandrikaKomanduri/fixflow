"""Complaint operations. Every write calls a database function that re-checks
role, ownership, input and status rules; reads are limited by RLS."""

import logging
from dataclasses import dataclass

from services.errors import to_friendly
from services.supabase_client import get_client


@dataclass(frozen=True)
class SubmissionResult:
    id: str
    complaint_number: int
    safety_flag: bool


def _rpc(name: str, params: dict):
    try:
        return get_client().rpc(name, params).execute().data
    except Exception as exc:  # noqa: BLE001 - translated for the user
        raise to_friendly(exc) from exc


def submit_complaint(room_number: str, description: str) -> SubmissionResult:
    data = _rpc("submit_complaint", {"p_room_number": room_number, "p_description": description})
    return SubmissionResult(
        id=data["id"], complaint_number=int(data["complaint_number"]), safety_flag=bool(data["safety_flag"])
    )


def record_ai_classification(complaint_id: str, result) -> None:
    """Store the AI outcome once (owner only, while ai_status is Pending)."""
    _rpc(
        "record_ai_classification",
        {
            "p_complaint_id": complaint_id,
            "p_category": result.category,
            "p_priority": result.priority,
            "p_technician": result.technician_type,
            "p_ai_status": result.ai_status,
        },
    )


def classify_and_record(complaint_id: str, description: str) -> str:
    """Run AI classification and store it. Never raises: the complaint is
    already saved, and an admin can always classify manually.
    Returns the ai_status that was stored (or 'Pending' if storing failed)."""
    from services import ai_service

    result = ai_service.classify(description)
    try:
        record_ai_classification(complaint_id, result)
    except Exception:  # noqa: BLE001
        logging.getLogger("fixflow").warning("Could not store AI result for %s", complaint_id)
        return "Pending"
    return result.ai_status


# --- Student reads (RLS returns only the signed-in student's rows) ------------------------
# AI suggestion columns are deliberately not selected for students.
STUDENT_COLUMNS = (
    "id, complaint_number, room_number, description, status, admin_approved_category, "
    "admin_approved_priority, assigned_technician_name, assigned_technician_type, "
    "created_at, updated_at, resolved_at, reopen_count"
)


def _select(builder):
    try:
        return builder.execute().data
    except Exception as exc:  # noqa: BLE001
        raise to_friendly(exc) from exc


def list_my_complaints() -> list[dict]:
    return _select(
        get_client().table("complaints").select(STUDENT_COLUMNS).order("created_at", desc=True)
    )


def get_my_complaint(complaint_number: int) -> dict | None:
    rows = _select(
        get_client().table("complaints").select(STUDENT_COLUMNS)
        .eq("complaint_number", complaint_number).limit(1)
    )
    return rows[0] if rows else None


def get_history(complaint_id: str) -> list[dict]:
    return _select(
        get_client().table("complaint_status_history")
        .select("old_status, new_status, changed_by, remarks, created_at")
        .eq("complaint_id", complaint_id).order("created_at")
    )


# --- Student actions (database checks ownership and status) -------------------------------
def confirm_resolution(complaint_id: str) -> None:
    _rpc("student_confirm_resolution", {"p_complaint_id": complaint_id})


def reopen(complaint_id: str, reason: str | None) -> None:
    _rpc("student_reopen", {"p_complaint_id": complaint_id, "p_reason": reason or None})


# --- Admin reads (RLS: admins see every complaint) -----------------------------------------
ADMIN_LIST_COLUMNS = (
    "id, complaint_number, room_number, description, status, admin_approved_category, "
    "admin_approved_priority, ai_suggested_category, ai_suggested_priority, ai_status, "
    "safety_flag, assigned_technician_name, created_at, updated_at"
)


def list_all_complaints() -> list[dict]:
    # Single-hostel MVP volumes are small; the API's default page size (1000 rows) is ample.
    return _select(
        get_client().table("complaints").select(ADMIN_LIST_COLUMNS).order("created_at", desc=True)
    )


def get_complaint_admin(complaint_number: int) -> dict | None:
    rows = _select(
        get_client().table("complaints").select("*").eq("complaint_number", complaint_number).limit(1)
    )
    return rows[0] if rows else None


def get_profiles(ids: list[str]) -> dict[str, dict]:
    """Admin only (RLS): names for the people in a complaint's history."""
    if not ids:
        return {}
    rows = _select(get_client().table("profiles").select("id, name, email, role, room_number").in_("id", ids))
    return {r["id"]: r for r in rows}


# --- Admin actions (database checks admin role and valid transitions) ---------------------
def admin_set_classification(complaint_id: str, category: str, priority: str, technician_type: str) -> None:
    _rpc("admin_set_classification", {
        "p_complaint_id": complaint_id, "p_category": category,
        "p_priority": priority, "p_technician_type": technician_type,
    })


def admin_assign_technician(complaint_id: str, name: str, technician_type: str, remarks: str | None) -> None:
    _rpc("admin_assign_technician", {
        "p_complaint_id": complaint_id, "p_technician_name": name,
        "p_technician_type": technician_type, "p_remarks": remarks or None,
    })


def admin_advance_status(complaint_id: str, new_status: str, remarks: str | None) -> None:
    _rpc("admin_advance_status", {
        "p_complaint_id": complaint_id, "p_new_status": new_status, "p_remarks": remarks or None,
    })
