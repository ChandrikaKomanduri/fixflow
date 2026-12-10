"""Verify the demo data after running database/reset_demo_data.sql.

Run:  python -m tests.check_demo_data
Uses the admin and demo-student credentials in .env (publishable key only;
reads through the same RLS rules as the app). Makes no changes.
"""

import os
import sys
from collections import Counter

from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

EXPECTED = {  # complaint number -> (final status, student no., safety flag)
    1: ("Resolved", 1, False), 2: ("Reopened", 1, False), 3: ("Resolved", 2, False),
    4: ("In Progress", 2, False), 5: ("Awaiting Confirmation", 3, False), 6: ("Assigned", 3, False),
    7: ("In Progress", 2, False), 8: ("Assigned", 1, True), 9: ("Submitted", 1, False),
    10: ("Submitted", 2, False), 11: ("Submitted", 3, True),
}
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))


def session(email_var: str, password_var: str):
    client = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_PUBLISHABLE_KEY"])
    client.auth.sign_in_with_password({"email": os.environ[email_var], "password": os.environ[password_var]})
    return client


def main() -> int:
    admin = session("ADMIN_EMAIL", "ADMIN_PASSWORD")
    rows = admin.table("complaints").select("*").order("complaint_number").execute().data
    history = admin.table("complaint_status_history").select("*").order("created_at").execute().data
    profiles = {p["id"]: p for p in admin.table("profiles").select("id,email,is_demo,name,room_number").execute().data}
    by_number = {r["complaint_number"]: r for r in rows}

    check("Exactly 11 complaints, numbered FF-0001..FF-0011",
          sorted(by_number) == list(range(1, 12)), f"found {sorted(by_number)}")
    check("All complaints are labelled [DEMO] and is_demo",
          all(r["description"].startswith("[DEMO] ") and r["is_demo"] for r in rows))
    check("Every status is represented", set(r["status"] for r in rows) == {
        "Submitted", "Assigned", "In Progress", "Awaiting Confirmation", "Resolved", "Reopened"})

    for n, (status, student_no, safety) in EXPECTED.items():
        r = by_number.get(n)
        if not r:
            check(f"FF-{n:04d} present", False)
            continue
        owner = profiles.get(r["student_id"], {})
        steps = [h for h in history if h["complaint_id"] == r["id"]]
        problems = []
        if r["status"] != status:
            problems.append(f"status {r['status']} != {status}")
        if owner.get("email") != f"demo.student{student_no}@example.com":
            problems.append(f"owner {owner.get('email')}")
        if r["safety_flag"] != safety:
            problems.append(f"safety_flag {r['safety_flag']}")
        if not steps or steps[-1]["new_status"] != r["status"]:
            problems.append("history does not end at current status")
        if any(a["new_status"] != b["old_status"] for a, b in zip(steps, steps[1:])):
            problems.append("history steps not chained")
        if (r["status"] == "Resolved") != bool(r["resolved_at"]):
            problems.append("resolved_at inconsistent")
        check(f"FF-{n:04d} {status}", not problems, "; ".join(problems))

    demo_profiles = [p for p in profiles.values() if p["email"].startswith("demo.student")]
    check("Demo accounts labelled is_demo", len(demo_profiles) == 3 and all(p["is_demo"] for p in demo_profiles))

    expected_per_student = Counter(v[1] for v in EXPECTED.values())
    for i in (1, 2, 3):
        s = session(f"DEMO_STUDENT_{i}_EMAIL", f"DEMO_STUDENT_{i}_PASSWORD")
        mine = s.table("complaints").select("complaint_number").execute().data
        check(f"Demo student {i} sees only own complaints ({expected_per_student[i]})",
              len(mine) == expected_per_student[i]
              and all(EXPECTED[m["complaint_number"]][1] == i for m in mine),
              f"saw {[m['complaint_number'] for m in mine]}")
        s.auth.sign_out()
    admin.auth.sign_out()

    width = max(len(n) for n, _, _ in results)
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name.ljust(width)}  {detail if not ok else ''}")
    failed = sum(not ok for _, ok, _ in results)
    print(f"\n{len(results) - failed}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
