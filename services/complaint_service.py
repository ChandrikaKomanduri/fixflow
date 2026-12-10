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
