from dsl import *

BLOCKS = []
X = BLOCKS.extend

SYNC = "version, created_at, updated_at, deleted_at, change_seq"

# (table, column, type, null, key, description)
DICT = [
    ("profiles", "id", "uuid", "No", "PK; FK auth.users(id) on delete cascade", "User ID. Same as the Auth user ID."),
    ("profiles", "role", "text", "No", "check ojt, facilitator, admin", "Role of the user."),
    ("profiles", "full_name", "text", "No", "default ''; length 200 or less", "Full name."),
    ("profiles", "contact_no", "text", "Yes", "check pattern ^[0-9+() -]{0,20}$", "Contact number (FR-PROF-02)."),
    ("profiles", "status", "text", "No", "default active; check active, inactive", "Account state."),
    ("profiles", "(sync columns)", "int, timestamptz, bigint", "No (deleted_at: Yes)", "version default 1; change_seq", SYNC),
    ("companies", "id", "uuid", "No", "PK; default gen_random_uuid()", "Company ID."),
    ("companies", "name", "text", "No", "length 1 to 200", "Company name."),
    ("companies", "address", "text", "No", "default ''; length 500 or less", "Address."),
    ("companies", "photo_required", "boolean", "No", "default false", "The punch needs a photo."),
    ("companies", "location_required", "boolean", "No", "default false", "The punch needs a location."),
    ("companies", "(sync columns)", "int, timestamptz, bigint", "No (deleted_at: Yes)", "as profiles", SYNC),
    ("batches", "id", "uuid", "No", "PK", "Batch ID."),
    ("batches", "name", "text", "No", "length 1 to 100", "Batch name."),
    ("batches", "start_date, end_date", "date", "No", "check end_date >= start_date", "Batch dates."),
    ("batches", "required_hours", "int", "No", "check 1 to 2000", "Hours that an OJT must finish."),
    ("batches", "(sync columns)", "int, timestamptz, bigint", "No (deleted_at: Yes)", "as profiles", SYNC),
    ("ojt_assignments", "id", "uuid", "No", "PK", "Assignment ID."),
    ("ojt_assignments", "ojt_id", "uuid", "No", "FK profiles(id); trigger check role = ojt", "The OJT."),
    ("ojt_assignments", "facilitator_id", "uuid", "No", "FK profiles(id); check ojt_id <> facilitator_id", "The facilitator."),
    ("ojt_assignments", "company_id, batch_id", "uuid", "No", "FK companies(id), batches(id)", "Host company and batch."),
    ("ojt_assignments", "active", "boolean", "No", "default true; unique index: one active for each OJT", "Current assignment."),
    ("ojt_assignments", "(sync columns)", "int, timestamptz, bigint", "No (deleted_at: Yes)", "as profiles", SYNC),
    ("weekly_reports", "id", "uuid", "No", "PK", "Report ID."),
    ("weekly_reports", "ojt_id", "uuid", "No", "FK profiles(id)", "Author."),
    ("weekly_reports", "week_start", "date", "No", "check Monday; unique(ojt_id, week_start)", "First day of the week."),
    ("weekly_reports", "tasks_done, skills_learned, problems, next_plans", "text", "No", "default ''; length 5000 or less", "The four report sections."),
    ("weekly_reports", "status", "text", "No", "default draft; check draft, submitted, approved, returned", "Review state."),
    ("weekly_reports", "(sync columns)", "int, timestamptz, bigint", "No (deleted_at: Yes)", "as profiles", SYNC),
    ("attachments", "id", "uuid", "No", "PK", "Attachment ID."),
    ("attachments", "owner_id", "uuid", "No", "FK profiles(id)", "Owner of the photo."),
    ("attachments", "report_id", "uuid", "Yes", "FK weekly_reports(id)", "Report link (null for a punch photo)."),
    ("attachments", "storage_key", "text", "No", "length 1 to 500", "Object name <owner>/<id>.jpg."),
    ("attachments", "size_bytes", "int", "No", "check 1 to 512000", "Size, 500 KB or less."),
    ("attachments", "(sync columns)", "int, timestamptz, bigint", "No (deleted_at: Yes)", "as profiles", SYNC),
    ("punches", "id", "uuid", "No", "PK", "Punch ID."),
    ("punches", "ojt_id", "uuid", "No", "FK profiles(id)", "The OJT."),
    ("punches", "type", "text", "No", "check in, out", "Time in or time out."),
    ("punches", "device_time, time_zone", "timestamptz, text", "No", "time_zone length 1 to 64", "Time and zone on the phone."),
    ("punches", "clock_offset_s", "int", "Yes", "None", "Clock difference to the server."),
    ("punches", "server_received_at", "timestamptz", "No", "default now()", "Server receive time."),
    ("punches", "lat, lng, accuracy_m", "double, double, real", "Yes", "range checks; accuracy >= 0", "Location and accuracy."),
    ("punches", "photo_id", "uuid", "Yes", "FK attachments(id)", "Selfie photo."),
    ("punches", "device_id", "text", "No", "length 1 to 200", "Device ID."),
    ("punches", "corrects_punch_id", "uuid", "Yes", "FK punches(id)", "Original punch of a correction punch."),
    ("punches", "correction_id", "uuid", "Yes", "FK correction_requests(id); unique where not null (S3)", "Request that made the punch."),
    ("punches", "doubtful_time, approved", "boolean", "No", "default false", "Flags."),
    ("punches", "(sync columns)", "int, timestamptz, bigint", "No (deleted_at: Yes)", "trigger protect_punch (append-only)", SYNC),
    ("correction_requests", "id", "uuid", "No", "PK", "Request ID."),
    ("correction_requests", "ojt_id", "uuid", "No", "FK profiles(id)", "Requester."),
    ("correction_requests", "punch_id", "uuid", "Yes", "FK punches(id); check (kind = change) = (punch_id not null)", "Punch to change."),
    ("correction_requests", "kind", "text", "No", "check add, change", "Add or change."),
    ("correction_requests", "punch_type", "text", "Yes", "check in, out; check (kind = add) = (punch_type not null) (S3)", "Type of an added punch."),
    ("correction_requests", "requested_time", "timestamptz", "No", "None", "New time."),
    ("correction_requests", "reason", "text", "No", "length 1 to 1000", "Reason."),
    ("correction_requests", "status", "text", "No", "default pending; check pending, approved, rejected", "Decision state."),
    ("correction_requests", "decided_by, decided_device_id, decided_at, remark", "uuid, text, timestamptz, text", "Yes", "FK profiles(id); device ID length 1 to 200 (S4); remark 1000 or less", "Decision data."),
    ("correction_requests", "(sync columns)", "int, timestamptz, bigint", "No (deleted_at: Yes)", "as profiles", SYNC),
    ("report_events", "id", "uuid", "No", "PK", "Event ID."),
    ("report_events", "report_id, actor_id", "uuid", "No", "FK weekly_reports(id), profiles(id)", "Report and actor."),
    ("report_events", "action", "text", "No", "check submit, approve, return", "Action."),
    ("report_events", "device_id, remark", "text", "Yes", "device ID length 1 to 200 (S4); remark 1000 or less", "Device and remark."),
    ("report_events", "(sync columns)", "int, timestamptz, bigint", "No (deleted_at: Yes)", "as profiles", SYNC),
    ("devices", "id", "uuid", "No", "PK", "Device record ID (not used by the app)."),
    ("devices", "user_id", "uuid", "No", "FK profiles(id) on delete cascade", "Owner."),
    ("devices", "platform, push_token", "text", "No; Yes", "check android, ios, web; token 4096 or less", "Platform and push token."),
    ("devices", "created_at, updated_at", "timestamptz", "No", "default now()", "Times."),
    ("notifications", "id", "uuid", "No", "PK", "Notification ID."),
    ("notifications", "user_id", "uuid", "No", "FK profiles(id) on delete cascade", "Receiver."),
    ("notifications", "type, title", "text", "No", "length 1 to 50; 1 to 200", "Kind and title."),
    ("notifications", "body, link", "text", "No; Yes", "body 500 or less; link 200 or less (S3)", "Text and in-app link."),
    ("notifications", "read", "boolean", "No", "default false", "Read flag."),
    ("notifications", "(sync columns)", "int, timestamptz, bigint", "No (deleted_at: Yes)", "as profiles", SYNC),
    ("audit_logs", "id", "uuid", "No", "PK", "Entry ID."),
    ("audit_logs", "actor_id", "uuid", "Yes", "No FK, on purpose", "User who made the change."),
    ("audit_logs", "action, entity", "text", "No", "None", "What and where."),
    ("audit_logs", "entity_id", "uuid", "Yes", "None", "Row ID."),
    ("audit_logs", "before_data, after_data", "jsonb", "Yes", "None", "Row copy before and after."),
    ("audit_logs", "created_at", "timestamptz", "No", "default now(); trigger protect_audit (read-only)", "Time."),
    ("processed_ops", "op_id", "uuid", "No", "PK", "Operation ID from the phone."),
    ("processed_ops", "user_id", "uuid", "No", "No FK", "Sender."),
    ("processed_ops", "result, processed_at", "text, timestamptz", "No", "None", "Result and time."),
    ("ops.server_meta", "id, epoch", "int, uuid", "No", "PK id = 1; default gen_random_uuid()", "Server epoch (changes after a restore)."),
    ("ops.heartbeat", "id, source, created_at", "bigint, text, timestamptz", "No", "PK identity", "Keep-alive rows."),
    ("ops.settings", "key, value", "text", "No", "PK key", "Settings (for example the keep-alive secret name)."),
]

