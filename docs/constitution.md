# FixFlow Constitution

These are the permanent rules for building FixFlow. They apply to every task, and they win over convenience. A change to this file needs the project owner's explicit approval.

## 1. Scope discipline

1. FixFlow serves **one hostel** (XIME Chennai). Do not build multi-hostel support.
2. Build only the task that has been approved in `tasks.md`. No extra features, no speculative abstractions.
3. Inspect existing files before changing them. Never overwrite working code without reason.
4. Work one task at a time. Each task ends with: what changed, how it was tested, actual results, a suggested commit message, and a stop for approval.
5. Never fabricate test results, bug reports, commits or commit dates.

## 2. Roles

1. There are exactly two authenticated roles: `student` and `admin`.
2. Technicians are external. They have **no** login, dashboard or interface. The admin phones them outside FixFlow.
3. Nobody can self-register as an admin. Every sign-up becomes a `student`, whatever the request contains.
4. An admin can never confirm resolution, reopen a complaint, or act on a student's behalf.
5. A student can never see another student's complaints, change classification, allocate technicians, or move a complaint through admin stages.

## 3. Security

1. Permissions are enforced **in the database** (Row Level Security plus guarded database functions). Hiding UI is a convenience, never the control.
2. Logged-in users get read-only table access. Every write goes through a `SECURITY DEFINER` database function that checks role, ownership and the status transition.
3. No user can delete complaints or status history.
4. The application uses only the Supabase **publishable key** and the signed-in user's session. The Supabase secret / service-role key is never used by the application, stored in the repo, or placed in Streamlit Secrets.
5. Never hardcode or commit secrets: API keys, database URLs, passwords, admin credentials. Secrets live in `.env` (local, git-ignored) or Streamlit Secrets (production). `.env.example` holds placeholders only.
6. Passwords are handled only by Supabase Auth. Never store or log them.
7. Each browser session gets its own Supabase client. Never cache an authenticated client across users.
8. Validate every input on both the client (Streamlit) and the server (database constraints and functions).

## 4. AI

1. Only the complaint **description** is sent to Gemini, after best-effort redaction of emails, phone numbers and self-identifying names. Never send a student's name, email, room number or password.
2. The complaint text is wrapped in delimiters and treated as data. Instructions inside it must not change the classification task.
3. Every AI response is validated in code. Values outside the allowed lists are replaced with `Other` / `Medium` / `Manual Review Required`.
4. AI output is a **recommendation**. It is stored separately from admin-approved values and never acts on its own.
5. An independent safety-keyword check runs regardless of AI output.
6. An AI failure must never stop a complaint being saved. The complaint falls back to manual classification.

## 5. Data and privacy

1. Use only synthetic data for demos, tests and screenshots. Demo records are labelled `[DEMO]` and flagged `is_demo = true`.
2. Do not invent real student data, real complaint records or provider pricing.
3. Use reserved domains (`example.com`) for demo accounts.

## 6. User experience

1. Mobile-first and responsive. Every flow must work at phone width.
2. Status and priority are always shown with **text plus colour**, never colour alone.
3. Dates are in Indian format: `DD/MM/YYYY`, 12-hour clock, IST.
4. Every list has a helpful empty state, every slow action has a loading state, and every error has a plain-language message.
5. Sensitive actions (confirming resolution, reopening, status changes) need explicit confirmation.
6. Emergencies: FixFlow is not an emergency service, and the UI must say so clearly.
7. Clean institutional look: FixFlow blue `#1E3A5F`, white backgrounds, neutral greys, system font, no decorative clutter.

## 7. Engineering

1. Python with Streamlit for the app, Supabase (Postgres plus Auth) for data, `google-genai` with `gemini-3.5-flash` for AI (changed from `gemini-2.5-flash`, which Google retired for new API users, with the owner's approval).
2. Pin dependency versions in `requirements.txt`.
3. Keep business rules (allowed values, transitions, keywords) in one place: `config/constants.py` for Python, mirrored in database `CHECK` constraints and functions.
4. Commit messages follow `type: summary` (`docs:`, `feat:`, `fix:`, `test:`, `chore:`, `deploy:`).
