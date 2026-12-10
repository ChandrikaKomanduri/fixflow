-- =============================================================================
-- FixFlow database setup
-- -----------------------------------------------------------------------------
-- Run in: Supabase Dashboard -> SQL Editor -> New query -> paste -> Run.
-- Safe to re-run: tables use IF NOT EXISTS, functions use CREATE OR REPLACE,
-- and policies/triggers are dropped and recreated.
-- Everything runs in one transaction: if any statement fails, nothing changes.
--
-- Security model (see docs/plan.md section 4):
--   * Row Level Security on every table.
--   * Logged-in users may only READ tables (RLS limits which rows).
--   * Every write goes through a SECURITY DEFINER function below that checks
--     the caller's role, ownership and the allowed status transition.
--   * Sign-ups always become 'student'. Admins are promoted by promote_admin.sql.
-- =============================================================================

begin;

-- -----------------------------------------------------------------------------
-- 1. Allowed values (single source of truth in SQL; mirrored in
--    config/constants.py)
-- -----------------------------------------------------------------------------
create or replace function public.ff_categories() returns text[]
language sql immutable set search_path = '' as $$
  select array['Electrical','Plumbing','Furniture','Network/Wi-Fi','General Maintenance','Other']
$$;

create or replace function public.ff_priorities() returns text[]
language sql immutable set search_path = '' as $$
  select array['Low','Medium','High','Urgent']
$$;

create or replace function public.ff_technician_types() returns text[]
language sql immutable set search_path = '' as $$
  select array['Electrician','Plumber','Carpenter','IT Support','General Maintenance','Manual Review Required']
$$;

create or replace function public.ff_statuses() returns text[]
language sql immutable set search_path = '' as $$
  select array['Submitted','Assigned','In Progress','Awaiting Confirmation','Resolved','Reopened']
$$;

create or replace function public.ff_ai_statuses() returns text[]
language sql immutable set search_path = '' as $$
  select array['Pending','Completed','Unavailable','Error']
$$;

-- Independent safety-keyword check (mirrors SAFETY_KEYWORDS in Python).
create or replace function public.ff_has_safety_keywords(p_text text) returns boolean
language sql immutable set search_path = '' as $$
  select coalesce(p_text, '') ~* (
    '\m(fires?|sparks?|sparking|electrocution|electrocuted|flood|floods|flooding|flooded'
    || '|gas\s+leak(s|ing)?|smoke|smoking|burning|burnt|short\s+circuit(s|ed)?'
    || '|electric\s+shock(s)?|collapsed?|collapsing|emergency'
    || '|power\s+failures?|no\s+power)\M'
  )
$$;

-- -----------------------------------------------------------------------------
-- 2. Tables
-- -----------------------------------------------------------------------------
create table if not exists public.profiles (
  id          uuid primary key references auth.users (id) on delete cascade,
  name        text not null check (char_length(btrim(name)) between 2 and 100),
  email       text not null unique,
  role        text not null default 'student' check (role in ('student', 'admin')),
  room_number text check (room_number ~ '^[A-Z]-[0-9]{3}$'),
  is_demo     boolean not null default false,
  created_at  timestamptz not null default now()
);

create table if not exists public.complaints (
  id                       uuid primary key default gen_random_uuid(),
  complaint_number         integer generated always as identity unique,
  student_id               uuid not null references public.profiles (id),
  room_number              text not null check (room_number ~ '^[A-Z]-[0-9]{3}$'),
  description              text not null check (char_length(description) between 10 and 1000),
  status                   text not null default 'Submitted'
                             check (status = any (public.ff_statuses())),
  ai_suggested_category    text check (ai_suggested_category = any (public.ff_categories())),
  ai_suggested_priority    text check (ai_suggested_priority = any (public.ff_priorities())),
  ai_suggested_technician  text check (ai_suggested_technician = any (public.ff_technician_types())),
  ai_status                text not null default 'Pending'
                             check (ai_status = any (public.ff_ai_statuses())),
  admin_approved_category  text check (admin_approved_category = any (public.ff_categories())),
  admin_approved_priority  text check (admin_approved_priority = any (public.ff_priorities())),
  assigned_technician_name text check (char_length(btrim(assigned_technician_name)) between 2 and 100),
  assigned_technician_type text check (assigned_technician_type = any (public.ff_technician_types())),
  safety_flag              boolean not null default false,
  reopen_count             integer not null default 0 check (reopen_count >= 0),
  is_demo                  boolean not null default false,
  created_at               timestamptz not null default now(),
  updated_at               timestamptz not null default now(),
  resolved_at              timestamptz,
  resolution_confirmed_by  uuid references public.profiles (id),
  constraint complaints_resolved_consistency
    check ((status = 'Resolved') = (resolved_at is not null and resolution_confirmed_by is not null))
);

