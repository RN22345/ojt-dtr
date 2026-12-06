-- IT EL5 (IM103) operational dataset for the performance, warehouse, and BI experiments.
-- Run it only on the lab database `im_lab` (a copy of the LogBound schema). Do not run it on dev or prod.
-- The data is synthetic. The names are made from lists. No real person is in the data.
-- The seed value makes the same data each time (setseed).
--
-- Size (approximate): 1 admin, 25 facilitators, 450 OJTs, 30 companies, 3 batches,
-- about 50,000 punches, 6,000 weekly reports, 10,000 report events, 800 correction requests,
-- 9,000 notifications, 11,000 audit entries.
--
-- The load turns off the triggers (session_replication_role = replica), because the triggers need a
-- signed-in user. 20-check-dataset.sql checks the foreign keys and the business rules after the load.

set session_replication_role = replica;
select setseed(0.20261205);

truncate public.audit_logs, public.notifications, public.report_events, public.attachments,
  public.correction_requests, public.punches, public.weekly_reports, public.ojt_assignments,
  public.devices, public.processed_ops, public.batches, public.companies, public.profiles cascade;
delete from auth.users;

create temporary table first_names(n text);
insert into first_names values ('Aaron'),('Bea'),('Carlo'),('Dana'),('Elijah'),('Faith'),('Gab'),('Hannah'),
  ('Ivan'),('Jasmine'),('Kyle'),('Lara'),('Miguel'),('Nina'),('Paolo'),('Queenie'),('Rafael'),('Sofia'),
  ('Tristan'),('Uma'),('Vince'),('Wena'),('Xander'),('Yna'),('Zach'),('Andrea'),('Bryan'),('Camille'),
  ('Darren'),('Erika');
create temporary table last_names(n text);
insert into last_names values ('Santos'),('Reyes'),('Cruz'),('Bautista'),('Garcia'),('Mendoza'),('Torres'),
  ('Flores'),('Villanueva'),('Ramos'),('Aquino'),('Castillo'),('Rivera'),('Dela Cruz'),('Navarro'),
  ('Salazar'),('Mercado'),('Aguilar'),('Pascual'),('Domingo');

-- Users. Admin = 1, facilitators = 25, OJTs = 450.
create temporary table gen_users as
select gen_random_uuid() as id, 'admin' as role, 0 as k
union all select gen_random_uuid(), 'facilitator', g from generate_series(1, 25) g
union all select gen_random_uuid(), 'ojt', g from generate_series(1, 450) g;

insert into auth.users (instance_id, id, aud, role, email, created_at, updated_at)
select '00000000-0000-0000-0000-000000000000', id, 'authenticated', 'authenticated',
       role || k || '@lab.test', timestamptz '2026-05-20 09:00+08', timestamptz '2026-05-20 09:00+08'
from gen_users;

insert into public.profiles (id, role, full_name, contact_no, status, created_at, updated_at)
select u.id, u.role,
       case when u.role = 'admin' then 'Lab Admin'
            else (select n from first_names offset ((u.k * 7 + length(u.role)) % 30) limit 1) || ' ' ||
                 (select n from last_names offset ((u.k * 13) % 20) limit 1) || ' ' || u.k end,
       '09' || lpad((floor(random() * 1e9))::bigint::text, 9, '0'),
       case when u.role = 'ojt' and random() < 0.02 then 'inactive' else 'active' end,
       timestamptz '2026-05-20 09:00+08', timestamptz '2026-05-20 09:00+08'
from gen_users u;

-- Companies: 30. About 30% need a photo, about 20% need a location.
insert into public.companies (name, address, photo_required, location_required, created_at, updated_at)
select 'Host Company ' || lpad(g::text, 2, '0'),
       (array['Valenzuela','Caloocan','Quezon City','Malabon','Manila','Makati'])[1 + g % 6] || ' City',
       random() < 0.3, random() < 0.2, timestamptz '2026-05-20 09:00+08', timestamptz '2026-05-20 09:00+08'
