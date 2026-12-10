-- =============================================================================
-- FixFlow migration 001: add "power failure" and "no power" to the safety keywords
-- -----------------------------------------------------------------------------
-- Why: the spec's priority rules treat complete power failure as Urgent, but the
-- independent safety check did not recognise it, so a power-failure complaint
-- was not flagged when the AI was unavailable (found in the T4 live evaluation).
--
-- Run once in: Supabase Dashboard -> SQL Editor -> New query -> paste -> Run.
-- Effect: replaces ONE function. No tables, data or permissions change.
-- Existing complaints keep their current safety flag; new ones use the new list.
-- (Fresh installs get the same function from setup.sql.)
-- =============================================================================

create or replace function public.ff_has_safety_keywords(p_text text) returns boolean
language sql immutable set search_path = '' as $$
  select coalesce(p_text, '') ~* (
    '\m(fires?|sparks?|sparking|electrocution|electrocuted|flood|floods|flooding|flooded'
    || '|gas\s+leak(s|ing)?|smoke|smoking|burning|burnt|short\s+circuit(s|ed)?'
    || '|electric\s+shock(s)?|collapsed?|collapsing|emergency'
    || '|power\s+failures?|no\s+power)\M'
  )
$$;

-- Check (expect: true, true, false)
select public.ff_has_safety_keywords('Complete power failure on our floor')  as power_failure,
       public.ff_has_safety_keywords('There is no power in my room')        as no_power,
       public.ff_has_safety_keywords('My laptop charger has low power')     as unrelated;
