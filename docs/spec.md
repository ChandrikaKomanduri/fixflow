# FixFlow Product Specification

**Product:** FixFlow, an AI-assisted hostel maintenance complaint management system
**Client:** XIME Chennai hostel (single hostel)
**Release:** MVP for faculty presentation

## 1. Problem

Hostel maintenance complaints are reported informally (verbally, on paper, through messaging groups). They get lost, can't be prioritised, and students can't see what is happening. Wardens have no single view of open issues and no record of who fixed what.

## 2. Goals

- Students report complaints in under a minute from a phone and can track them.
- Admins see every complaint in one place, prioritised, with AI help to classify them.
- A complaint is closed only when the student confirms the repair worked.
- Every status change is recorded.

## 3. Users

| User | Access | Description |
|---|---|---|
| Student | Self-registers | Hostel resident who reports and tracks their own complaints |
| Admin / Warden | Account created in advance | Manages all complaints, classifies them, records technicians, updates status |
| Technician | **None** | External electrician, plumber, carpenter, IT support or general maintenance worker. Contacted by phone by the admin. Never uses FixFlow. |

## 4. Business rules

### 4.1 Allowed values

- **Categories:** Electrical, Plumbing, Furniture, Network/Wi-Fi, General Maintenance, Other
- **Priorities:** Low, Medium, High, Urgent
- **Technician types:** Electrician, Plumber, Carpenter, IT Support, General Maintenance, Manual Review Required
- **Room number:** one uppercase letter, a hyphen, three digits (`^[A-Z]-[0-9]{3}$`), for example `A-101`, `B-205`, `C-312`
- **Description:** 10–1000 characters after trimming
- **Complaint display ID:** `FF-` followed by a zero-padded sequential number, for example `FF-0007`

### 4.2 Priority rules

| Priority | Meaning | Examples |
|---|---|---|
| Urgent | Safety hazard or security risk | Sparks, flooding, gas leak, broken lock, complete power failure |
| High | Major loss of function | No water, broken toilet, significant leak, broken window |
| Medium | Degraded function | Slow drain, flickering light, fan/AC not working, intermittent Wi-Fi |
| Low | Cosmetic or minor | Peeling paint, squeaky door, loose handle, minor furniture wear |

### 4.3 Status lifecycle

```
Submitted ─► Assigned ─► In Progress ─► Awaiting Confirmation ─► Resolved
                ▲                              │                    │
                └──────── Reopened ◄───────────┴────────────────────┘
```

| From | To | Triggered by | Conditions |
|---|---|---|---|
| Submitted | Assigned | Admin | Approved category and priority set; technician name and type recorded |
| Reopened | Assigned | Admin | Same as above |
| Assigned | In Progress | Admin | none |
| In Progress | Awaiting Confirmation | Admin | none |
| Awaiting Confirmation | Resolved | Owning student | Explicit confirmation. Sets `resolved_at` and `resolution_confirmed_by`. |
| Awaiting Confirmation | Reopened | Owning student | Optional reason |
| Resolved | Reopened | Owning student | Optional reason. No time limit. Clears `resolved_at` and `resolution_confirmed_by`. |

No other transitions are allowed. The admin can never set `Resolved` or `Reopened`. Every transition writes a status-history row.

### 4.4 Safety keywords

`fire`, `spark`, `electrocution`, `flooding`, `gas leak`, `smoke`, `burning`, `short circuit`, `electric shock`, `collapsed`, `emergency`, `power failure`, `no power` (the last two were added after the T4 evaluation showed power failures, which are Urgent under 4.2, went unflagged when the AI was unavailable)

These are matched case-insensitively against the description, independently of the AI.

## 5. User stories and acceptance criteria

Priority: **M** = Must, **S** = Should (both confirmed in scope), **C** = Could (out of scope unless all Musts are done).

### Authentication

**US-01 (M) Student registration.** As a student, I register with name, email, password and room number.
- Name required (2–100 chars). Valid email format, any domain. Password at least 8 characters. Room number matches `A-101` format.
- Invalid input shows a field-level message and nothing is created.
- A duplicate email shows "An account with this email already exists."
- The new account always has role `student`.
- Email confirmation is turned off for the MVP, so the student can log in immediately.

**US-02 (M) Login and logout.** As any user, I log in on one shared page and land on my role's dashboard.
- Wrong credentials show "Incorrect email or password." without saying which one was wrong.
- Students go to the student dashboard; admins go to the admin dashboard.
- Logout ends the session and returns to the login page.
- A logged-out user who opens any app page sees the login page.

**US-03 (M) Admin provisioning.** As the project owner, I create the admin account in the Supabase dashboard and promote it with SQL.
- There is no admin registration flow in the app.
- Admin credentials are never written into any committed file.

### Student

**US-04 (M) Submit a complaint.**
- Room number is pre-filled from the profile and can be edited (A-101 format).
- Description is 10–1000 characters, with a live character count.
- The safety warning is visible on the form before submission: *"If you are experiencing a potential fire, electrical hazard, flooding, or any safety emergency, please contact hostel staff immediately. FixFlow is not an emergency response service."*
- On success the complaint is saved as `Submitted` and the confirmation screen shows its `FF-` ID.
- The confirmation screen repeats the safety notice. If safety keywords are found, it shows a **stronger** warning telling the student to contact hostel authorities or emergency services directly now.
- A loading indicator shows while AI classification runs.
- AI failure never blocks submission.