from generate_series(1, 30) g;

-- Batches: 3, with different dates and required hours.
insert into public.batches (name, start_date, end_date, required_hours, created_at, updated_at) values
  ('2026 Summer A', '2026-06-01', '2026-08-14', 300, timestamptz '2026-05-20 09:00+08', timestamptz '2026-05-20 09:00+08'),
  ('2026 Midyear B', '2026-07-06', '2026-10-30', 486, timestamptz '2026-05-20 09:00+08', timestamptz '2026-05-20 09:00+08'),
  ('2026 First Sem C', '2026-08-17', '2026-12-18', 600, timestamptz '2026-05-20 09:00+08', timestamptz '2026-05-20 09:00+08');

-- Assignments: each OJT has one active assignment. 150 OJTs in each batch.
-- Company size is skewed (some companies take more OJTs), so the BI visuals have real differences.
create temporary table gen_asg as
select o.id as ojt_id, o.k,
       (select id from gen_users where role = 'facilitator' and k = 1 + (o.k % 25)) as facilitator_id,
       (select id from public.companies order by name
          offset (floor(power(random(), 1.6) * 30) + 0 * o.k)::int limit 1) as company_id,  -- o.k makes it run for each row
       (select id from public.batches order by start_date offset ((o.k - 1) / 150) limit 1) as batch_id,
       -- Behaviour profile: 0 = regular, 1 = often late, 2 = often absent.
       case when random() < 0.15 then 1 when random() < 0.10 then 2 else 0 end as profile
from gen_users o where o.role = 'ojt';

insert into public.ojt_assignments (ojt_id, facilitator_id, company_id, batch_id, active, created_at, updated_at)
select ojt_id, facilitator_id, company_id, batch_id, true, timestamptz '2026-05-25 09:00+08', timestamptz '2026-05-25 09:00+08'
from gen_asg;

-- Punches. One work day = one time-in and (usually) one time-out, Monday to Friday, in the batch dates,
-- up to the data cut-off date 2026-12-04. Times are Asia/Manila (+08).
-- Effects that make the analysis meaningful (all synthetic):
--   company: some sites are far (later time-in) or loose (more absences);
--   weekday: more late time-ins on Monday, more absences on Friday;
--   holidays: no work on Philippine regular holidays in the period.
create temporary table gen_co as
select id as company_id, greatest(random_normal(0, 7), -5) as late_off, power(random(), 3) * 0.12 as absent_add
from public.companies;
create temporary table gen_holidays(day date);
insert into gen_holidays values ('2026-06-12'), ('2026-08-21'), ('2026-08-31'), ('2026-11-30');

create temporary table gen_days as
select a.ojt_id, a.profile, a.company_id, d::date as day
from gen_asg a
join gen_co co using (company_id)
join public.batches b on b.id = a.batch_id
cross join lateral generate_series(b.start_date, least(b.end_date, date '2026-12-04'), interval '1 day') d
where extract(isodow from d) between 1 and 5
  and d::date not in (select day from gen_holidays)
  -- The term with d keeps this random test for each day (else the planner runs it once for each OJT).
  and random() + 0 * extract(day from d) > case a.profile when 2 then 0.20 else 0.04 end + co.absent_add
      + case when extract(isodow from d) = 5 then 0.03 else 0 end;

create temporary table gen_sessions as
select gen_random_uuid() as in_id, gen_random_uuid() as out_id, g.ojt_id, g.day, g.company_id,
       (g.day::timestamp + time '08:00'
         + make_interval(mins => round(random_normal(case g.profile when 1 then 20 else -8 end + co.late_off
             + case when extract(isodow from g.day) = 1 then 6 else 0 end, 10))::int))
         at time zone 'Asia/Manila' as t_in,
       round(random_normal(510, 25))::int as minutes,
       random() < 0.02 as missing_out,
       random() < 0.015 as doubtful
from gen_days g join gen_co co using (company_id);