X([
    H1("Appendix A. Reproducibility and Deployment Guide"),
    P("These steps let another person install and test the system in a clean environment. They use only names of variables. "
      "No secret appears here."),
    T("appA", "Reproducibility guide",
      ["Step", "Required information", "Entry"],
      [["A1 - Prerequisites", "Operating system; versions; hardware / network",
        "Windows 11 Pro. Node.js v24.19.0; npm. Docker Desktop (the local Supabase stack). Supabase CLI. Android Studio with the emulator image Android 15 (name ojt_dtr_api35). Python 3.14.6 and PostgreSQL 17.8 for the IM lab. Internet for the dev project."],
       ["A2 - Source download", "Repository URL, branch, release tag",
        "git clone https://github.com/RN22345/ojt-dtr.git (private; access needed). Branch claude/project-thread-lmyu3c. No release tag exists."],
       ["A3 - Configuration", "Variable names and safe example values",
        "Copy system/backend/.env.example to .env. Variables: SUPABASE_PROJECT_REF, SUPABASE_URL, SUPABASE_ANON_KEY (public by design), KEEPALIVE_SECRET, SEED_PASSWORD (dev and local only). Example: SUPABASE_URL=https://<project-ref>.supabase.co. Do not commit .env. Lab: IM_PGBIN (folder of the PostgreSQL programs) and IM_PGARGS (default -h 127.0.0.1 -p 55432 -U postgres)."],
       ["A4 - Database build", "Create schema, migrations, roles",
        "Local: cd system/backend; supabase start; supabase db reset (applies the 11 files in supabase/migrations/ and seed.sql). Cloud dev: supabase link --project-ref <ref>; supabase db push. Deploy the Edge Function: supabase functions deploy admin-users."],
       ["A5 - Data seed", "Data source, generation command, expected counts",
        "Cloud and local: supabase/seed.sql (synthetic users of the three roles; password from SEED_PASSWORD). IM lab: python system/backend/im/lab.py setup. Expected: 11 migrations, 89,547 rows in 10 tables, 7 integrity checks with 0 violations."],
       ["A6 - Run the application", "Start commands, ports",
        "Admin web: cd system/frontend; npm install; npx ng serve --project app --port 8100. Android: npx ng build; npx cap sync android; open in Android Studio and run on the emulator, or use the debug APK from the apk.yml workflow."],
       ["A7 - Run the tests", "Commands and expected results",
        "Frontend: cd system/frontend; npx ng test --watch=false (expected 316 of 316). Backend L2: cd system/backend; npm test (expected 137 of 138 on the local stack; the CORS test fails there). Rate-limit suite: npm run test:ratelimit (run by hand)."],
       ["A8 - Reproduce the IM lab", "Commands and evidence files",
        "cd system/backend/im; python lab.py setup; python lab.py bench; python lab.py brin; python lab.py etl; python lab.py backup; python lab.py bi. Evidence goes to docs/it-el5/evidence/. Do not point the script at dev or prod: it drops the databases im_lab and im_restore."]],
      w=[1.6, 2.6, 6.4], fs=7.5),
    SH("The group did not run the clean-environment install on a second computer. The steps come from the repository files and the commands that the group used. A new developer setup guide (developer-setup.md) does not exist yet (QR-FL-03 not measured)."),
])

