# FixFlow database setup guide

Run these steps once, in order, in the Supabase dashboard. Nothing here needs the secret or service-role key.

## Step 1: Turn off email confirmation (MVP decision)
Authentication → Sign In / Providers → Email → turn **Confirm email** off → Save.
*(Known limitation: users don't have to prove they own their email address.)*

## Step 2: Create the tables, security rules and functions
SQL Editor → New query → paste all of `database/setup.sql` → **Run**.
Expected result: "Success. No rows returned." The script runs as a single transaction, so if anything fails, nothing is changed.

Before running, check Table Editor → schema `public`. It should have no existing `profiles`, `complaints` or `complaint_status_history` tables from another template.

## Step 3: Create the admin account
Authentication → Users → **Add user** → **Create new user**
- Email: the admin email
- Password: a strong password (store it in a password manager, never in the repo)
- Tick **Auto Confirm User** → Create user

## Step 4: Promote that account to admin
SQL Editor → New query → paste `database/promote_admin.sql` → replace the two placeholders **in the editor only** → Run.
Expected result: one row showing the admin email with `role = admin`. Don't save the edited file back into the repo.

## Step 5: Verify
SQL Editor → New query → paste `database/verify_setup.sql` → Run.
Expected result: every row shows **PASS**.

## What the setup creates

| Object | Purpose |
|---|---|
| `profiles` | One row per user. Role is `student` or `admin`; sign-ups are always `student`. |
| `complaints` | The complaints. AI suggestions are stored separately from admin-approved values. |
| `complaint_status_history` | Every status change: who made it, when, and remarks |
| RLS policies | Students read only their own rows; admins read all |
| Table permissions | Logged-in users can only **read**. No one can insert, update or delete directly. |
| Workflow functions | The only way to change data. Each checks role, ownership and the allowed status step. |
| Sign-up trigger | Creates the profile automatically and forces role `student` |
