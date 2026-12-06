-- S5: admin analytics (FR-MON-05, D-83). API contract, section 5.
--
-- The data warehouse of the IT EL5 lab (system/backend/im/40-warehouse.sql) now lives in the app database,
-- in the schema `dw`. Only an admin can use it, and only through the two RPCs at the end of this file.
-- The schema `dw` is not in the Data API schemas, and the roles anon and authenticated get no grant on it.
--
-- Grain:
--   dw.fact_attendance_day : one row for each OJT and each Manila calendar day with at least one time-in.
--   dw.fact_weekly_report  : one row for each OJT and each full past week of its batch (a missing report is a row).
-- Dimensions: dim_date, dim_ojt, dim_company, dim_batch, dim_facilitator (SCD type 1: the ETL overwrites).
-- The hours rule is the rule of admin_dashboard() and hours.ts: only effective punches count, and each
-- time-out that directly follows a time-in gives one work session (whole minutes). The session counts on
-- the day of its time-in. The company, batch, and facilitator keys come from the active assignment.

create schema if not exists dw;
revoke all on schema dw from public, anon, authenticated;

create table dw.dim_date (
  date_key int primary key,                 -- yyyymmdd
  full_date date not null unique,
  week_start date not null,                 -- Monday of the ISO week
  month_start date not null,
  month_name text not null,
  iso_dow int not null check (iso_dow between 1 and 7),
  is_weekend boolean not null
);

create table dw.dim_ojt (
  ojt_key serial primary key,
  ojt_id uuid not null unique,
  ojt_name text not null,
  status text not null
);

create table dw.dim_company (
  company_key serial primary key,
  company_id uuid not null unique,
  company_name text not null,
  city text not null,
  photo_required boolean not null,
  location_required boolean not null
);

create table dw.dim_batch (
  batch_key serial primary key,
  batch_id uuid not null unique,
  batch_name text not null,
  start_date date not null,
  end_date date not null,
  required_hours int not null
);

create table dw.dim_facilitator (
  facilitator_key serial primary key,
  facilitator_id uuid not null unique,
  facilitator_name text not null
);

create table dw.fact_attendance_day (
  date_key int not null references dw.dim_date,
  ojt_key int not null references dw.dim_ojt,
  company_key int not null references dw.dim_company,
  batch_key int not null references dw.dim_batch,
  facilitator_key int not null references dw.dim_facilitator,
  sessions int not null check (sessions >= 0),
  worked_minutes int not null check (worked_minutes >= 0),
  first_in_minute int not null check (first_in_minute between 0 and 1439),  -- minutes after 00:00 Manila
  is_late boolean not null,                 -- first time-in after 08:15
  open_sessions int not null check (open_sessions >= 0),  -- time-in with no time-out after it
  doubtful_punches int not null check (doubtful_punches >= 0),
  corrected_punches int not null check (corrected_punches >= 0),
  primary key (date_key, ojt_key)
);
create index on dw.fact_attendance_day (ojt_key);
create index on dw.fact_attendance_day (company_key);
create index on dw.fact_attendance_day (batch_key);

create table dw.fact_weekly_report (
  week_date_key int not null references dw.dim_date,
  ojt_key int not null references dw.dim_ojt,
  company_key int not null references dw.dim_company,
  batch_key int not null references dw.dim_batch,
  facilitator_key int not null references dw.dim_facilitator,
  status text not null check (status in ('missing', 'draft', 'submitted', 'approved', 'returned')),
  submitted_late boolean,                   -- first submit at or after Monday 00:00 of the next week
  hours_to_decision numeric(8, 2),          -- first submit to the last approve or return
  return_count int not null default 0,
  primary key (week_date_key, ojt_key)
);

create table dw.etl_runs (
  run_id bigint generated always as identity primary key,
  started_at timestamptz not null,
  ended_at timestamptz,
  watermark_from timestamptz not null,
  watermark_to timestamptz not null,
  days_reloaded int,
  attendance_rows int,
  report_rows int,
  rejected_rows int,
  status text not null,
  trigger text not null default 'admin' check (trigger in ('admin', 'schedule'))
);

create table dw.etl_rejects (
  run_id bigint not null references dw.etl_runs,
  source_table text not null,
  source_id uuid not null,
  reason text not null,
  rejected_at timestamptz not null default now()
);

revoke all on all tables in schema dw from public, anon, authenticated;
revoke all on all sequences in schema dw from public, anon, authenticated;

