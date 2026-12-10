-- =============================================================================
-- FixFlow: promote one existing account to admin
-- -----------------------------------------------------------------------------
-- Before running:
--   1. Create the account in Supabase Dashboard -> Authentication -> Users ->
--      Add user -> Create new user (tick "Auto Confirm User").
--   2. Run database/setup.sql first.
--
-- How to run:
--   Paste into the SQL Editor, replace the two placeholders below IN THE EDITOR
--   ONLY, then Run. Do NOT save the edited copy back into this repository:
--   admin details must never be committed.
--
-- Why this is safe: the SQL Editor runs with database-owner rights that the
-- app never has. The app has no way to change a user's role.
-- =============================================================================
do $$
declare
  v_email text := lower(btrim('REPLACE_WITH_ADMIN_EMAIL'));
  v_name  text := btrim('REPLACE_WITH_ADMIN_DISPLAY_NAME');   -- e.g. Hostel Warden
  v_count integer;
begin
  if v_email like 'replace_with%' or v_name like 'REPLACE_WITH%' then
    raise exception 'Replace both placeholders before running this script.';
  end if;

  update public.profiles
     set role = 'admin',
         name = v_name,
         room_number = null
   where email = v_email;
  get diagnostics v_count = row_count;

  if v_count = 0 then
    raise exception 'No account found for %. Create it under Authentication -> Users first, and make sure setup.sql has been run.', v_email;
  end if;
end
$$;

-- Shows who is admin now (expect exactly one row).
select id, name, email, role, created_at
from public.profiles
where role = 'admin';
