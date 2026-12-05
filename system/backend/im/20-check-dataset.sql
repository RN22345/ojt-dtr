-- IT EL5 (IM103): checks and distribution of the lab dataset (report section 3.6, E-DATA-01).
-- Part 1: row counts. Part 2: integrity checks (each must give 0). Part 3: distribution.
\echo '== Row counts'
select 'profiles' as table_name, count(*) as row_count from public.profiles
union all select 'companies', count(*) from public.companies
union all select 'batches', count(*) from public.batches
union all select 'ojt_assignments', count(*) from public.ojt_assignments
union all select 'punches', count(*) from public.punches
union all select 'weekly_reports', count(*) from public.weekly_reports
union all select 'report_events', count(*) from public.report_events
union all select 'correction_requests', count(*) from public.correction_requests
union all select 'notifications', count(*) from public.notifications
union all select 'audit_logs', count(*) from public.audit_logs
union all select 'TOTAL', (select count(*) from public.profiles) + (select count(*) from public.companies)
  + (select count(*) from public.batches) + (select count(*) from public.ojt_assignments)
  + (select count(*) from public.punches) + (select count(*) from public.weekly_reports)
  + (select count(*) from public.report_events) + (select count(*) from public.correction_requests)
  + (select count(*) from public.notifications) + (select count(*) from public.audit_logs);

\echo '== Integrity checks (each value must be 0)'
select 'punch with no profile' as check_name, count(*) as violations from public.punches p
  where not exists (select 1 from public.profiles x where x.id = p.ojt_id)
union all select 'assignment with a bad key', count(*) from public.ojt_assignments a
  where not exists (select 1 from public.companies c where c.id = a.company_id)
     or not exists (select 1 from public.batches b where b.id = a.batch_id)
     or not exists (select 1 from public.profiles f where f.id = a.facilitator_id and f.role = 'facilitator')
union all select 'OJT with two active assignments', count(*) from (
  select ojt_id from public.ojt_assignments where active group by ojt_id having count(*) > 1) x
union all select 'report week does not start on Monday', count(*) from public.weekly_reports
  where extract(isodow from week_start) <> 1
union all select 'report event with no report', count(*) from public.report_events e
  where not exists (select 1 from public.weekly_reports r where r.id = e.report_id)
union all select 'correction punch with a bad link', count(*) from public.punches p
  where p.correction_id is not null and not exists (select 1 from public.correction_requests c where c.id = p.correction_id)
union all select 'time-out before its time-in', count(*) from (
  select type, device_time, lag(type) over w pt, lag(device_time) over w ptime
  from public.punches window w as (partition by ojt_id order by device_time, id)) x
  where type = 'out' and pt = 'in' and device_time <= ptime;

\echo '== Distribution'
select 'distinct OJTs with punches' as measure, count(distinct ojt_id)::text as value from public.punches
union all select 'distinct punch dates', count(distinct (device_time at time zone 'Asia/Manila')::date)::text from public.punches
union all select 'first punch date', min((device_time at time zone 'Asia/Manila')::date)::text from public.punches
union all select 'last punch date', max((device_time at time zone 'Asia/Manila')::date)::text from public.punches
union all select 'punches per OJT (median)', percentile_cont(0.5) within group (order by n)::text
  from (select count(*) n from public.punches group by ojt_id) x
union all select 'time-in hour 07 / 08 / 09+ (%)', (
  select string_agg(pct::text, ' / ' order by h) from (
    select h, round(100.0 * c / sum(c) over (), 1) pct from (
      select least(greatest(extract(hour from device_time at time zone 'Asia/Manila')::int, 7), 9) h, count(*) c
      from public.punches where type = 'in' and correction_id is null group by 1) y) z)
union all select 'doubtful-time punches (%)', round(100.0 * avg(doubtful_time::int), 2)::text from public.punches
union all select 'companies that need a photo', count(*) filter (where photo_required)::text from public.companies;

select status, count(*) as reports, round(100.0 * count(*) / sum(count(*)) over (), 1) as pct
from public.weekly_reports group by status order by 2 desc;

select status, kind, count(*) from public.correction_requests group by 1, 2 order by 1, 2;

select c.name as company, count(*) as ojts from public.ojt_assignments a join public.companies c on c.id = a.company_id
group by 1 order by 2 desc limit 5;