X([
    H1("Appendix B. Complete Data Dictionary"),
    P("The dictionary lists the columns of the 13 public tables and the 3 ops tables from the 11 migrations. "
      "The row '(sync columns)' stands for the five columns version, created_at, updated_at, deleted_at and change_seq. "
      "The trigger touch_row sets version and change_seq."),
    T("dict", "Complete data dictionary", ["Table", "Column", "Type", "Null?", "Key / constraint", "Description"],
      [list(r) for r in DICT], w=[1.6, 2, 1.4, 0.8, 3.2, 2.4], fs=7),
])

SQL_Q01 = """with asg as (select a.ojt_id from public.ojt_assignments a where a.active and a.deleted_at is null),
eff as (
  select p.ojt_id, p.id, p.type, p.device_time from public.punches p
  where p.deleted_at is null and p.ojt_id in (select ojt_id from asg)
    and not exists (select 1 from public.punches c where c.corrects_punch_id = p.id and c.deleted_at is null)),
paired as (
  select e.ojt_id, e.type, e.device_time, lag(e.type) over w as prev_type, lag(e.device_time) over w as prev_time
  from eff e window w as (partition by e.ojt_id order by e.device_time, e.id))
select ojt_id, sum(floor(extract(epoch from (device_time - prev_time)) / 60))::bigint as minutes
from paired where type = 'out' and prev_type = 'in' group by ojt_id

-- Final change:
create materialized view public.ojt_logged_minutes as <the query above>;
create unique index on public.ojt_logged_minutes (ojt_id);
analyze public.ojt_logged_minutes;
-- Query after the change:
select ojt_id, minutes from public.ojt_logged_minutes
-- Refresh:
refresh materialized view concurrently public.ojt_logged_minutes"""