-- One ETL run. Attendance is incremental: the run reloads all days of each OJT that has a punch or an
-- assignment changed after the last good watermark. The full OJT reload keeps the result correct when a
-- session crosses midnight or a correction moves a punch to another day. The weekly report fact is small,
-- so it reloads in full. All steps are in one transaction (the function call), so a failure leaves the
-- warehouse as it was. An advisory lock stops two runs at the same time (admin and schedule).
create or replace function dw.run_etl(p_trigger text default 'admin')
returns bigint
language plpgsql security definer set search_path = '' as $$
declare
  v_run bigint;
  v_from timestamptz;
  v_to timestamptz;
  v_days int; v_att int; v_rep int; v_rej int;
begin
  perform pg_advisory_xact_lock(hashtext('dw.run_etl'));
  v_from := coalesce((select max(r.watermark_to) from dw.etl_runs r where r.status = 'ok'), '-infinity');
  -- A punch row gets now(), the start time of its transaction. A transaction that has not committed yet is
  -- not visible to this run. Thus the new watermark is not after the start of the oldest other transaction
  -- that writes, and the next run reads its rows (">=" below). If the view hides that start, use the clock.
  v_to := least(clock_timestamp(), coalesce(
    (select min(s.xact_start) from pg_catalog.pg_stat_activity s
     where s.backend_xid is not null and s.pid <> pg_catalog.pg_backend_pid()), 'infinity'));

  insert into dw.etl_runs (started_at, watermark_from, watermark_to, status, trigger)
  values (clock_timestamp(), v_from, v_to, 'running', p_trigger) returning run_id into v_run;

  -- EXTRACT and LOAD dimensions (upsert, SCD type 1). A soft-deleted row stays, because admin_dashboard()
  -- also counts an active assignment that refers to it.
  insert into dw.dim_ojt (ojt_id, ojt_name, status)
  select id, full_name, status from public.profiles where role = 'ojt'
  on conflict (ojt_id) do update set ojt_name = excluded.ojt_name, status = excluded.status;

  insert into dw.dim_facilitator (facilitator_id, facilitator_name)
  select id, full_name from public.profiles where role = 'facilitator'
  on conflict (facilitator_id) do update set facilitator_name = excluded.facilitator_name;

  insert into dw.dim_company (company_id, company_name, city, photo_required, location_required)
  select id, name, coalesce(nullif(address, ''), 'Unknown'), photo_required, location_required
  from public.companies
  on conflict (company_id) do update set company_name = excluded.company_name, city = excluded.city,
    photo_required = excluded.photo_required, location_required = excluded.location_required;

  insert into dw.dim_batch (batch_id, batch_name, start_date, end_date, required_hours)
  select id, name, start_date, end_date, required_hours from public.batches
  on conflict (batch_id) do update set batch_name = excluded.batch_name, start_date = excluded.start_date,
    end_date = excluded.end_date, required_hours = excluded.required_hours;

  -- EXTRACT: the OJTs to reload (watermark on the punch and assignment change times).
  if to_regclass('pg_temp.etl_ojts') is not null then
    drop table pg_temp.etl_ojts, pg_temp.etl_pairs;
  end if;
  create temporary table etl_ojts on commit drop as
  select p.ojt_id from public.punches p
  where greatest(p.server_received_at, p.updated_at) >= v_from
  union
  select a.ojt_id from public.ojt_assignments a where a.updated_at >= v_from;

  select count(distinct (p.ojt_id, (p.device_time at time zone 'Asia/Manila')::date)) into v_days
  from public.punches p where p.ojt_id in (select ojt_id from pg_temp.etl_ojts);

  -- TRANSFORM: effective punches of those OJTs, paired into sessions over all days of the OJT.
  create temporary table etl_pairs on commit drop as
  select e.*, lead(e.type) over w as next_type, lead(e.device_time) over w as next_time
  from (
    select p.id, p.ojt_id, p.type, p.device_time, p.doubtful_time, p.corrects_punch_id is not null as is_correction,
           (p.device_time at time zone 'Asia/Manila')::date as day
    from public.punches p
    where p.deleted_at is null
      and p.ojt_id in (select ojt_id from pg_temp.etl_ojts)
      and not exists (select 1 from public.punches c where c.corrects_punch_id = p.id and c.deleted_at is null)
  ) e
  window w as (partition by e.ojt_id order by e.device_time, e.id);

  -- Error handling: an OJT with no active assignment has no company, batch, or facilitator key.
  -- Its punches go to quarantine with the reason.
  insert into dw.etl_rejects (run_id, source_table, source_id, reason)
  select v_run, 'punches', p.id, 'no active assignment for the OJT'
  from pg_temp.etl_pairs p
  where not exists (select 1 from public.ojt_assignments a
                    where a.ojt_id = p.ojt_id and a.active and a.deleted_at is null);
  get diagnostics v_rej = row_count;

  -- LOAD dim_date: only the days that the facts use.
  insert into dw.dim_date
  select to_char(d, 'YYYYMMDD')::int, d, d - (extract(isodow from d)::int - 1), date_trunc('month', d)::date,
         to_char(d, 'Mon YYYY'), extract(isodow from d)::int, extract(isodow from d) > 5
  from (select distinct day as d from pg_temp.etl_pairs) x
  on conflict (date_key) do nothing;

  -- LOAD attendance: delete the rows of the reloaded OJTs, then insert them again (idempotent).
  delete from dw.fact_attendance_day f
  using dw.dim_ojt o
  where f.ojt_key = o.ojt_key and o.ojt_id in (select ojt_id from pg_temp.etl_ojts);

  insert into dw.fact_attendance_day
  select to_char(p.day, 'YYYYMMDD')::int, o.ojt_key, c.company_key, b.batch_key, f.facilitator_key,
         count(*) filter (where p.type = 'in' and p.next_type = 'out'),
         coalesce(sum(floor(extract(epoch from (p.next_time - p.device_time)) / 60))
                  filter (where p.type = 'in' and p.next_type = 'out'), 0)::int,
         min(extract(hour from p.device_time at time zone 'Asia/Manila') * 60
             + extract(minute from p.device_time at time zone 'Asia/Manila')) filter (where p.type = 'in')::int,
         min(p.device_time at time zone 'Asia/Manila') filter (where p.type = 'in')::time > time '08:15',
         count(*) filter (where p.type = 'in' and coalesce(p.next_type, 'in') = 'in'),
         count(*) filter (where p.doubtful_time),
         count(*) filter (where p.is_correction)
  from pg_temp.etl_pairs p
  join public.ojt_assignments a on a.ojt_id = p.ojt_id and a.active and a.deleted_at is null
  join dw.dim_ojt o on o.ojt_id = p.ojt_id
  join dw.dim_company c on c.company_id = a.company_id
  join dw.dim_batch b on b.batch_id = a.batch_id
  join dw.dim_facilitator f on f.facilitator_id = a.facilitator_id
  group by p.day, o.ojt_key, c.company_key, b.batch_key, f.facilitator_key
  having count(*) filter (where p.type = 'in') > 0;
  get diagnostics v_att = row_count;

  -- LOAD weekly reports: full reload. The expected weeks are the full past weeks in the batch dates,
  -- the same rule as the late reports of admin_dashboard().
  delete from dw.fact_weekly_report where true;  -- the API sessions load pg_safeupdate

  insert into dw.dim_date
  select to_char(d, 'YYYYMMDD')::int, d, d, date_trunc('month', d)::date, to_char(d, 'Mon YYYY'), 1, false
  from (
    select distinct g::date as d
    from public.ojt_assignments a
    join public.batches bt on bt.id = a.batch_id
    cross join lateral generate_series(
      bt.start_date + ((8 - extract(isodow from bt.start_date)::int) % 7),
      least(bt.end_date, (v_to at time zone 'Asia/Manila')::date - 1) - 6, interval '7 days') g
    where a.active and a.deleted_at is null
  ) x
  on conflict (date_key) do nothing;

  insert into dw.fact_weekly_report
  select to_char(w.week_start, 'YYYYMMDD')::int, o.ojt_key, c.company_key, b.batch_key, f.facilitator_key,
         coalesce(r.status, 'missing'),
         case when ev.first_submit is not null
              then ev.first_submit >= ((w.week_start + 7)::timestamp at time zone 'Asia/Manila') end,
         round((extract(epoch from (ev.last_decision - ev.first_submit)) / 3600)::numeric, 2),
         coalesce(ev.returns, 0)
  from (
    select a.ojt_id, a.company_id, a.batch_id, a.facilitator_id, g::date as week_start
    from public.ojt_assignments a
    join public.batches bt on bt.id = a.batch_id
    cross join lateral generate_series(
      bt.start_date + ((8 - extract(isodow from bt.start_date)::int) % 7),
      least(bt.end_date, (v_to at time zone 'Asia/Manila')::date - 1) - 6, interval '7 days') g
    where a.active and a.deleted_at is null
  ) w
  left join public.weekly_reports r on r.ojt_id = w.ojt_id and r.week_start = w.week_start and r.deleted_at is null
  left join lateral (
    select min(e.created_at) filter (where e.action = 'submit') as first_submit,
           max(e.created_at) filter (where e.action in ('approve', 'return')) as last_decision,
           count(*) filter (where e.action = 'return')::int as returns
    from public.report_events e where e.report_id = r.id and e.deleted_at is null
  ) ev on true
  join dw.dim_ojt o on o.ojt_id = w.ojt_id
  join dw.dim_company c on c.company_id = w.company_id
  join dw.dim_batch b on b.batch_id = w.batch_id
  join dw.dim_facilitator f on f.facilitator_id = w.facilitator_id;
  get diagnostics v_rep = row_count;

  update dw.etl_runs set ended_at = clock_timestamp(), days_reloaded = v_days, attendance_rows = v_att,
    report_rows = v_rep, rejected_rows = v_rej, status = 'ok'
  where run_id = v_run;
  return v_run;
