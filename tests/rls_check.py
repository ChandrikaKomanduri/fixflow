"""Access-control verification against the live Supabase project (US-14).

Run:  python -m tests.rls_check

Signs in as: nobody (anonymous), the three demo students and the admin, using
the publishable key and credentials from .env, exactly as the app does. It
checks what each role can READ, then attempts FORBIDDEN actions that must be
refused by the database. It is non-destructive: every write it attempts must
fail, and it compares a snapshot of all complaints before and after.

Expects the demo data from database/reset_demo_data.sql.
"""

import os
import sys

from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
URL, KEY = os.environ["SUPABASE_URL"], os.environ["SUPABASE_PUBLISHABLE_KEY"]

results: list[tuple[str, str, bool, str]] = []   # (group, check, passed, detail)


def record(group: str, name: str, ok: bool, detail: str = "") -> None:
    results.append((group, name, ok, detail))


def client(email_var: str | None = None, password_var: str | None = None):
    c = create_client(URL, KEY)
    if email_var:
        c.auth.sign_in_with_password({"email": os.environ[email_var], "password": os.environ[password_var]})
    return c


def refused(fn) -> tuple[bool, str]:
    """True if the call raised (database refused it)."""
    try:
        data = fn()
    except Exception as exc:  # noqa: BLE001
        return True, (getattr(exc, "message", None) or str(exc))[:90]
    return False, f"ALLOWED, returned {str(data)[:60]}"


def expect_refused(group: str, name: str, fn) -> None:
    ok, detail = refused(fn)
    record(group, name, ok, detail)