-- The rows go in the order of the device time, as a real server receives them (this matters for BRIN, 70-brin.sql).
insert into public.punches (id, ojt_id, type, device_time, time_zone, clock_offset_s, server_received_at,
  lat, lng, accuracy_m, device_id, doubtful_time, approved, created_at, updated_at)
select * from (
select s.in_id, s.ojt_id, 'in', s.t_in, 'Asia/Manila', case when s.doubtful then 7200 else 0 end,
       s.t_in + make_interval(secs => 2 + floor(random() * 600)::int),
       14.70 + random() * 0.05, 120.96 + random() * 0.05, 5 + random() * 30,
       'dev-' || left(s.ojt_id::text, 8), s.doubtful, s.day < date '2026-11-23',
       s.t_in, s.t_in
from gen_sessions s
union all
select s.out_id, s.ojt_id, 'out', s.t_in + make_interval(mins => s.minutes), 'Asia/Manila', 0,
       s.t_in + make_interval(mins => s.minutes) + make_interval(secs => 2 + floor(random() * 900)::int),
       14.70 + random() * 0.05, 120.96 + random() * 0.05, 5 + random() * 30,
       'dev-' || left(s.ojt_id::text, 8), false, s.day < date '2026-11-23',
       s.t_in + make_interval(mins => s.minutes), s.t_in + make_interval(mins => s.minutes)
from gen_sessions s where not s.missing_out
) x order by 4;

-- Weekly reports: one for each full week in the batch dates up to the cut-off.
create temporary table gen_reports as
select gen_random_uuid() as id, a.ojt_id, a.facilitator_id, a.profile, w::date as week_start,
       random() as r1, random() as r2
from gen_asg a
join public.batches b on b.id = a.batch_id
cross join lateral generate_series(
  b.start_date + ((8 - extract(isodow from b.start_date)::int) % 7),
  least(b.end_date, date '2026-12-04') - 6, interval '7 days') w;

-- Status: a late or absent OJT has more missing and returned reports.
alter table gen_reports add column status text, add column submitted_at timestamptz, add column decided_at timestamptz;
update gen_reports set status = case
    when r1 < case profile when 0 then 0.03 else 0.12 end then 'missing'
    when week_start >= date '2026-11-23' and r2 < 0.6 then 'submitted'
    when r1 < case profile when 0 then 0.07 else 0.22 end then 'draft'
    when r1 < case profile when 0 then 0.13 else 0.32 end then 'returned'
    else 'approved' end,
  submitted_at = ((week_start + 5)::timestamp + time '18:00'
     + make_interval(hours => floor(power(random(), case profile when 1 then 0.6 else 2.5 end) * 96)::int))
     at time zone 'Asia/Manila';
-- Facilitator effect: each facilitator has a review speed (some review in a day, some take four days).
create temporary table gen_fac as select id as facilitator_id, 0.4 + power(random(), 2) * 2.2 as slow
from gen_users where role = 'facilitator';
update gen_reports r set decided_at = submitted_at
  + make_interval(mins => round((4 + random() * 40) * f.slow * 60)::int)
from gen_fac f where f.facilitator_id = r.facilitator_id and r.status in ('approved', 'returned');
delete from gen_reports where status = 'missing';

insert into public.weekly_reports (id, ojt_id, week_start, tasks_done, skills_learned, problems, next_plans,
  status, version, created_at, updated_at)
select id, ojt_id, week_start,
       'Tasks of the week of ' || week_start, 'Skills of the week', case when r2 < 0.3 then 'Slow network at the site' else '' end,
       'Plans for the next week', status, case status when 'draft' then 1 when 'submitted' then 2 else 3 end,
       (week_start + 4)::timestamp at time zone 'Asia/Manila',
       coalesce(decided_at, submitted_at)
from gen_reports;

insert into public.report_events (report_id, actor_id, action, device_id, created_at, updated_at)
select id, ojt_id, 'submit', 'dev-' || left(ojt_id::text, 8), submitted_at, submitted_at
from gen_reports where status in ('submitted', 'approved', 'returned');
insert into public.report_events (report_id, actor_id, action, device_id, remark, created_at, updated_at)
select id, facilitator_id, case status when 'approved' then 'approve' else 'return' end,
       'dev-' || left(facilitator_id::text, 8),
       case status when 'returned' then 'Add more detail to the tasks.' end, decided_at, decided_at
