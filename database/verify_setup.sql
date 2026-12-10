-- =============================================================================
-- FixFlow: verify database setup (read-only, changes nothing)
-- Run in the SQL Editor after setup.sql. One result table is returned; every
-- row should show result = PASS.
-- =============================================================================
with checks(check_name, passed) as (
  values
  -- Tables exist with Row Level Security enabled
  ('RLS enabled on profiles',
     coalesce((select relrowsecurity from pg_class where oid = to_regclass('public.profiles')), false)),
  ('RLS enabled on complaints',
     coalesce((select relrowsecurity from pg_class where oid = to_regclass('public.complaints')), false)),
  ('RLS enabled on complaint_status_history',
     coalesce((select relrowsecurity from pg_class where oid = to_regclass('public.complaint_status_history')), false)),

  -- Logged-in users can only read complaints/history directly
  ('authenticated can SELECT complaints',
     has_table_privilege('authenticated', 'public.complaints', 'SELECT')),
  ('authenticated cannot INSERT/UPDATE/DELETE complaints',
     not (has_table_privilege('authenticated', 'public.complaints', 'INSERT')
       or has_table_privilege('authenticated', 'public.complaints', 'UPDATE')
       or has_table_privilege('authenticated', 'public.complaints', 'DELETE'))),
  ('authenticated cannot INSERT/UPDATE/DELETE status history',
     not (has_table_privilege('authenticated', 'public.complaint_status_history', 'INSERT')
       or has_table_privilege('authenticated', 'public.complaint_status_history', 'UPDATE')
       or has_table_privilege('authenticated', 'public.complaint_status_history', 'DELETE'))),
  ('authenticated cannot change profile role',
     not has_column_privilege('authenticated', 'public.profiles', 'role', 'UPDATE')),
  ('authenticated cannot INSERT/DELETE profiles',
     not (has_table_privilege('authenticated', 'public.profiles', 'INSERT')
       or has_table_privilege('authenticated', 'public.profiles', 'DELETE'))),

  -- Anonymous visitors have no access at all
  ('anon has no access to complaints',
     not has_table_privilege('anon', 'public.complaints', 'SELECT')),
  ('anon has no access to profiles',
     not has_table_privilege('anon', 'public.profiles', 'SELECT')),
  ('anon cannot call submit_complaint',
     not has_function_privilege('anon', 'public.submit_complaint(text, text)', 'EXECUTE')),

  -- Workflow functions exist, run as definer, and are callable when logged in
  ('8 workflow functions are SECURITY DEFINER',
     (select count(*) = 8 from pg_proc
       where pronamespace = 'public'::regnamespace and prosecdef
         and proname in ('is_admin','submit_complaint','record_ai_classification',
                         'admin_set_classification','admin_assign_technician',
                         'admin_advance_status','student_confirm_resolution','student_reopen'))),
  ('authenticated can call student_confirm_resolution',
     has_function_privilege('authenticated', 'public.student_confirm_resolution(uuid)', 'EXECUTE')),

  -- Policies and triggers
  ('4 RLS policies present',
     (select count(*) = 4 from pg_policies where schemaname = 'public'
       and policyname in ('profiles_select','profiles_update_own','complaints_select','status_history_select'))),
  ('No DELETE policies anywhere',
     not exists (select 1 from pg_policies where schemaname = 'public' and cmd in ('DELETE','ALL'))),
  ('Sign-up trigger on auth.users',
     exists (select 1 from pg_trigger where tgname = 'on_auth_user_created' and not tgisinternal)),

  -- Business rules
  ('Safety keyword check works',
     public.ff_has_safety_keywords('Sparks from the switch board')
     and not public.ff_has_safety_keywords('Ceiling fan makes a squeaking noise')),
  ('Power failure counts as a safety keyword (migration 001)',
     public.ff_has_safety_keywords('Complete power failure on our floor')
     and public.ff_has_safety_keywords('There is no power in my room')),
  ('Every auth user has a profile',
     not exists (select 1 from auth.users u where not exists (select 1 from public.profiles p where p.id = u.id))),
  ('Exactly one admin (run promote_admin.sql first)',
     (select count(*) = 1 from public.profiles where role = 'admin'))
)
select check_name, case when passed then 'PASS' else 'FAIL' end as result
from checks;
