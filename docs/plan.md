# FixFlow Technical Plan

## 1. Stack

| Layer | Choice | Pinned version |
|---|---|---|
| UI and server | Streamlit (Python), routing with `st.navigation` | streamlit 1.68.0 |
| Auth and database | Supabase Auth plus Postgres with Row Level Security | supabase 2.34.1 |
| AI | Google Gemini `gemini-3.5-flash` (2.5 Flash retired for new users) | google-genai 3.9.0 |
| Config | `.env` locally, Streamlit Secrets in production | python-dotenv 1.2.4 |
| Time zones | IST via `zoneinfo` (`tzdata` for Windows) | tzdata 2026.6 |
| Tests | pytest (dev only, `requirements-dev.txt`) | pytest 9.2.0 |
| Hosting | Streamlit Community Cloud (private GitHub repo) | none |

## 2. Architecture

```
Browser ──HTTPS──► Streamlit server (Python)
                     ├── Supabase REST/Auth   (publishable key + user's access token)
                     └── Gemini API           (GEMINI_API_KEY, server-side only)
```

- The browser only receives rendered UI. API keys never leave the server.
- On login, a Supabase client is created **per Streamlit session** and stored in `st.session_state`. It is never stored in `st.cache_resource`, so sessions are never shared between users.
- The user's role comes from the `profiles` table (protected by RLS), never from client-side state.
- All pages are registered with `st.navigation(position="hidden")`, so Streamlit lists none of them automatically. The visible menu is built per role in `components/sidebar.py`, and every page starts with `guard(role)`, which redirects anyone with the wrong role. (Registering only the role's pages made Streamlit show a "Page not found" dialog on login, logout and refresh.) Data access is still decided by RLS and the database functions.

## 3. Configuration

| Variable | Used by | Notes |
|---|---|---|
| `SUPABASE_URL` | app | Project URL |
| `SUPABASE_PUBLISHABLE_KEY` | app | `sb_publishable_...` only. Never the secret key. |
| `GEMINI_API_KEY` | app | Server-side only |
| `GEMINI_MODEL` | app | Default `gemini-3.5-flash` |
| `GEMINI_FALLBACK_MODEL` | app | Backup on rate limit or daily quota. Default `gemini-3.5-flash-lite`; empty disables it. |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | tests only | Used by the access-control test script. Never hardcoded. |
| `DEMO_STUDENT_1_EMAIL` / `_PASSWORD`, `DEMO_STUDENT_2_EMAIL` / `_PASSWORD` | tests only | Demo accounts for the access-control tests |

`config/settings.py` reads `st.secrets` first, then environment variables (loaded from `.env`), and fails with a clear message if a required variable is missing.

## 4. Database design (`database/setup.sql`)

### 4.1 Tables

**profiles**
| Column | Type | Constraints |
|---|---|---|
| id | uuid | PK, FK → auth.users(id) ON DELETE CASCADE |
| name | text | NOT NULL, 2–100 chars |
| email | text | NOT NULL, UNIQUE |
| role | text | NOT NULL, DEFAULT 'student', CHECK in ('student','admin') |
| room_number | text | NULL, CHECK matches `^[A-Z]-[0-9]{3}$`; required when role = 'student' |
| is_demo | boolean | NOT NULL DEFAULT false |
| created_at | timestamptz | DEFAULT now() |

**complaints**
| Column | Type | Constraints |
|---|---|---|
| id | uuid | PK DEFAULT gen_random_uuid() |
| complaint_number | integer identity | UNIQUE (shown as `FF-0001`) |
| student_id | uuid | NOT NULL FK → profiles(id) |
| room_number | text | NOT NULL, A-101 format |
| description | text | NOT NULL, 10–1000 chars |
| status | text | NOT NULL DEFAULT 'Submitted', CHECK in the 6 statuses |
| ai_suggested_category / _priority / _technician | text | NULL, CHECK allowed values |
| ai_status | text | NOT NULL DEFAULT 'Pending', CHECK in (Pending, Completed, Unavailable, Error) |
| admin_approved_category / _priority | text | NULL, CHECK allowed values |
| assigned_technician_name | text | NULL |
| assigned_technician_type | text | NULL, CHECK allowed values |
| safety_flag | boolean | NOT NULL DEFAULT false, set by the database keyword check |
| reopen_count | integer | NOT NULL DEFAULT 0 |
| is_demo | boolean | NOT NULL DEFAULT false |
| created_at, updated_at | timestamptz | DEFAULT now(); `updated_at` kept current by trigger |
| resolved_at | timestamptz | NULL |
| resolution_confirmed_by | uuid | NULL FK → profiles(id) |

**complaint_status_history**: id, complaint_id (FK, ON DELETE CASCADE), old_status, new_status, changed_by (FK profiles, NOT NULL), remarks (≤500), created_at.

**Indexes:** `complaints(student_id)`, `complaints(status)`, `complaints(created_at)`, `complaint_status_history(complaint_id)`.

### 4.2 Privileges and RLS

- RLS is enabled on all three tables.
- `anon`: no privileges.
- `authenticated`: SELECT only on complaints and history. SELECT on profiles, plus UPDATE on the columns `profiles(name, room_number)` for their own row.
- Policies:
  - profiles: a user selects their own row; an admin selects all; a user updates their own row.
  - complaints: a student selects `student_id = auth.uid()`; an admin selects all.
  - history: a student selects history of their own complaints; an admin selects all.
- There are no INSERT, UPDATE or DELETE policies or grants on complaints or history. All writes go through the functions below.

### 4.3 Functions (all `SECURITY DEFINER`, `SET search_path = ''`, EXECUTE granted to `authenticated` only)

| Function | Caller check | Effect |
|---|---|---|
| `is_admin()` | none | Helper used by policies |
| `handle_new_user()` (trigger on auth.users) | none | Inserts a profile with role **always 'student'**; name and room from sign-up metadata |
| `submit_complaint(p_room, p_description)` | role = student | Validates, inserts `Submitted`, computes `safety_flag`, writes history, returns id and number |
| `record_ai_classification(p_id, p_category, p_priority, p_technician, p_status)` | owner, `ai_status = 'Pending'` | Single write of the AI result |
| `admin_set_classification(p_id, p_category, p_priority, p_technician_type)` | admin, status ≠ Resolved | Sets approved values |
| `admin_assign_technician(p_id, p_name, p_type, p_remarks)` | admin, status in (Submitted, Reopened) | Requires approved category and priority; sets technician; status Assigned; history |
| `admin_advance_status(p_id, p_new_status, p_remarks)` | admin | Only Assigned→In Progress and In Progress→Awaiting Confirmation; history |
| `student_confirm_resolution(p_id)` | owner, status Awaiting Confirmation | Resolved, resolved_at, confirmed_by; history |
| `student_reopen(p_id, p_reason)` | owner, status in (Awaiting Confirmation, Resolved) | Reopened, clears resolution fields, reopen_count+1; history |

Functions lock the complaint row (`FOR UPDATE`) to prevent races, and raise clear error messages that the app turns into plain-language messages.

### 4.4 Admin provisioning (no secret key)

1. Supabase Dashboard → Authentication → Sign In / Providers → Email: turn off **Confirm email**.
2. Dashboard → Authentication → Users → **Add user** → enter the admin email and a strong password, and tick **Auto Confirm User**.
3. In the SQL Editor run `database/promote_admin.sql` after replacing the placeholder with the admin email. The committed file contains only the placeholder.

Demo students are created the same way (step 2) with `example.com` addresses. The seed script then links demo complaints to them.

### 4.5 Demo data scripts

- `database/seed_data.sql`: idempotent. Checks prerequisites (migration 001, admin, three demo accounts), labels the demo accounts, deletes existing demo complaints only, and inserts 11 `[DEMO]` complaints with backdated, consistent history.
- `database/reset_demo_data.sql`: run before the presentation. Deletes **all** complaints (including testers'), then reloads demo data. It carries a clear warning header.

## 5. AI pipeline (`services/ai_service.py`)

1. `redact(text)`: replaces emails, Indian/international phone numbers and phrases like "my name is X" with placeholders.
2. Build the request: a system instruction holding the rules and allowed values, and user content holding the redacted text inside `<<<COMPLAINT_START>>> … <<<COMPLAINT_END>>>`, with the instruction to treat it purely as data.
3. Call `client.models.generate_content` with `temperature=0`, `response_mime_type="application/json"`, a response schema with enums, thinking budget 0 for latency, and a timeout of about 10 s.
4. `validate(raw)`: parse the JSON and coerce each field to an allowed value or its fallback. Unparseable output gives `ai_status = Error`; an exception or timeout gives `Unavailable`.
5. `detect_safety_keywords(text)`: an independent check using word boundaries. The database also computes `safety_flag` itself.
6. Order of operations at submission: `submit_complaint` → show the ID → classify (spinner) → `record_ai_classification`. If anything fails after the complaint is saved, it stays `Pending` or `Unavailable` and the admin classifies it manually.

## 6. Module layout

```
app.py                         entry: config, session, st.navigation by role
config/constants.py            allowed values, statuses, transitions, keywords, colours
config/settings.py             secrets/env loading
services/supabase_client.py    per-session client factory
services/auth_service.py       register, login, logout, current profile
services/complaint_service.py  RPC wrappers + queries, error translation
services/ai_service.py         Gemini, redaction, validation, safety check
pages/*.py                     the screens (see the brief's file structure)
components/*.py                header, sidebar, status/priority badges, complaint card, CSS
utils/validators.py            shared input validation
utils/formatters.py            IST date formatting, FF-ID formatting
database/*.sql                 setup, promote_admin, seed_data, reset_demo_data
tests/                         pytest unit tests + RLS integration script + manual checklist
```

## 7. Testing strategy

- **Unit (pytest, offline):** validators, formatters, AI response validation and fallback, redaction, safety keywords, the injection-wrapping prompt builder, and the transition table.
- **Live AI evaluation script:** runs a fixed set of descriptions (normal, ambiguous, gibberish, injection, safety) against Gemini and prints the results. This is the source for the real AI bug report.
- **Access-control integration script:** signs in as demo student 1, demo student 2 and the admin using credentials from `.env`, and checks isolation, refused writes and refused transitions.
- **Manual checklist:** mobile layout, end-to-end flows, no secrets visible in the browser.

## 8. Deployment

Streamlit Community Cloud from the private GitHub repo with main file `app.py`. Secrets (`SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `GEMINI_API_KEY`, `GEMINI_MODEL`) go in the app's Secrets settings. Smoke test on a phone before the presentation.