create table if not exists public.complaint_status_history (
  id           uuid primary key default gen_random_uuid(),
  complaint_id uuid not null references public.complaints (id) on delete cascade,
  old_status   text check (old_status = any (public.ff_statuses())),
  new_status   text not null check (new_status = any (public.ff_statuses())),
  changed_by   uuid not null references public.profiles (id),
  remarks      text check (char_length(remarks) <= 500),
  created_at   timestamptz not null default now()
);

create index if not exists complaints_student_id_idx  on public.complaints (student_id);
create index if not exists complaints_status_idx      on public.complaints (status);
create index if not exists complaints_created_at_idx  on public.complaints (created_at);
create index if not exists status_history_complaint_idx
  on public.complaint_status_history (complaint_id, created_at);

-- Keep updated_at current on every change.
create or replace function public.ff_set_updated_at() returns trigger
language plpgsql set search_path = '' as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

drop trigger if exists complaints_set_updated_at on public.complaints;
create trigger complaints_set_updated_at
  before update on public.complaints
  for each row execute function public.ff_set_updated_at();

-- -----------------------------------------------------------------------------
-- 3. Profiles are created automatically on sign-up. Role is ALWAYS 'student':
--    anything the sign-up request sends for "role" is ignored.
-- -----------------------------------------------------------------------------
create or replace function public.ff_handle_new_user() returns trigger
language plpgsql security definer set search_path = '' as $$
declare
  v_name text;
  v_room text;
begin
  v_name := btrim(coalesce(new.raw_user_meta_data ->> 'name', ''));
  if char_length(v_name) < 2 then
    v_name := split_part(coalesce(new.email, ''), '@', 1);  -- accounts added in the dashboard
  end if;
  if char_length(v_name) < 2 then
    v_name := 'Student';
  end if;

  v_room := nullif(upper(btrim(coalesce(new.raw_user_meta_data ->> 'room_number', ''))), '');
  if v_room is not null and v_room !~ '^[A-Z]-[0-9]{3}$' then
    raise exception 'Room number must look like A-101.' using errcode = '22023';
  end if;

  insert into public.profiles (id, name, email, role, room_number)
  values (new.id, left(v_name, 100), lower(new.email), 'student', v_room);
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.ff_handle_new_user();

-- Backfill: users created before this script ran (e.g. the admin) get a profile.
insert into public.profiles (id, name, email, role)
select u.id,
       case when char_length(split_part(u.email, '@', 1)) >= 2
            then left(split_part(u.email, '@', 1), 100) else 'Student' end,
       lower(u.email),
       'student'
from auth.users u
where u.email is not null
  and not exists (select 1 from public.profiles p where p.id = u.id);

-- -----------------------------------------------------------------------------
-- 4. Role helper (SECURITY DEFINER so policies can call it without recursion)
-- -----------------------------------------------------------------------------
create or replace function public.is_admin() returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (
    select 1 from public.profiles
    where id = (select auth.uid()) and role = 'admin'
  )
$$;

-- -----------------------------------------------------------------------------
-- 5. Table privileges and Row Level Security
-- -----------------------------------------------------------------------------
alter table public.profiles                 enable row level security;
alter table public.complaints               enable row level security;
alter table public.complaint_status_history enable row level security;

-- Start from nothing, then grant read-only access.
revoke all on public.profiles, public.complaints, public.complaint_status_history
  from public, anon, authenticated;
grant select on public.profiles, public.complaints, public.complaint_status_history
  to authenticated;
-- Users may edit only their own name and room number (never role/email).
grant update (name, room_number) on public.profiles to authenticated;

drop policy if exists profiles_select on public.profiles;
create policy profiles_select on public.profiles
  for select to authenticated
  using (id = (select auth.uid()) or (select public.is_admin()));