SQL_Q02 = """select l.id, l.action, l.entity, l.entity_id, l.created_at from public.audit_logs l
where l.actor_id = (select id from public.profiles where role = 'facilitator' order by full_name limit 1)
  and l.entity = 'weekly_reports'
  and l.created_at >= timestamptz '2026-09-01 00:00+08' and l.created_at < timestamptz '2026-12-01 00:00+08'
order by l.created_at desc limit 50

-- Change:
create index audit_logs_actor_time_idx on public.audit_logs (actor_id, entity, created_at desc);
analyze public.audit_logs"""

SQL_Q03 = """select p.ojt_id, min(p.device_time) as first_in, count(*) as punches from public.punches p
where p.device_time >= timestamptz '2026-12-04 00:00+08' and p.device_time < timestamptz '2026-12-05 00:00+08'
  and p.deleted_at is null and p.type = 'in'
group by p.ojt_id

-- Change:
create index punches_device_time_idx on public.punches (device_time);
analyze public.punches"""

X([
    H1("Appendix C. SQL Optimization Evidence Record"),
    P("One record for each query. The SQL is the text that `system/backend/im/lab.py` ran on 2026-12-05. "
      "The text plans are in `docs/it-el5/evidence/performance/E-PERF-01-plans.txt` to `E-PERF-03-plans.txt`. "
      "The 120 raw timings (20 runs, before and after, for 3 queries) are in `E-PERF-04-raw-timings.csv`."),
    H2("C.1 Q-01 Administrator dashboard: logged minutes of each active OJT"),
    CODE(SQL_Q01),
    T("c1", "Evidence record Q-01", ["Field", "Value"],
      [["Query ID and purpose", "Q-01. Admin dashboard: logged minutes of each active OJT (FR-MON-03, admin_dashboard())."],
       ["Initial SQL", "The query above (before the 'Final change' line)."],
       ["Initial plan", "E-PERF-01-plans.txt, section BEFORE: GroupAggregate over a subquery; WindowAgg; Sort (5,137 kB); Hash Anti Join and Hash Semi Join; Seq Scans on punches; 2,481 buffer hits. Median 97.876 ms."],
       ["Index / rewrite applied", "First try (2026-12-05): covering index on punches (ojt_id, device_time, id). No gain (-0.3%). Reason: the query reads all punches, and the time is in the sort and the window. Only a code comment in lab.py records this try; the raw timings were not saved. Final: materialized view with a unique index on ojt_id."],
       ["Final plan", "E-PERF-01-plans.txt, section AFTER: Seq Scan on public.ojt_logged_minutes (450 rows). Median 0.072 ms."],
       ["Timing method and runs", "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON); 3 warm-up and 20 measured runs; one client; vacuum analyze before each state."],
       ["Result", "Before 97.876 ms (95.534 to 115.742). After 0.072 ms (0.070 to 0.094). Change -99.9%."],
       ["Write-side cost", "refresh materialized view concurrently: median 167.9 ms of 5 runs (client time). The view must be refreshed when punches change."],
       ["Limits", "The view exists in the lab database only, not in the app migrations. The app admin_dashboard() runs the live query."],
       ["Evidence IDs", "E-PERF-01, E-PERF-04, E-LAB-01"]],
      w=[2, 8]),
    H2("C.2 Q-02 Audit log by actor, entity and date range"),
    CODE(SQL_Q02),
    T("c2", "Evidence record Q-02", ["Field", "Value"],
      [["Query ID and purpose", "Q-02. Admin audit log: entries of one actor for one entity in a date range, newest first (FR-AUD-02)."],
       ["Initial SQL", "The query above (before the 'Change' line)."],
       ["Initial plan", "E-PERF-02-plans.txt: Seq Scan on audit_logs; 6,929 rows removed by the filter; 136 buffers. Median 1.071 ms."],
       ["Index / rewrite applied", "create index audit_logs_actor_time_idx on public.audit_logs (actor_id, entity, created_at desc)"],
       ["Final plan", "Bitmap Index Scan; 21 buffers. Median 0.262 ms."],
       ["Timing method and runs", "As Q-01."],
       ["Result", "Before 1.071 ms (0.936 to 1.192). After 0.262 ms (0.222 to 0.282). Change -75.6%. 50 rows."],
       ["Limits", "The write cost of the index is not measured. The index is in the lab database only."],
       ["Evidence IDs", "E-PERF-02, E-PERF-04"]],
      w=[2, 8]),
    H2("C.3 Q-03 First time in of each OJT for one day"),
    CODE(SQL_Q03),
    T("c3", "Evidence record Q-03", ["Field", "Value"],
      [["Query ID and purpose", "Q-03. Attendance board: first time in today of each OJT (FR-MON-02)."],
       ["Initial SQL", "The query above (before the 'Change' line)."],
       ["Initial plan", "E-PERF-03-plans.txt: Seq Scan on punches; 57,785 rows removed; 1,233 buffers. Median 8.838 ms."],
       ["Index / rewrite applied", "create index punches_device_time_idx on public.punches (device_time)"],
       ["Final plan", "Index Scan; 15 buffers. Median 0.252 ms."],
       ["Timing method and runs", "As Q-01."],
       ["Result", "Before 8.838 ms (8.635 to 9.065). After 0.252 ms (0.213 to 0.477). Change -97.2%. 131 rows."],
       ["Limits", "Index only in the lab database. A BRIN alternative is in section 10.4 (E-TECH-01)."],
       ["Evidence IDs", "E-PERF-03, E-PERF-04, E-TECH-01"]],
      w=[2, 8]),
])