def main() -> int:
    anon = client()
    admin = client("ADMIN_EMAIL", "ADMIN_PASSWORD")
    students = {i: client(f"DEMO_STUDENT_{i}_EMAIL", f"DEMO_STUDENT_{i}_PASSWORD") for i in (1, 2, 3)}
    uid = {i: s.auth.get_user().user.id for i, s in students.items()}

    snapshot = lambda: admin.table("complaints").select("id,status,updated_at,admin_approved_priority,ai_status") \
        .order("complaint_number").execute().data  # noqa: E731
    before = snapshot()
    all_rows = admin.table("complaints").select("id,complaint_number,student_id,status").execute().data
    num = {r["complaint_number"]: r for r in all_rows}
    owner_of = {r["id"]: r["student_id"] for r in all_rows}
    needed = {5, 6, 8, 9}
    if not needed <= set(num):
        print("Demo data not found. Run database/reset_demo_data.sql first.")
        return 2
    ff = lambda n: num[n]["id"]  # noqa: E731

    # ---------------- 1. Anonymous visitors -------------------------------------------------
    g = "Anonymous"
    expect_refused(g, "cannot read complaints", lambda: anon.table("complaints").select("id").execute().data)
    expect_refused(g, "cannot read profiles", lambda: anon.table("profiles").select("id").execute().data)
    expect_refused(g, "cannot read status history",
                   lambda: anon.table("complaint_status_history").select("id").execute().data)
    expect_refused(g, "cannot call submit_complaint", lambda: anon.rpc(
        "submit_complaint", {"p_room_number": "A-101", "p_description": "anonymous attempt"}).execute().data)

    # ---------------- 2. Student read isolation --------------------------------------------
    g = "Student reads"
    for i, s in students.items():
        mine = s.table("complaints").select("id,student_id").execute().data
        expected = sum(1 for r in all_rows if r["student_id"] == uid[i])
        record(g, f"student {i} sees exactly own complaints ({expected})",
               len(mine) == expected and all(r["student_id"] == uid[i] for r in mine), f"saw {len(mine)}")
        hist = s.table("complaint_status_history").select("complaint_id").execute().data
        record(g, f"student {i} sees only own status history",
               bool(hist) and all(owner_of[h["complaint_id"]] == uid[i] for h in hist), f"{len(hist)} rows")
        profs = s.table("profiles").select("id").execute().data
        record(g, f"student {i} sees only own profile", [p["id"] for p in profs] == [uid[i]], f"{len(profs)} rows")
    other = ff(5)  # belongs to student 3
    got = students[1].table("complaints").select("id").eq("id", other).execute().data
    record(g, "student 1 asking for student 3's complaint by id gets nothing", got == [], f"{len(got)} rows")

    # ---------------- 3. Admin reads ---------------------------------------------------------
    g = "Admin reads"
    record(g, f"admin sees all complaints ({len(all_rows)})", len(before) == len(all_rows))
    record(g, "admin sees all profiles (incl. 3 demo students)",
           len(admin.table("profiles").select("id").execute().data) >= 4)

    # ---------------- 4. Direct table writes (no write grants at all) ------------------------
    g = "Direct writes"
    s1 = students[1]
    expect_refused(g, "student cannot INSERT a complaint directly", lambda: s1.table("complaints").insert(
        {"student_id": uid[1], "room_number": "A-101", "description": "direct insert attempt"}).execute().data)
    expect_refused(g, "student cannot UPDATE own complaint to Resolved directly", lambda: s1.table("complaints")
                   .update({"status": "Resolved"}).eq("id", ff(8)).execute().data)
    expect_refused(g, "student cannot DELETE own complaint", lambda: s1.table("complaints")
                   .delete().eq("id", ff(8)).execute().data)
    expect_refused(g, "student cannot INSERT status history", lambda: s1.table("complaint_status_history").insert(
        {"complaint_id": ff(8), "new_status": "Resolved", "changed_by": uid[1]}).execute().data)
    expect_refused(g, "admin cannot UPDATE a complaint directly", lambda: admin.table("complaints")
                   .update({"status": "Resolved"}).eq("id", ff(5)).execute().data)
    expect_refused(g, "admin cannot DELETE a complaint", lambda: admin.table("complaints")
                   .delete().eq("id", ff(9)).execute().data)
    expect_refused(g, "student cannot change own role to admin", lambda: s1.table("profiles")
                   .update({"role": "admin"}).eq("id", uid[1]).execute().data)
    name_before = admin.table("profiles").select("name").eq("id", uid[2]).single().execute().data["name"]
    try:
        changed = s1.table("profiles").update({"name": "Hacked"}).eq("id", uid[2]).execute().data
    except Exception:  # noqa: BLE001
        changed = []
    name_after = admin.table("profiles").select("name").eq("id", uid[2]).single().execute().data["name"]
    record(g, "student cannot rename another student", changed == [] and name_before == name_after,
           f"{name_before!r} -> {name_after!r}")

    # ---------------- 5. Workflow functions: wrong person or wrong step -----------------------
    g = "Workflow rules"
    rpc = lambda c, fn, **kw: c.rpc(fn, kw).execute().data  # noqa: E731
    s2, s3 = students[2], students[3]
    expect_refused(g, "student 2 cannot confirm student 3's repair (FF-0005)",
                   lambda: rpc(s2, "student_confirm_resolution", p_complaint_id=ff(5)))
    expect_refused(g, "student 2 cannot reopen student 3's complaint",
                   lambda: rpc(s2, "student_reopen", p_complaint_id=ff(5), p_reason="x"))
    expect_refused(g, "admin cannot confirm resolution for a student",
                   lambda: rpc(admin, "student_confirm_resolution", p_complaint_id=ff(5)))
    expect_refused(g, "admin cannot set Resolved",
                   lambda: rpc(admin, "admin_advance_status", p_complaint_id=ff(5), p_new_status="Resolved"))
    expect_refused(g, "admin cannot set Reopened",
                   lambda: rpc(admin, "admin_advance_status", p_complaint_id=ff(5), p_new_status="Reopened"))
    expect_refused(g, "admin cannot skip Submitted -> In Progress",
                   lambda: rpc(admin, "admin_advance_status", p_complaint_id=ff(9), p_new_status="In Progress"))
    expect_refused(g, "admin cannot assign before classification (FF-0009)",
                   lambda: rpc(admin, "admin_assign_technician", p_complaint_id=ff(9),
                               p_technician_name="Test Person", p_technician_type="Electrician"))
    expect_refused(g, "admin cannot submit a complaint",
                   lambda: rpc(admin, "submit_complaint", p_room_number="A-101", p_description="admin attempt here"))
    expect_refused(g, "student cannot classify (admin function)",
                   lambda: rpc(s1, "admin_set_classification", p_complaint_id=ff(9), p_category="Other",
                               p_priority="Low", p_technician_type="Electrician"))
    expect_refused(g, "student cannot assign a technician (admin function)",
                   lambda: rpc(s1, "admin_assign_technician", p_complaint_id=ff(9),
                               p_technician_name="Test Person", p_technician_type="Electrician"))
    expect_refused(g, "student cannot advance status (admin function)",
                   lambda: rpc(s3, "admin_advance_status", p_complaint_id=ff(6), p_new_status="In Progress"))
    expect_refused(g, "student cannot confirm a complaint that isn't awaiting confirmation (FF-0006)",
                   lambda: rpc(s3, "student_confirm_resolution", p_complaint_id=ff(6)))
    expect_refused(g, "student cannot overwrite a recorded AI result (FF-0008)",
                   lambda: rpc(s1, "record_ai_classification", p_complaint_id=ff(8), p_category="Other",
                               p_priority="Low", p_technician="Manual Review Required", p_ai_status="Completed"))
    expect_refused(g, "student cannot write AI result on another's complaint (FF-0009)",
                   lambda: rpc(s2, "record_ai_classification", p_complaint_id=ff(9), p_category="Other",
                               p_priority="Low", p_technician="Manual Review Required", p_ai_status="Completed"))

    # ---------------- 6. Server-side input validation -----------------------------------------
    g = "Input validation"
    for label, room, desc in [("room '101'", "101", "valid length description"),
                              ("room 'AA-101'", "AA-101", "valid length description"),
                              ("empty description", "A-101", ""),
                              ("9-character description", "A-101", "too short"),
                              ("1001-character description", "A-101", "x" * 1001)]:
        expect_refused(g, f"submit with {label} rejected",
                       lambda room=room, desc=desc: rpc(s1, "submit_complaint", p_room_number=room, p_description=desc))
    expect_refused(g, "reopen reason over 500 characters rejected (FF-0005)",
                   lambda: rpc(s3, "student_reopen", p_complaint_id=ff(5), p_reason="x" * 501))

    # ---------------- 7. Nothing changed --------------------------------------------------------
    after = snapshot()
    record("Integrity", "no complaint was changed by any of the attempts above", before == after,
           "" if before == after else "DATA CHANGED")

    for c in (admin, *students.values()):
        c.auth.sign_out()

    current = None
    for group, name, ok, detail in results:
        if group != current:
            print(f"\n{group}")
            current = group
        print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"   [{detail}]" if detail else ""))
    failed = sum(not ok for *_, ok, _ in results)
    print(f"\n{len(results) - failed}/{len(results)} access-control checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
