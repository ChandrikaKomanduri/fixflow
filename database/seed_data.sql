-- =============================================================================
-- FixFlow: load DEMO data (fictional, for the faculty presentation)
-- -----------------------------------------------------------------------------
-- Every record created here is fictional and labelled:
--   * complaint descriptions start with "[DEMO]" and have is_demo = true
--   * demo students use reserved example.com addresses and is_demo = true
--   * technician names are marked "(demo ...)"
--
-- Before running (see docs/demo_setup.md):
--   1. setup.sql, promote_admin.sql and migrations/001_*.sql have been run.
--   2. The three demo student accounts exist: demo.student1@example.com,
--      demo.student2@example.com and demo.student3@example.com.
--
-- Safe to re-run: it deletes ONLY demo complaints (is_demo = true) and loads
-- them again. Real or tester complaints are not touched. To wipe everything
-- before the presentation, use reset_demo_data.sql instead.
--
-- Run in: Supabase Dashboard -> SQL Editor -> New query -> paste -> Run.
-- =============================================================================

begin;

delete from public.complaints where is_demo;   -- history rows are removed with them (ON DELETE CASCADE)

-- >>> DEMO DATA (must stay identical in seed_data.sql and reset_demo_data.sql)
do $$
declare
  v_admin    uuid;
  v_found    integer;
  v_student  uuid;
  v_id       uuid;
  v_created  timestamptz;
  v_step     interval;
  v_steps    integer;
  v_final    text;
  v_at       timestamptz;
  v_by       uuid;
  v_remark   text;
  r          record;
  i          integer;