drop policy if exists profiles_update_own on public.profiles;
create policy profiles_update_own on public.profiles
  for update to authenticated
  using (id = (select auth.uid()))
  with check (id = (select auth.uid()));

drop policy if exists complaints_select on public.complaints;
create policy complaints_select on public.complaints
  for select to authenticated
  using (student_id = (select auth.uid()) or (select public.is_admin()));

drop policy if exists status_history_select on public.complaint_status_history;
create policy status_history_select on public.complaint_status_history
  for select to authenticated
  using (
    (select public.is_admin())
    or exists (
      select 1 from public.complaints c
      where c.id = complaint_status_history.complaint_id
        and c.student_id = (select auth.uid())
    )
  );
-- No INSERT/UPDATE/DELETE policies on complaints or history: direct writes
-- are impossible. The functions below are the only way to change data.

-- -----------------------------------------------------------------------------
-- 6. Workflow functions (the ONLY write path for complaints)
--    Errors use plain-language messages that the app shows to users.
-- -----------------------------------------------------------------------------

-- 6.1 Student submits a complaint.
create or replace function public.submit_complaint(p_room_number text, p_description text)
returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  v_uid  uuid := auth.uid();
  v_room text := upper(btrim(coalesce(p_room_number, '')));
  v_desc text := btrim(coalesce(p_description, ''));
  v_flag boolean;
  v_id   uuid;
  v_num  integer;
begin
  if v_uid is null then
    raise exception 'Please log in again.' using errcode = '42501';
  end if;
  if not exists (select 1 from public.profiles where id = v_uid and role = 'student') then
    raise exception 'Only students can submit complaints.' using errcode = '42501';
  end if;
  if v_room !~ '^[A-Z]-[0-9]{3}$' then
    raise exception 'Room number must look like A-101.' using errcode = '22023';
  end if;
  if char_length(v_desc) < 10 or char_length(v_desc) > 1000 then
    raise exception 'Description must be between 10 and 1000 characters.' using errcode = '22023';
  end if;

  v_flag := public.ff_has_safety_keywords(v_desc);

  insert into public.complaints (student_id, room_number, description, safety_flag)
  values (v_uid, v_room, v_desc, v_flag)
  returning id, complaint_number into v_id, v_num;

  insert into public.complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks)
  values (v_id, null, 'Submitted', v_uid, 'Complaint submitted');

  return jsonb_build_object('id', v_id, 'complaint_number', v_num, 'safety_flag', v_flag);
end;
$$;

-- 6.2 Store the AI result once, from the submitting student's session.
create or replace function public.record_ai_classification(
  p_complaint_id uuid,
  p_category     text,
  p_priority     text,
  p_technician   text,
  p_ai_status    text
) returns void
language plpgsql security definer set search_path = '' as $$
declare
  v_uid uuid := auth.uid();
  v_row public.complaints%rowtype;
begin
  select * into v_row from public.complaints
  where id = p_complaint_id and student_id = v_uid
  for update;
  if not found then
    raise exception 'Complaint not found.' using errcode = 'P0002';
  end if;
  if v_row.ai_status <> 'Pending' then
    raise exception 'AI classification has already been recorded.' using errcode = '22023';
  end if;
  if p_ai_status is null or not (p_ai_status = any (array['Completed','Unavailable','Error'])) then
    raise exception 'Invalid AI status.' using errcode = '22023';
  end if;

  if p_ai_status = 'Completed' then
    if p_category is null or not (p_category = any (public.ff_categories()))
       or p_priority is null or not (p_priority = any (public.ff_priorities()))
       or p_technician is null or not (p_technician = any (public.ff_technician_types())) then
      raise exception 'Invalid AI classification values.' using errcode = '22023';
    end if;
    update public.complaints
       set ai_status = 'Completed',
           ai_suggested_category = p_category,
           ai_suggested_priority = p_priority,
           ai_suggested_technician = p_technician
     where id = p_complaint_id;
  else
    update public.complaints
       set ai_status = p_ai_status,
           ai_suggested_category = null,
           ai_suggested_priority = null,
           ai_suggested_technician = null
     where id = p_complaint_id;
  end if;
end;
$$;

