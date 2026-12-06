-- IT EL5 (IM103): LogBound data warehouse (star schema) and ETL.
-- Run it on the lab database `im_lab`. It makes the schema `dw` and the function dw.run_etl().
-- Grain:
--   dw.fact_attendance_day : one row for each OJT and each Manila calendar day with at least one time-in.
--   dw.fact_weekly_report  : one row for each OJT and each full past week of its batch (a missing report is a row).
-- Dimensions: dim_date, dim_ojt, dim_company, dim_batch, dim_facilitator (SCD type 1: the ETL overwrites).
-- The hours rule is the rule of admin_dashboard() and hours.ts: only effective punches count, and each
-- time-out that directly follows a time-in gives one work session (whole minutes).

drop schema if exists dw cascade;
create schema dw;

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
  open_sessions int not null check (open_sessions >= 0),  -- time-in with no time-out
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
  submitted_late boolean,                   -- first submit after Monday 00:00 of the next week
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
  status text not null
);

create table dw.etl_rejects (
  run_id bigint not null references dw.etl_runs,
  source_table text not null,
  source_id uuid not null,
  reason text not null,
  rejected_at timestamptz not null default now()
);

-- One ETL run. Incremental for attendance: it reloads only the OJT-days that have a punch changed after
-- the last good watermark. The weekly report fact is small, so it reloads in full. All steps are in one
-- transaction (the function call), so a failure leaves the warehouse as it was.
create or replace function dw.run_etl() returns bigint
language plpgsql as $$
declare
  v_run bigint;
  v_from timestamptz := coalesce((select max(watermark_to) from dw.etl_runs where status = 'ok'), '-infinity');
  v_to timestamptz := clock_timestamp();
  v_days int; v_att int; v_rep int; v_rej int;
begin
  insert into dw.etl_runs (started_at, watermark_from, watermark_to, status)
  values (clock_timestamp(), v_from, v_to, 'running') returning run_id into v_run;

  -- EXTRACT and LOAD dimensions (upsert, SCD type 1).
  insert into dw.dim_date
  select to_char(d, 'YYYYMMDD')::int, d, d - (extract(isodow from d)::int - 1), date_trunc('month', d)::date,
         to_char(d, 'Mon YYYY'), extract(isodow from d)::int, extract(isodow from d) > 5
  from (select g::date as d from generate_series(date '2026-01-01', date '2027-12-31', interval '1 day') g) x
  on conflict (date_key) do nothing;

  insert into dw.dim_ojt (ojt_id, ojt_name, status)
  select id, full_name, status from public.profiles where role = 'ojt' and deleted_at is null
  on conflict (ojt_id) do update set ojt_name = excluded.ojt_name, status = excluded.status;

  insert into dw.dim_facilitator (facilitator_id, facilitator_name)
  select id, full_name from public.profiles where role = 'facilitator' and deleted_at is null
  on conflict (facilitator_id) do update set facilitator_name = excluded.facilitator_name;

  insert into dw.dim_company (company_id, company_name, city, photo_required, location_required)
  select id, name, coalesce(nullif(address, ''), 'Unknown'), photo_required, location_required
  from public.companies where deleted_at is null
  on conflict (company_id) do update set company_name = excluded.company_name, city = excluded.city,
    photo_required = excluded.photo_required, location_required = excluded.location_required;

  insert into dw.dim_batch (batch_id, batch_name, start_date, end_date, required_hours)
  select id, name, start_date, end_date, required_hours from public.batches where deleted_at is null
  on conflict (batch_id) do update set batch_name = excluded.batch_name, start_date = excluded.start_date,
    end_date = excluded.end_date, required_hours = excluded.required_hours;

  -- EXTRACT: the OJT-days to reload (watermark on server_received_at and updated_at).
  create temporary table etl_days on commit drop as
  select distinct p.ojt_id, (p.device_time at time zone 'Asia/Manila')::date as day
  from public.punches p
  where greatest(p.server_received_at, p.updated_at) > v_from;
  get diagnostics v_days = row_count;

  -- TRANSFORM: effective punches of those OJTs, paired into sessions.
  create temporary table etl_eff on commit drop as
  select p.id, p.ojt_id, p.type, p.device_time, p.doubtful_time, p.corrects_punch_id is not null as is_correction,
         (p.device_time at time zone 'Asia/Manila')::date as day
  from public.punches p
  where p.deleted_at is null
    and p.ojt_id in (select ojt_id from etl_days)
    and not exists (select 1 from public.punches c where c.corrects_punch_id = p.id and c.deleted_at is null);

  create temporary table etl_pairs on commit drop as
  select e.*, lead(e.type) over w as next_type, lead(e.device_time) over w as next_time
  from etl_eff e window w as (partition by e.ojt_id order by e.device_time, e.id);

  -- Error handling: a day of an OJT with no active assignment cannot get its keys. Quarantine it.
  insert into dw.etl_rejects (run_id, source_table, source_id, reason)
  select v_run, 'punches', p.id, 'no active assignment for the OJT'
  from etl_pairs p join etl_days d on d.ojt_id = p.ojt_id and d.day = p.day
  where not exists (select 1 from public.ojt_assignments a where a.ojt_id = p.ojt_id and a.active and a.deleted_at is null);
  get diagnostics v_rej = row_count;

  -- LOAD attendance: delete the reloaded days, then insert them again (idempotent).
  delete from dw.fact_attendance_day f
  using etl_days d, dw.dim_ojt o
  where o.ojt_id = d.ojt_id and f.ojt_key = o.ojt_key and f.date_key = to_char(d.day, 'YYYYMMDD')::int;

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
  from etl_pairs p
  join etl_days d on d.ojt_id = p.ojt_id and d.day = p.day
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
  truncate dw.fact_weekly_report;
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