X([
    H1("Appendix D. Recovery Test Record"),
    T("appD", "Recovery test record TC-DR-01 (lab)", ["Field", "Value"],
      [["Test ID / date", "TC-DR-01 / 2026-12-05 (restore 23:25:11 to 23:25:13, Asia/Manila)"],
       ["Initial database state", "Database im_lab. audit_logs 7,041; fact_attendance_day 28,956; profiles 476; punches 57,921; weekly_reports 5,819. WAL LSN at backup 0/1E4E02D0. (The 57,921 punches include 2 punches that the ETL test added.)"],
       ["Backup file / checksum", "docs/it-el5/evidence/recovery/im_lab.dump; 6,797,679 bytes; sha256 05dcdc1892c3b4f1cbb4a57d1e5b25d6bccb6b488d0f0b2e972f5863b0150280"],
       ["Failure simulated", "The database was replaced by an empty database (im_restore). The group did not stop a server or lose a disk."],
       ["Recovery procedure", "1. pg_dump -Fc -d im_lab -f im_lab.dump (1.3 s). 2. drop database if exists im_restore; create database im_restore. 3. pg_restore -d im_restore --exit-on-error im_lab.dump."],
       ["Recovery start / end / duration", "2026-12-05 23:25:11 to 23:25:13; 1.9 s for create and pg_restore."],
       ["Restored state", "Same five counts as the initial state."],
       ["Pass criteria and result", "Row counts equal and pg_restore exit code 0. Result: PASS. pg_restore printed no error."],
       ["RPO / RTO observed", "Not measured. This is a copy at one moment and not a failure with writes in progress."],
       ["Evidence / limits", "E-DR-01. Plain PostgreSQL 17.8 on a PC. It is not the Supabase backup (backup.yml), and it has no Auth, Storage or network step."]],
      w=[2.2, 8]),
])

