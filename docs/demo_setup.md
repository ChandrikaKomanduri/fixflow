# FixFlow demo setup (faculty presentation)

All demo data is **fictional**: complaints start with `[DEMO]`, demo accounts use reserved `example.com` addresses, and technician names are marked "(demo …)". No real student data is used.

## 1. One-time setup

| Step | Where | What |
|---|---|---|
| 1 | SQL Editor | `database/setup.sql`, then `database/promote_admin.sql` (see `docs/database_setup.md`) |
| 2 | SQL Editor | `database/migrations/001_power_failure_safety_keywords.sql` (the last query should return true, true, false) |
| 3 | App or Supabase | The three demo student accounts must exist (table below) |
| 4 | SQL Editor | `database/seed_data.sql`, which loads the 11 demo complaints |

### Demo accounts

| Account | Room | Password |
|---|---|---|
| `demo.student1@example.com` (Demo Student One) | A-101 | `DEMO_STUDENT_1_PASSWORD` in your local `.env` |
| `demo.student2@example.com` (Demo Student Two) | B-205 | `DEMO_STUDENT_2_PASSWORD` in your local `.env` |
| `demo.student3@example.com` (Demo Student Three) | C-312 | `DEMO_STUDENT_3_PASSWORD` in your local `.env` |
| Admin | — | Your admin account (`ADMIN_EMAIL` / `ADMIN_PASSWORD` in `.env`) |

Passwords are never stored in the repository. To create a missing demo account, register it in the app (Create a student account) or add it in Supabase → Authentication → Users with **Auto Confirm User** ticked.

## 2. Before the presentation

1. **Day before:** run `database/reset_demo_data.sql`. It deletes **every** complaint (including testers') and reloads the demo set as FF-0001 to FF-0011. Accounts are kept.
2. **On the day:** don't run `tests/ai_eval.py`. The Gemini free tier allows 20 requests per model per day, and the evaluation alone uses 20.
3. Open the deployed URL on a phone and log in once as a demo student and once as the admin.

## 3. What each demo complaint shows

Numbers assume a fresh `reset_demo_data.sql`.

| ID | Student | Status | What it demonstrates |
|---|---|---|---|
| FF-0001 | One | Resolved | Full lifecycle, confirmed by the student |
| FF-0002 | One | Reopened | Student reopened with a reason; admin reassigns |
| FF-0003 | Two | Resolved | Category **Other** |
| FF-0004 | Two | In Progress | General Maintenance, Low |
| FF-0005 | Three | **Awaiting Confirmation** | Log in as Student Three and confirm or reopen |
| FF-0006 | Three | Assigned | Furniture, Medium |
| FF-0007 | Two | In Progress | Plumbing, **High** |
| FF-0008 | One | Assigned | **Urgent** electrical with sparks: safety flag |
| FF-0009 | One | Submitted | **AI Error**: manual classification |
| FF-0010 | Two | Submitted | AI suggestion waiting for admin review (Accept AI) |
| FF-0011 | Three | Submitted | **Power failure**, AI Unavailable: safety warning plus manual classification |

Suggested live flow: student submits a new complaint (AI runs live) → admin reviews FF-0010 and the new one, accepts AI, assigns a technician, moves it to Awaiting Confirmation → student confirms it.