end $$;

revoke all on function dw.run_etl(text) from public, anon, authenticated;

-- One run row as JSON (shared by the two RPCs).
create or replace function dw.run_json(p_run bigint)
returns jsonb
language sql stable security definer set search_path = '' as $$
  select jsonb_build_object(
    'run_id', r.run_id, 'started_at', r.started_at, 'ended_at', r.ended_at, 'status', r.status,
    'trigger', r.trigger, 'days_reloaded', r.days_reloaded, 'attendance_rows', r.attendance_rows,
    'report_rows', r.report_rows, 'rejected_rows', r.rejected_rows)
  from dw.etl_runs r where r.run_id = p_run;
$$;

revoke all on function dw.run_json(bigint) from public, anon, authenticated;

-- analytics_refresh(): runs the ETL and gives the run row. Only an admin can call it.
create or replace function public.analytics_refresh()
returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  v_run bigint;
begin
  if not (select private.is_admin()) then
    raise exception 'admin only' using errcode = '42501';
  end if;
  -- Two statements: the stable run_json() must see the run row of the ETL with a new snapshot.
  v_run := dw.run_etl('admin');
  return dw.run_json(v_run);
end $$;

revoke all on function public.analytics_refresh() from public, anon;
grant execute on function public.analytics_refresh() to authenticated;

