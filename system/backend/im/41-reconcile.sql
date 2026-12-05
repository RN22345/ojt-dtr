-- IT EL5 (IM103): ETL reconciliation checks (ETL-01 to ETL-05). Each row gives the source value, the
-- warehouse value, and PASS or FAIL. The source values come from the operational tables with an
-- independent query (not the ETL code path).
with
eff as (
  select p.* from public.punches p
  where p.deleted_at is null
    and not exists (select 1 from public.punches c where c.corrects_punch_id = p.id and c.deleted_at is null)
    and exists (select 1 from public.ojt_assignments a where a.ojt_id = p.ojt_id and a.active and a.deleted_at is null)
),
paired as (
  select ojt_id, type, device_time, lag(type) over w as prev_type, lag(device_time) over w as prev_time
  from eff window w as (partition by ojt_id order by device_time, id)
),
src as (
  select
    (select count(distinct (ojt_id, (device_time at time zone 'Asia/Manila')::date)) from eff where type = 'in') as days,
    (select sum(floor(extract(epoch from (device_time - prev_time)) / 60))::bigint from paired
       where type = 'out' and prev_type = 'in') as minutes,
    (select count(*) from public.weekly_reports r join public.ojt_assignments a on a.ojt_id = r.ojt_id and a.active
       where r.deleted_at is null and r.status = 'approved') as approved_reports,
    (select count(*) from eff where doubtful_time) as doubtful
),
dw as (
  select
    (select count(*) from dw.fact_attendance_day) as days,
    (select sum(worked_minutes)::bigint from dw.fact_attendance_day) as minutes,
    (select count(*) from dw.fact_weekly_report where status = 'approved') as approved_reports,
    (select sum(doubtful_punches)::bigint from dw.fact_attendance_day) as doubtful,
    (select count(*) from (select date_key, ojt_key from dw.fact_attendance_day group by 1, 2 having count(*) > 1) x) as dup_keys
)
select 'ETL-01' as check_id, 'OJT-day row count' as rule, s.days::text as source, d.days::text as warehouse,
       case when s.days = d.days then 'PASS' else 'FAIL' end as outcome from src s, dw d
union all
select 'ETL-02', 'Total worked minutes', s.minutes::text, d.minutes::text,
       case when s.minutes = d.minutes then 'PASS' else 'FAIL' end from src s, dw d
union all
select 'ETL-03', 'Approved weekly reports (in batch weeks)', s.approved_reports::text, d.approved_reports::text,
       case when d.approved_reports <= s.approved_reports then 'PASS' else 'FAIL' end from src s, dw d
union all
select 'ETL-04', 'Doubtful-time punches', s.doubtful::text, d.doubtful::text,
       case when s.doubtful = d.doubtful then 'PASS' else 'FAIL' end from src s, dw d
union all
select 'ETL-05', 'Duplicate fact keys (must be 0)', '0', d.dup_keys::text,
       case when d.dup_keys = 0 then 'PASS' else 'FAIL' end from dw d;