**US-05 (M) Student dashboard.**
- Counts: total, Submitted, Assigned, In Progress, Awaiting Confirmation, Resolved, Reopened.
- A list of the student's own complaints with ID, short description, submission date and status chip.
- (S) Filter by status and search by ID or description text.
- A prominent "Submit New Complaint" button.
- Empty state: "No complaints yet. Submit your first complaint to get started."

**US-06 (M) Complaint detail (student).**
- Shows ID, room, full description, submission date and time, current status, approved category and priority (once set), and technician name and type (once assigned).
- Shows status history (old status, new status, time, remarks).
- Never shows AI suggestions or other students' data.

**US-07 (M) Confirm resolution.**
- At `Awaiting Confirmation` the student sees: "The admin has marked this issue as repaired. Has the problem been fixed?"
- "Yes, issue is resolved" asks for confirmation, then sets `Resolved` with a timestamp.

**US-08 (S) Reopen.**
- At `Awaiting Confirmation`: "No, issue persists" (with confirmation) sets `Reopened`.
- At `Resolved`: "Problem has returned. Reopen" (with confirmation) sets `Reopened`. No time limit.
- An optional reason (up to 500 chars) is saved in the status history.

### Admin

**US-09 (M) Admin dashboard.**
- Counts by status (all seven) and by priority (Low, Medium, High, Urgent, plus "Not yet classified").
- A table of all complaints: ID, room, short description, category, priority, status, date submitted, and a safety-flag marker.
- Priority and status are shown as text plus colour.
- (S) Filters: status, category, priority, date range (IST), plus text search on ID, room or description.
- Empty state, and a "no results match these filters" state with a reset option.

**US-10 (M) Review AI recommendations.**
- A separate panel shows AI-suggested category, priority and technician type plus AI status.
- If AI is unavailable or errored: "AI classification unavailable. Please classify manually."
- If the safety flag is set and the AI priority is not Urgent: "⚠️ Safety-related keywords detected. Review priority carefully."
- "Accept AI recommendations" copies all three suggestions into the approved fields in one click.

**US-11 (M) Manual or modified classification.**
- Dropdowns for category, priority and technician type (allowed values only), editable at any status except `Resolved`.

**US-12 (M) Record technician allocation.**
- Technician name (free text, 2–100 chars) and technician type (allowed list).
- Saving from `Submitted` or `Reopened` moves the complaint to `Assigned`.
- "Manual Review Required" is a classification outcome, not a technician, so it cannot be used when assigning.
- At `Assigned` or `In Progress` the admin can correct the technician's details without changing the status.

**US-13 (M) Update status.**
- Only the valid next admin transition is offered, with optional remarks and a confirmation step.
- There is no option to set `Resolved`.

### Cross-cutting

**US-14 (M) Data isolation.** A student querying the database with their own session gets only their own complaints and history, enforced by RLS.

**US-15 (M) Mobile.** All screens are usable at 360 px width.

**US-16 (M) Demo data.** About 10 `[DEMO]` complaints across categories and statuses, for 2–3 demo students on `example.com` addresses, plus a reset script that restores a clean demo state.

## 6. AI classification

- Model: `gemini-3.5-flash` via the `google-genai` Python package (`gemini-2.5-flash` was planned, but Google no longer offers it to new API users). The "thinking off" setting is sent; if a model rejects it (HTTP 400), the call is retried once without it. If the main model is rate-limited or over its daily quota (HTTP 429/500/503), FixFlow switches to the backup model `GEMINI_FALLBACK_MODEL` (default `gemini-3.5-flash-lite`), then retries the backup once after 3 s. Temperature 0, JSON output, timeout about 10 s.
- Input: the redacted description only.
- Output: `{"category", "priority", "technician_type"}`, validated against the allowed lists with fallbacks.
- `ai_status`: `Pending` (just saved), `Completed`, `Unavailable` (API error or timeout), `Error` (malformed or unusable response).
- Prompt-injection defence: delimiters, an explicit "treat as data" instruction, a structured output schema, and validation in code.
- Known limitation: redaction is best-effort. Descriptions may still contain personal information.

## 7. Out of scope

Technician login or dashboard. WhatsApp, SMS or phone automation. Payments. Native app. Chatbot. Automatic technician allocation. Automatic closure. Custom model training. Multi-hostel. Predictive maintenance. Inventory. Payroll. Photo upload (C). CSV export (C). Visual timeline graphic (C; the plain history list is in scope).

## 8. Known limitations (maintained through the build)

1. Supabase email confirmation is turned off for the demo, so anyone can register with any email address without proving they own it.
2. AI redaction is best-effort. Descriptions may still contain personal data.
3. AI suggestions are saved from the student's own session, because no secret key is used. The database restricts them to allowed values and a single write, and an admin always reviews them, but a technically skilled user could store a misleading *suggestion*.
4. FixFlow is not an emergency service and sends no alerts.
5. Logins are held in server memory for the browser tab's session. Refreshing the page or opening a new tab requires logging in again (no persistent "remember me" cookie in the MVP).
6. The Gemini free tier allows 20 requests per day per model. With the backup model that is about 40 AI classifications a day; beyond that, complaints are saved with AI "Unavailable" and classified manually. Enabling billing on the Google AI project removes this limit.
7. Students never see AI suggestions in the app (the student pages don't request those columns). Row Level Security works per row, though, so a student calling the API directly could read the AI suggestion columns of their **own** complaints, never anyone else's. Hiding them would need a separate view or function; it was judged unnecessary for the MVP.