-- analytics_data(p_batch): the KPI tiles and the four visuals of the analytics page, from the warehouse.
-- p_batch null gives all batches. Only an admin can call it. Values are rounded to one decimal.
--   kpis           : OJTs with attendance, total minutes, hours, % of OJT-days with a late time-in,
--                    % of expected reports approved.
--   weekly_hours   : V01, average hours for each OJT of the batch, for each week and batch.
--   behind         : V02, % of OJTs behind schedule for each host company (top 10). The rule of
--                    admin_dashboard(): a late report, or logged minutes under 90% of the expected minutes
--                    (2,400 for each full week, maximum the required hours).
--   review_time    : V03, for each facilitator: expected reports, % missing, % submitted late,
--                    average hours from the first submit to the decision.
--   late_by_weekday: V04, % of OJT-days with a time-in after 08:15, Monday to Friday.
create or replace function public.analytics_data(p_batch uuid default null)
returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare
  v_bk int;
  v_result jsonb;
begin
  if not (select private.is_admin()) then
    raise exception 'admin only' using errcode = '42501';
  end if;
  if p_batch is not null then
    select b.batch_key into v_bk from dw.dim_batch b where b.batch_id = p_batch;
    v_bk := coalesce(v_bk, -1);  -- a batch with no warehouse data gives empty series
  end if;

  with att as (
    select f.*, d.week_start, d.iso_dow, d.is_weekend
    from dw.fact_attendance_day f join dw.dim_date d on d.date_key = f.date_key
    where v_bk is null or f.batch_key = v_bk
  ),
  rep as (
    select r.* from dw.fact_weekly_report r where v_bk is null or r.batch_key = v_bk
  ),
  -- Group first, then join: a correlated subquery for each OJT reads all fact rows again (slow).
  ojt as (
    select k.ojt_key, k.company_key, coalesce(m.minutes, 0) as minutes, coalesce(w.full_weeks, 0) as full_weeks,
           coalesce(w.late, 0) as late, b.required_hours
    from (select distinct ojt_key, company_key, batch_key from att
          union select distinct ojt_key, company_key, batch_key from rep) k
    join dw.dim_batch b on b.batch_key = k.batch_key
    left join (select a.ojt_key, sum(a.worked_minutes) as minutes from att a group by a.ojt_key) m
      on m.ojt_key = k.ojt_key
    left join (select r.ojt_key, count(*) as full_weeks,
                      count(*) filter (where r.status not in ('submitted', 'approved')) as late
               from rep r group by r.ojt_key) w on w.ojt_key = k.ojt_key
  ),
  batch_ojts as (
    select a.batch_key, count(distinct a.ojt_key) as n from att a group by a.batch_key
  )
  select jsonb_build_object(
    'last_run', (select dw.run_json(max(r.run_id)) from dw.etl_runs r where r.status = 'ok'),
    'batches', coalesce((select jsonb_agg(jsonb_build_object('id', b.batch_id, 'name', b.batch_name)
                                          order by b.start_date, b.batch_name)
                         from dw.dim_batch b), '[]'::jsonb),
    'kpis', jsonb_build_object(
      'ojts', (select count(distinct a.ojt_key) from att a),
      'total_minutes', (select coalesce(sum(a.worked_minutes), 0) from att a),
      'hours', (select round(coalesce(sum(a.worked_minutes), 0) / 60.0, 1) from att a),
      'late_day_pct', (select round(100.0 * avg(a.is_late::int), 1) from att a),
      'approved_pct', (select round(100.0 * avg((r.status = 'approved')::int), 1) from rep r)),
    'weekly_hours', coalesce((
      select jsonb_agg(jsonb_build_object('batch_id', x.batch_id, 'batch_name', x.batch_name,
                                          'week_start', x.week_start, 'avg_hours', x.avg_hours)
                       order by x.start_date, x.batch_name, x.week_start)
      from (
        select b.batch_id, b.batch_name, b.start_date, a.week_start,
               round(sum(a.worked_minutes) / 60.0 / n.n, 1) as avg_hours
        from att a join dw.dim_batch b on b.batch_key = a.batch_key
        join batch_ojts n on n.batch_key = a.batch_key
        group by b.batch_id, b.batch_name, b.start_date, a.week_start, n.n
      ) x), '[]'::jsonb),
    'behind', coalesce((
      select jsonb_agg(jsonb_build_object('company_id', x.company_id, 'company_name', x.company_name,
                                          'ojts', x.ojts, 'behind', x.behind, 'behind_pct', x.pct)
                       order by x.pct desc, x.company_name)
      from (
        select c.company_id, c.company_name, count(*) as ojts,
               count(*) filter (where o.late > 0 or o.minutes < 0.9 * least(o.full_weeks * 2400, o.required_hours * 60)) as behind,
               round(100.0 * count(*) filter (where o.late > 0
                     or o.minutes < 0.9 * least(o.full_weeks * 2400, o.required_hours * 60)) / count(*), 1) as pct
        from ojt o join dw.dim_company c on c.company_key = o.company_key
        group by c.company_id, c.company_name
        order by pct desc, c.company_name
        limit 10
      ) x), '[]'::jsonb),
    'review_time', coalesce((
      select jsonb_agg(jsonb_build_object('facilitator_id', x.facilitator_id, 'facilitator_name', x.facilitator_name,
                                          'expected', x.expected, 'missing_pct', x.missing_pct,
                                          'late_pct', x.late_pct, 'avg_hours', x.avg_hours)
                       order by x.avg_hours desc nulls last, x.facilitator_name)
      from (
        select fa.facilitator_id, fa.facilitator_name, count(*) as expected,
               round(100.0 * count(*) filter (where r.status = 'missing') / count(*), 1) as missing_pct,
               round(100.0 * count(*) filter (where r.submitted_late)
                     / nullif(count(*) filter (where r.submitted_late is not null), 0), 1) as late_pct,
               round(avg(r.hours_to_decision), 1) as avg_hours
        from rep r join dw.dim_facilitator fa on fa.facilitator_key = r.facilitator_key
        group by fa.facilitator_id, fa.facilitator_name
      ) x), '[]'::jsonb),
    'late_by_weekday', coalesce((
      select jsonb_agg(jsonb_build_object('iso_dow', x.iso_dow, 'late_pct', x.late_pct, 'days', x.days)
                       order by x.iso_dow)
      from (
        select a.iso_dow, round(100.0 * avg(a.is_late::int), 1) as late_pct, count(*) as days
        from att a where not a.is_weekend group by a.iso_dow
      ) x), '[]'::jsonb)
  ) into v_result;
  return v_result;
end $$;

revoke all on function public.analytics_data(uuid) from public, anon;
grant execute on function public.analytics_data(uuid) to authenticated;

-- Nightly run with pg_cron (Supabase Cron, on all plans): 18:00 UTC is 02:00 Asia/Manila.
-- cron.schedule() with a job name changes the job if it exists, so a second run of this file is safe.
-- A paused Free plan project does not run the job. The admin can always start a run with "Refresh data".
create extension if not exists pg_cron with schema pg_catalog;
select cron.schedule('dw-nightly-etl', '0 18 * * *', $$select dw.run_etl('schedule')$$);