-- 6.3 Admin accepts or overrides the classification (any status except Resolved).
create or replace function public.admin_set_classification(
  p_complaint_id    uuid,
  p_category        text,
  p_priority        text,
  p_technician_type text
) returns void
language plpgsql security definer set search_path = '' as $$
declare
  v_status text;
begin
  if not public.is_admin() then
    raise exception 'Only admins can classify complaints.' using errcode = '42501';
  end if;
  select status into v_status from public.complaints where id = p_complaint_id for update;
  if not found then
    raise exception 'Complaint not found.' using errcode = 'P0002';
  end if;
  if v_status = 'Resolved' then
    raise exception 'Resolved complaints cannot be reclassified.' using errcode = '22023';
  end if;
  if p_category is null or not (p_category = any (public.ff_categories())) then
    raise exception 'Choose a valid category.' using errcode = '22023';
  end if;
  if p_priority is null or not (p_priority = any (public.ff_priorities())) then
    raise exception 'Choose a valid priority.' using errcode = '22023';
  end if;
  if p_technician_type is null or not (p_technician_type = any (public.ff_technician_types())) then
    raise exception 'Choose a valid technician type.' using errcode = '22023';
  end if;

  update public.complaints
     set admin_approved_category  = p_category,
         admin_approved_priority  = p_priority,
         assigned_technician_type = p_technician_type
   where id = p_complaint_id;
end;
$$;

-- 6.4 Admin records the technician.
--     From Submitted/Reopened: moves to Assigned.
--     From Assigned/In Progress: corrects technician details, status unchanged.
create or replace function public.admin_assign_technician(
  p_complaint_id    uuid,
  p_technician_name text,
  p_technician_type text,
  p_remarks         text default null
) returns void
language plpgsql security definer set search_path = '' as $$
declare
  v_uid     uuid := auth.uid();
  v_row     public.complaints%rowtype;
  v_name    text := btrim(coalesce(p_technician_name, ''));
  v_remarks text := nullif(btrim(coalesce(p_remarks, '')), '');
begin
  if not public.is_admin() then
    raise exception 'Only admins can assign technicians.' using errcode = '42501';
  end if;
  select * into v_row from public.complaints where id = p_complaint_id for update;
  if not found then
    raise exception 'Complaint not found.' using errcode = 'P0002';
  end if;
  if char_length(v_name) < 2 or char_length(v_name) > 100 then
    raise exception 'Technician name must be between 2 and 100 characters.' using errcode = '22023';
  end if;
  if p_technician_type is null
     or not (p_technician_type = any (public.ff_technician_types()))
     or p_technician_type = 'Manual Review Required' then
    raise exception 'Choose the type of technician being sent.' using errcode = '22023';
  end if;
  if char_length(v_remarks) > 500 then
    raise exception 'Remarks must be 500 characters or fewer.' using errcode = '22023';
  end if;

  if v_row.status in ('Submitted', 'Reopened') then
    if v_row.admin_approved_category is null or v_row.admin_approved_priority is null then
      raise exception 'Approve a category and priority before assigning a technician.' using errcode = '22023';
    end if;
    update public.complaints
       set status = 'Assigned',
           assigned_technician_name = v_name,
           assigned_technician_type = p_technician_type
     where id = p_complaint_id;
    insert into public.complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks)
    values (p_complaint_id, v_row.status, 'Assigned', v_uid,
            coalesce(v_remarks, 'Technician assigned: ' || v_name || ' (' || p_technician_type || ')'));
  elsif v_row.status in ('Assigned', 'In Progress') then
    update public.complaints
       set assigned_technician_name = v_name,
           assigned_technician_type = p_technician_type
     where id = p_complaint_id;
  else
    raise exception 'A technician cannot be changed when the complaint is %.', v_row.status
      using errcode = '22023';
  end if;
end;
$$;

-- 6.5 Admin moves work forward. Only these two steps are allowed:
--     Assigned -> In Progress, In Progress -> Awaiting Confirmation.
create or replace function public.admin_advance_status(
  p_complaint_id uuid,
  p_new_status   text,
  p_remarks      text default null
) returns void
language plpgsql security definer set search_path = '' as $$
declare
  v_uid     uuid := auth.uid();
  v_status  text;
  v_remarks text := nullif(btrim(coalesce(p_remarks, '')), '');