X([
    H1("Appendix E. ETL and Warehouse Validation Record"),
    T("appE", "ETL validation record", ["Field", "Value"],
      [["ETL job / version", "dw.run_etl() in system/backend/im/40-warehouse.sql (no version number; the Git commit of the repository is the version)."],
       ["Run start / end", "Run 1 2026-12-05 23:25:07; run 3 ended 23:25:09 (Asia/Manila, UTC+8). Watermark of run 3: 2026-12-05 23:25:08.712503+08 to 23:25:09.09481+08."],
       ["Source and target", "public.profiles, companies, batches, ojt_assignments, punches, weekly_reports, report_events to dw.dim_date, dim_ojt, dim_company, dim_batch, dim_facilitator, fact_attendance_day, fact_weekly_report."],
       ["Source row count", "punches 57,919 at run 1; 57,921 after run 3 (2 test punches). weekly_reports 5,819. Assignments 450."],
       ["Loaded and rejected rows", "Run 1: 28,955 attendance rows, 6,150 report rows, 0 rejected. Run 2: 0 and 6,150, 0 rejected. Run 3: 1 and 6,150, 0 rejected."],
       ["Warehouse counts after run 3", "dim_date 730; dim_ojt 450; dim_company 30; dim_batch 3; dim_facilitator 25; fact_attendance_day 28,956; fact_weekly_report 6,150."],
       ["Reconciliation", "ETL-01 28,956 = 28,956; ETL-02 14,613,712 = 14,613,712; ETL-03 4,971 = 4,971; ETL-04 423 = 423; ETL-05 0 = 0. All PASS."],
       ["Duplicate and null checks", "Primary keys of both facts prevent duplicates (ETL-05 gives 0). Check constraints on the fact columns forbid negative values. A null test of the dimension columns was not written."],
       ["Error handling", "Quarantine table etl_rejects; 0 rows in these runs. One transaction for each run."],
       ["Evidence / limits", "E-ETL-01, E-ETL-02, E-ETL-03. Lab database, synthetic data, one Windows PC."]],
      w=[2.2, 8]),
])