from gen_reports where status in ('approved', 'returned');

-- Correction requests: about 1.5% of the sessions.
create temporary table gen_cor as
select gen_random_uuid() as id, s.ojt_id, s.in_id, s.t_in, s.missing_out, s.minutes, a.facilitator_id, random() as r
from gen_sessions s join gen_asg a using (ojt_id)
where random() < 0.015 or (s.missing_out and random() < 0.6);

insert into public.correction_requests (id, ojt_id, punch_id, kind, punch_type, requested_time, reason, status,
  decided_by, decided_device_id, decided_at, remark, created_at, updated_at)
select c.id, c.ojt_id,
       case when c.missing_out then null else c.in_id end,
       case when c.missing_out then 'add' else 'change' end,
       case when c.missing_out then 'out' end,
       case when c.missing_out then c.t_in + make_interval(mins => c.minutes) else c.t_in - interval '10 minutes' end,
       case when c.missing_out then 'I forgot to record the time-out.' else 'The app opened late. I arrived earlier.' end,
       case when c.r < 0.75 then 'approved' when c.r < 0.9 then 'rejected' else 'pending' end,
       case when c.r < 0.9 then c.facilitator_id end,
       case when c.r < 0.9 then 'dev-' || left(c.facilitator_id::text, 8) end,
       case when c.r < 0.9 then c.t_in + interval '30 hours' end,
       case when c.r >= 0.75 and c.r < 0.9 then 'No proof of the time.' end,
       c.t_in + interval '20 hours', c.t_in + interval '30 hours'
from gen_cor c;

-- An approved correction makes a new punch (FR-COR-03).
insert into public.punches (ojt_id, type, device_time, time_zone, server_received_at, device_id,
  corrects_punch_id, correction_id, approved, created_at, updated_at)
select cr.ojt_id, coalesce(cr.punch_type, 'in'), cr.requested_time, 'Asia/Manila', cr.decided_at,
       cr.decided_device_id, cr.punch_id, cr.id, true, cr.decided_at, cr.decided_at
from public.correction_requests cr where cr.status = 'approved';

-- Notifications for each decision (report and correction).
insert into public.notifications (user_id, type, title, body, read, created_at, updated_at)
select r.ojt_id, 'report_' || r.status, 'Weekly report ' || r.status, 'Week of ' || r.week_start,
       random() < 0.8, r.decided_at, r.decided_at
from gen_reports r where r.status in ('approved', 'returned')
union all
select cr.ojt_id, 'correction_' || cr.status, 'Correction ' || cr.status, '', random() < 0.7, cr.decided_at, cr.decided_at
from public.correction_requests cr where cr.status in ('approved', 'rejected');

-- Audit entries (FR-AUD-01): user creation, assignments, report decisions, correction decisions.
insert into public.audit_logs (actor_id, action, entity, entity_id, after_data, created_at)
select (select id from gen_users where role = 'admin'), 'insert', 'profiles', id, jsonb_build_object('role', role),
       timestamptz '2026-05-20 09:00+08' from gen_users where role <> 'admin'
union all
select (select id from gen_users where role = 'admin'), 'insert', 'ojt_assignments', a.id,
       jsonb_build_object('ojt_id', a.ojt_id, 'company_id', a.company_id), a.created_at
from public.ojt_assignments a
union all
select r.facilitator_id, 'update', 'weekly_reports', r.id, jsonb_build_object('status', r.status), r.decided_at
from gen_reports r where r.status in ('approved', 'returned')
union all
select cr.decided_by, 'update', 'correction_requests', cr.id, jsonb_build_object('status', cr.status), cr.decided_at
from public.correction_requests cr where cr.decided_by is not null;

set session_replication_role = origin;
analyze;