begin
  if not public.is_admin() then
    raise exception 'Only admins can update complaint status.' using errcode = '42501';
  end if;
  select status into v_status from public.complaints where id = p_complaint_id for update;
  if not found then
    raise exception 'Complaint not found.' using errcode = 'P0002';
  end if;
  if not ((v_status = 'Assigned' and p_new_status = 'In Progress')
       or (v_status = 'In Progress' and p_new_status = 'Awaiting Confirmation')) then
    raise exception 'Status cannot change from % to %.', v_status, coalesce(p_new_status, '(none)')
      using errcode = '22023';
  end if;
  if char_length(v_remarks) > 500 then
    raise exception 'Remarks must be 500 characters or fewer.' using errcode = '22023';
  end if;

  update public.complaints set status = p_new_status where id = p_complaint_id;
  insert into public.complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks)
  values (p_complaint_id, v_status, p_new_status, v_uid, v_remarks);
end;
$$;

-- 6.6 Student confirms the fix. Only the complaint's owner can do this.
create or replace function public.student_confirm_resolution(p_complaint_id uuid)
returns void
language plpgsql security definer set search_path = '' as $$
declare
  v_uid    uuid := auth.uid();
  v_status text;
begin
  select status into v_status from public.complaints
  where id = p_complaint_id and student_id = v_uid
  for update;
  if not found then
    raise exception 'Complaint not found.' using errcode = 'P0002';
  end if;
  if v_status <> 'Awaiting Confirmation' then
    raise exception 'Only complaints awaiting your confirmation can be marked resolved.' using errcode = '22023';
  end if;

  update public.complaints
     set status = 'Resolved',
         resolved_at = now(),
         resolution_confirmed_by = v_uid
   where id = p_complaint_id;
  insert into public.complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks)
  values (p_complaint_id, v_status, 'Resolved', v_uid, 'Student confirmed the issue is fixed');
end;
$$;

-- 6.7 Student reopens (from Awaiting Confirmation or Resolved, no time limit).
create or replace function public.student_reopen(p_complaint_id uuid, p_reason text default null)
returns void
language plpgsql security definer set search_path = '' as $$
declare
  v_uid    uuid := auth.uid();
  v_status text;
  v_reason text := nullif(btrim(coalesce(p_reason, '')), '');
begin
  select status into v_status from public.complaints
  where id = p_complaint_id and student_id = v_uid
  for update;
  if not found then
    raise exception 'Complaint not found.' using errcode = 'P0002';
  end if;
  if v_status not in ('Awaiting Confirmation', 'Resolved') then
    raise exception 'Only repaired or resolved complaints can be reopened.' using errcode = '22023';
  end if;
  if char_length(v_reason) > 500 then
    raise exception 'Reason must be 500 characters or fewer.' using errcode = '22023';
  end if;

  update public.complaints
     set status = 'Reopened',
         resolved_at = null,
         resolution_confirmed_by = null,
         reopen_count = reopen_count + 1
   where id = p_complaint_id;
  insert into public.complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks)
  values (p_complaint_id, v_status, 'Reopened', v_uid,
          coalesce(v_reason, 'Student reported the issue persists'));
end;
$$;

-- -----------------------------------------------------------------------------
-- 7. Function permissions: nothing for anonymous visitors; logged-in users
--    may call only the workflow functions (each checks role/ownership itself).
-- -----------------------------------------------------------------------------
revoke execute on function
  public.ff_handle_new_user(),
  public.ff_set_updated_at(),
  public.ff_has_safety_keywords(text),
  public.is_admin(),
  public.submit_complaint(text, text),
  public.record_ai_classification(uuid, text, text, text, text),
  public.admin_set_classification(uuid, text, text, text),
  public.admin_assign_technician(uuid, text, text, text),
  public.admin_advance_status(uuid, text, text),
  public.student_confirm_resolution(uuid),
  public.student_reopen(uuid, text)
from public, anon, authenticated;

grant execute on function
  public.is_admin(),
  public.submit_complaint(text, text),
  public.record_ai_classification(uuid, text, text, text, text),
  public.admin_set_classification(uuid, text, text, text),
  public.admin_assign_technician(uuid, text, text, text),
  public.admin_advance_status(uuid, text, text),
  public.student_confirm_resolution(uuid),
  public.student_reopen(uuid, text)
to authenticated;

commit;
