"""Complaint operations. Every write calls a database function that re-checks
role, ownership, input and status rules; reads are limited by RLS."""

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