EV = [
    ["E-ARCH-01", "Architecture figure; module and network documents", "docs/it-el5/figures/fig01-architecture.png; docs/03-architecture/system-modules.md; network-infrastructure.md", "2.1 to 2.3"],
    ["E-ARCH-02", "Architecture visual (HTML)", "docs/03-architecture/architecture-visual.html", "2.1"],
    ["E-DB-01", "Migrations (11 files)", "system/backend/supabase/migrations/", "3.1 to 3.7"],
    ["E-DB-02", "Data model, sync design, CRUD and ACID matrix", "docs/03-architecture/data-model.md; offline-sync-design.md; crud-acid-matrix.md", "3.4, 3.5, 4.2"],
    ["E-DB-03", "ERD figure", "docs/it-el5/figures/fig02-erd.png", "3.1"],
    ["E-DB-04", "Seed file", "system/backend/supabase/seed.sql", "3.6"],
    ["E-REQ-01", "Functional and quality requirements; charter; summary", "docs/02-requirements/; docs/01-project/project-charter.md; tldr-summary.md", "1.1 to 1.7"],
    ["E-DEC-01", "Decision log (D-01 to D-82)", "docs/01-project/decision-log.md", "2.4, 12.3"],
    ["E-SEC-01", "L2 test source (security and integrity)", "system/backend/tests/*.test.ts", "5.5, 8.3, 11"],
    ["E-SEC-02", "API contract", "system/backend/supabase/api-contract.md", "4.3"],
    ["E-SEC-03", "Auth and platform settings", "system/backend/supabase/config.toml; auth-settings.md", "5.3"],
    ["E-DATA-01", "Dataset check of im_lab", "docs/it-el5/evidence/data/E-DATA-01-dataset-check.txt", "3.6, 6.1"],
    ["E-LAB-01", "Lab scripts", "system/backend/im/ (lab.py, 00-compat-plain-postgres.sql, 10-generate-dataset.sql, 20-check-dataset.sql)", "6, 7, 9, App. A"],
    ["E-PERF-00", "Performance summary", "docs/it-el5/evidence/performance/E-PERF-00-summary.txt", "6.3"],
    ["E-PERF-01 to 03", "Plans and SQL of Q-01 to Q-03", "docs/it-el5/evidence/performance/E-PERF-01-plans.txt to E-PERF-03-plans.txt", "6.4, App. C"],
    ["E-PERF-04", "Raw timings (120 rows)", "docs/it-el5/evidence/performance/E-PERF-04-raw-timings.csv", "6.3"],
    ["E-PERF-05", "Load test script", "system/backend/ops/load-test.mjs (result in defect-log DEF-019)", "6.3"],
    ["E-TECH-01", "BRIN against B-tree", "docs/it-el5/evidence/emerging/E-TECH-01-brin-vs-btree.txt", "10.4"],
    ["E-ETL-01", "ETL runs and counts", "docs/it-el5/evidence/etl/E-ETL-01-runs.txt", "9.3, App. E"],
    ["E-ETL-02", "Reconciliation", "docs/it-el5/evidence/etl/E-ETL-02-reconciliation.txt", "9.4, App. E"],
    ["E-ETL-03", "Warehouse and reconciliation SQL", "system/backend/im/40-warehouse.sql; 41-reconcile.sql", "9.2, 9.3"],
    ["E-DR-01", "Restore test and dump", "docs/it-el5/evidence/recovery/E-DR-01-restore-test.txt; im_lab.dump", "7.3, App. D"],
    ["E-DR-02", "Backup workflow and runbook", ".github/workflows/backup.yml; system/backend/ops/prepare-restore.py", "7.2"],
    ["E-BI-01", "BI visuals (PNG, filters all, a, b, c)", "docs/it-el5/evidence/bi/", "9.5"],
    ["E-BI-02", "BI dashboard (HTML)", "docs/it-el5/dashboard/logbound-bi-dashboard.html", "9.5"],
    ["E-BI-03", "Dashboard generator", "system/backend/im/bi_dashboard.py", "9.5"],
    ["E-OPS-01", "Operations runbook", "docs/07-operations/free-tier-operations-runbook.md", "7.2, 8.4"],
    ["E-OPS-02", "Workflows", ".github/workflows/ci.yml; keepalive.yml; backup.yml; apk.yml", "2.2, 7.2"],
    ["E-TEST-01", "Stage test reports S0 to S4", "docs/05-testing/reports/", "4.1, 8.3, 11"],
    ["E-TEST-02", "Progress log", "PROGRESS.md", "11, 12"],
    ["E-TEST-03", "Test plan and test cases", "docs/05-testing/test-plan.md; test-cases.md", "11.1"],
    ["E-TEST-04", "Defect log (DEF-001 to DEF-027)", "docs/05-testing/defect-log.md", "11.4"],
    ["E-TEAM-01", "Team workbook (roles, tasks, version control)", "Cartalla - Logbound (filled).xlsx (repository root, not tracked)", "12.2"],
    ["E-FIG-01", "Figure generator", "docs/it-el5/source/make_figures.py", "Figures 1 to 3, 6 to 9"],
]

X([
    H1("Appendix F. Evidence Index"),
    P("Each evidence file has a unique ID. The ID is the same in the report text and in this table. "
      "All paths are relative to the repository root. The figures 4 and 5 have no evidence file yet (placeholders)."),
    T("appF", "Evidence index and reference table", ["Evidence ID", "Short description", "File path / URL", "Referenced section"],
      EV, w=[1.2, 3, 5.5, 1.3], fs=7.5),
])
