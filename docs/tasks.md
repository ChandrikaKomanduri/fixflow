# FixFlow Tasks

Status: ⬜ Not started · 🟨 In progress · ✅ Done (verified and approved)

Rule: one task at a time. Each task ends with tests, results, a suggested commit message, and a stop for approval.

| # | Task | User stories | Status |
|---|---|---|---|
| T0 | Spec documents, repo hygiene, config skeleton | none | ✅ |
| T1 | Database schema, RLS, functions, admin provisioning | US-03, US-14 | ✅ |
| T2 | Supabase connection, registration, login, logout, role routing, header and sidebar | US-01, US-02 | 🟨 |
| T3 | Complaint submission form, validation, safety warnings, confirmation | US-04 | ⬜ |
| T4 | Gemini AI classification service and guardrails | US-04, US-10 | ⬜ |
| T5 | Student dashboard, detail view, confirm and reopen | US-05–US-08 | ⬜ |
| T6 | Admin dashboard with counts, search and filters | US-09 | ⬜ |
| T7 | Admin complaint detail: AI panel, classification, technician, status | US-10–US-13 | ⬜ |
| T8 | Demo seed data and reset script | US-16 | ⬜ |
| T9 | Testing, access-control verification, AI bug report | US-14, all | ⬜ |
| T10 | Deploy to Streamlit Community Cloud, smoke test, final README | US-15 | ⬜ |

---

## T0: Spec documents and skeleton
**Deliver:** `docs/constitution.md`, `docs/spec.md`, `docs/plan.md`, `docs/tasks.md`, `AGENTS.md`, `CLAUDE.md`, `.env.example`, `.gitignore` update, `requirements.txt`, `requirements-dev.txt`, `.streamlit/config.toml`, package folders, README overview.
**Done when:** the owner has reviewed the docs; `.env` and `.streamlit/secrets.toml` are ignored by git; no secrets are in tracked files.
**Commit:** `docs: add FixFlow product specification`

## T1: Database
**Deliver:** `database/setup.sql`, `database/promote_admin.sql`, `database/verify_setup.sql`, plus a step-by-step guide.
**Done when:** the owner has run the scripts; the verify queries show RLS enabled, functions present and the admin promoted; a student session can't write tables directly.
**Commit:** `feat: add database schema and RLS policies`

## T2: Auth and shell
**Deliver:** `config/constants.py`, `config/settings.py`, `services/supabase_client.py`, `services/auth_service.py`, `utils/validators.py`, `utils/formatters.py`, `components/header.py`, `components/sidebar.py`, `pages/login.py`, `pages/register.py`, `app.py`, placeholder dashboards.
**Done when:** valid and invalid registration behave as specified; student and admin log in to the right dashboard; logout works; the publishable key works with supabase-py.
**Commit:** `feat: implement student registration and login`

## T3: Complaint submission
**Deliver:** `pages/submit_complaint.py`, `services/complaint_service.py` (submit), safety warnings, confirmation screen.
**Done when:** valid submissions return an `FF-` ID; empty, short, long and bad-room input is rejected on both client and server; both safety warnings show; the strong warning appears when keywords are present.
**Commit:** `feat: add complaint submission with input validation`

## T4: AI classification
**Deliver:** `services/ai_service.py`, wiring into submission, `tests/test_ai_service.py`, `tests/ai_eval.py`.
**Done when:** valid output is stored; invalid values fall back; the injection attempt doesn't change behaviour; an invalid key gives `Unavailable` and the complaint is still saved; unit tests pass.
**Commits:** `feat: integrate Gemini AI classification`, `fix: handle AI API failure gracefully`

## T5: Student views
**Deliver:** `pages/student_dashboard.py`, `pages/student_complaint_detail.py`, `components/status_badge.py`, `components/complaint_card.py`.
**Done when:** counts, list, search and filter work; empty state shows; detail shows history; confirm sets Resolved; reopen works from Awaiting Confirmation and Resolved.
**Commit:** `feat: add student resolution confirmation`

## T6: Admin dashboard
**Deliver:** `pages/admin_dashboard.py`.
**Done when:** counts by status and priority are correct; filters (status, category, priority, date range) and search work together; empty and no-results states show.
**Commit:** `feat: implement admin dashboard and complaint management`

## T7: Admin complaint detail
**Deliver:** `pages/admin_complaint_detail.py`, complaint service admin functions.
**Done when:** accept-AI works; manual override works; the AI-unavailable message shows; the safety warning shows; technician allocation moves the complaint to Assigned; only valid transitions are offered and the database rejects the rest; there is no way to set Resolved.
**Commit:** `feat: implement admin dashboard and complaint management`

## T8: Demo data
**Deliver:** `database/seed_data.sql`, `database/reset_demo_data.sql`, a demo-account setup guide.
**Done when:** about 10 `[DEMO]` complaints cover all categories and statuses; the reset script restores a clean state; running it twice is safe.
**Commit:** `chore: add labelled demo seed data`

## T9: Testing
**Deliver:** `tests/` unit tests, `tests/rls_check.py`, `docs/test_results.md`, `docs/ai_bug_report.md` (from a real run).
**Done when:** all tests are run and their real results recorded; the access-control script passes.
**Commit:** `test: verify role-based access control`

## T10: Deployment
**Deliver:** Streamlit Cloud app, secrets configured, final `README.md`, known limitations.
**Done when:** the public URL works on a phone and the smoke-test checklist passes.
**Commit:** `deploy: configure Streamlit Community Cloud`