begin
  -- Guards: stop with a clear message instead of loading half the data.
  if not public.ff_has_safety_keywords('Complete power failure') then
    raise exception 'Run database/migrations/001_power_failure_safety_keywords.sql first.';
  end if;
  select id into v_admin from public.profiles where role = 'admin' order by created_at limit 1;
  if v_admin is null then
    raise exception 'No admin account found. Run database/promote_admin.sql first.';
  end if;
  select count(*) into v_found from public.profiles
   where role = 'student'
     and email in ('demo.student1@example.com', 'demo.student2@example.com', 'demo.student3@example.com');
  if v_found <> 3 then
    raise exception 'Expected 3 demo student accounts, found %. See docs/demo_setup.md.', v_found;
  end if;

  -- Label the demo accounts.
  update public.profiles p
     set is_demo = true, name = d.name, room_number = d.room
    from (values ('demo.student1@example.com', 'Demo Student One',   'A-101'),
                 ('demo.student2@example.com', 'Demo Student Two',   'B-205'),
                 ('demo.student3@example.com', 'Demo Student Three', 'C-312')) as d(email, name, room)
   where p.email = d.email;

  -- One row per complaint. "path" is the status sequence it went through;
  -- timestamps start days_ago in the past and advance step_hours per step.
  for r in
    select * from (values
      ('demo.student1@example.com', 'A-101',
       'Wardrobe door hinge is loose and the door does not close properly.',
       'Completed', 'Furniture', 'Low', 'Carpenter',
       'Furniture', 'Low', 'Carpenter', 'Suresh (demo carpenter)',
       array['Submitted','Assigned','In Progress','Awaiting Confirmation','Resolved'], 9.2, 20.0, null::text),
      ('demo.student1@example.com', 'A-101',
       'The washroom drain is very slow and water collects on the floor after every shower.',
       'Completed', 'Plumbing', 'Medium', 'Plumber',
       'Plumbing', 'Medium', 'Plumber', 'Mohan (demo plumber)',
       array['Submitted','Assigned','In Progress','Awaiting Confirmation','Resolved','Reopened'], 8.1, 30.0,
       'Drain blocked again two days after the repair.'),
      ('demo.student2@example.com', 'B-205',
       'The corridor notice board outside our block has fallen off the wall.',
       'Completed', 'Other', 'Low', 'General Maintenance',
       'Other', 'Low', 'General Maintenance', 'Kumar (demo maintenance)',
       array['Submitted','Assigned','In Progress','Awaiting Confirmation','Resolved'], 7.0, 18.0, null),
      ('demo.student2@example.com', 'B-205',
       'The mosquito mesh on the window is torn and insects are getting into the room.',
       'Completed', 'General Maintenance', 'Low', 'General Maintenance',
       'General Maintenance', 'Low', 'General Maintenance', 'Kumar (demo maintenance)',
       array['Submitted','Assigned','In Progress'], 5.5, 26.0, null),
      ('demo.student3@example.com', 'C-312',
       'Wi-Fi disconnects every few minutes in the evening, which makes online classes difficult.',
       'Completed', 'Network/Wi-Fi', 'Medium', 'IT Support',
       'Network/Wi-Fi', 'Medium', 'IT Support', 'Priya (demo IT support)',
       array['Submitted','Assigned','In Progress','Awaiting Confirmation'], 4.2, 22.0, null),
      ('demo.student3@example.com', 'C-312',
       'The study chair has a cracked leg and wobbles badly when I sit on it.',
       'Completed', 'Furniture', 'Medium', 'Carpenter',
       'Furniture', 'Medium', 'Carpenter', 'Suresh (demo carpenter)',
       array['Submitted','Assigned'], 3.0, 20.0, null),
      ('demo.student2@example.com', 'B-205',
       'No water in the bathroom taps since this morning.',
       'Completed', 'Plumbing', 'High', 'Plumber',
       'Plumbing', 'High', 'Plumber', 'Mohan (demo plumber)',
       array['Submitted','Assigned','In Progress'], 1.6, 5.0, null),
      ('demo.student1@example.com', 'A-101',
       'Sparks come from the switchboard near the study table whenever the light is switched on.',
       'Completed', 'Electrical', 'Urgent', 'Electrician',
       'Electrical', 'Urgent', 'Electrician', 'Ravi (demo electrician)',
       array['Submitted','Assigned'], 0.9, 1.5, null),
      ('demo.student1@example.com', 'A-101',
       'The ceiling fan makes a loud grinding noise and runs very slowly.',
       'Error', null, null, null,
       null, null, null, null,
       array['Submitted'], 0.35, 1.0, null),
      ('demo.student2@example.com', 'B-205',
       'Paint is peeling off the wall near the window and flakes fall on the bed.',
       'Completed', 'General Maintenance', 'Low', 'General Maintenance',
       null, null, null, null,
       array['Submitted'], 0.2, 1.0, null),
      ('demo.student3@example.com', 'C-312',
       'Complete power failure in our corridor; all lights and sockets on this side are dead.',
       'Unavailable', null, null, null,
       null, null, null, null,
       array['Submitted'], 0.08, 1.0, null)
    ) as v(email, room, description, ai_status, ai_category, ai_priority, ai_technician,
           category, priority, tech_type, tech_name, path, days_ago, step_hours, reopen_reason)
    order by days_ago desc          -- oldest first, so FF numbers follow submission order
  loop
    select id into v_student from public.profiles where email = r.email;
    v_created := now() - make_interval(secs => (r.days_ago * 86400)::double precision);
    v_step    := make_interval(secs => (r.step_hours * 3600)::double precision);
    v_steps   := array_length(r.path, 1);
    v_final   := r.path[v_steps];

    insert into public.complaints (
      student_id, room_number, description, status,
      ai_status, ai_suggested_category, ai_suggested_priority, ai_suggested_technician,
      admin_approved_category, admin_approved_priority,
      assigned_technician_name, assigned_technician_type,
      safety_flag, reopen_count, is_demo,
      created_at, updated_at, resolved_at, resolution_confirmed_by
    ) values (
      v_student, r.room, '[DEMO] ' || r.description, v_final,
      r.ai_status, r.ai_category, r.ai_priority, r.ai_technician,
      r.category, r.priority,
      r.tech_name, r.tech_type,
      public.ff_has_safety_keywords(r.description),
      (select count(*) from unnest(r.path) s where s = 'Reopened'),
      true,
      v_created, v_created + v_step * (v_steps - 1),
      case when v_final = 'Resolved' then v_created + v_step * (v_steps - 1) end,
      case when v_final = 'Resolved' then v_student end
    )
    returning id into v_id;

    for i in 1 .. v_steps loop
      v_at := v_created + v_step * (i - 1);
      v_by := case when r.path[i] in ('Submitted', 'Resolved', 'Reopened') then v_student else v_admin end;
      v_remark := case r.path[i]
        when 'Submitted'             then 'Complaint submitted'
        when 'Assigned'              then 'Technician assigned: ' || r.tech_name || ' (' || r.tech_type || ')'
        when 'In Progress'           then 'Technician visited and started work'
        when 'Awaiting Confirmation' then 'Repair completed'
        when 'Resolved'              then 'Student confirmed the issue is fixed'
        when 'Reopened'              then coalesce(r.reopen_reason, 'Student reported the issue persists')
      end;
      insert into public.complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks, created_at)
      values (v_id, case when i > 1 then r.path[i - 1] end, r.path[i], v_by, v_remark, v_at);
    end loop;
  end loop;
end
$$;
-- <<< DEMO DATA

commit;

-- Summary (expect 11 demo complaints across all six statuses)
select status, count(*) as demo_complaints
from public.complaints
where is_demo
group by status
order by min(complaint_number);
