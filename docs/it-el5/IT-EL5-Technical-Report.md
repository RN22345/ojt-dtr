# LogBound: An Offline-First OJT Weekly Report and Daily Time Record (DTR) Monitoring System

Final Project Technical Report. IM103 / IM103L Advanced Information Management. Pamantasan ng Lungsod ng Valenzuela, College of Engineering and Information Technology, Department of Information Technology. 1st Semester S.Y. 2026-2027.

Submitted to Dr. Alexis John M. Rubio. Version 1.0 (Rev 1). Submission date: [Submission Date].

Submitted by [Group Number and Section]:

- Cartalla, Jesse Aaron D. - [Student Number]
- Ostonal, Erich - [Student Number]
- Garcia, John Kenneth - [Student Number]
- Guban, Carl Gian - [Student Number]
- Eusebio, Jane Frances - [Student Number]
- Balansag, Clarisse - [Student Number]
- Canaria, Maria Isabel - [Student Number]
- Magsalin, Kyle Christian - [Student Number]
- Samaniego, Jonard - [Student Number]
- Dalawangbayan, Gomer - [Student Number]

## Document Control

| Field | Final Entry |
|---|---|
| Project title | LogBound: An Offline-First OJT Weekly Report and Daily Time Record (DTR) Monitoring System |
| Project group and section | [Group Number and Section] |
| Report version and date | 1.0 (Rev 1) / [Submission Date]. Evidence cut-off: 2026-12-05. |
| Repository location | https://github.com/RN22345/ojt-dtr (private repository, branch claude/project-thread-lmyu3c). [Read access for the instructor: the group must grant it.] |
| Demonstration or deployment URL | Local deployment only. The admin web app runs with ng serve on localhost:8100. The Android app is a debug APK. The backend is the Supabase project ojt-dtr-dev (Free plan). There is no production deployment. |
| Final file package | OJT-DTR - IT EL5 Technical Report - Rev 1 (DOCX, PDF, Markdown) and the folder docs/it-el5/ (source, figures, evidence, dashboard). |

## Revision History

| Version | Date | Change | Author |
|---|---|---|---|
| 0.9 | 2026-12-05 | First complete draft, written from repository evidence only. | Claude Code (AI-assisted draft) |
| 1.0 | [YYYY-MM-DD] | [Final submitted version, after the group checks every [ ] entry.] | [Initials] |

## Academic Integrity and Data Protection Statement

Each team member confirms that this report describes the work that the group completed. The group identifies all external code, data, services, and generated content. The group used synthetic test data. No real student record is in this report or in the evidence. The report contains no password, key, or token. AI coding agents (Claude Code and OpenCode) helped to write code and documents in the repository. The group must read and confirm each statement before it signs.

| Team member | Assigned role | Signature and confirmation date |
|---|---|---|
| Cartalla, Jesse Aaron D. | Project Leader; planning and timeline; research; database architecture; development and deployment phase lead | [ ] |
| Ostonal, Erich | Planning; research and development; website backend developer; web inspector; web QA | [ ] |
| Garcia, John Kenneth | Planning; research and development; network architecture; website backend developer; web QA; documentation lead | [ ] |
| Guban, Carl Gian | Database architecture; implementation team | [ ] |
| Eusebio, Jane Frances | UI/UX; frontend developer; mobile QA | [ ] |
| Balansag, Clarisse | UI/UX; mobile QA | [ ] |
| Canaria, Maria Isabel | Design phase lead; network architecture; documentation team | [ ] |
| Magsalin, Kyle Christian | Frontend developer; mobile inspector; implementation team | [ ] |
| Samaniego, Jonard | Mobile backend developer; implementation team | [ ] |
| Dalawangbayan, Gomer | Mobile backend developer; testing phase lead; documentation team | [ ] |


# Executive Summary

LogBound is an offline-first mobile and web system for On-the-Job Training (OJT). OJT students record time in and time out (the daily time record, DTR) and write weekly reports. Facilitators review reports and corrections. Administrators manage accounts, host companies, batches and assignments. The system replaces the paper time sheet and the paper weekly report.

The Android app (Ionic 9, Angular 22.2.3, Capacitor 8.5.3) keeps a local SQLite replica and an outbox, and syncs through idempotent database functions to a Supabase Free plan project (PostgreSQL 17, Singapore). The database has 13 tables in schema public and 3 in schema ops. Row-level security (RLS) controls three roles.

Measured results: the backend suite passes 137 of 138 tests (the one failure is a CORS test that the local gateway changes; it passes on the cloud dev project). The frontend suite passes 316 of 316 tests. A 20-user load test cut the 95th percentile from 4.3 s to 456 ms after defect DEF-019. In an IM lab of 89,547 synthetic rows on PostgreSQL 17.8, three tuned queries ran 99.9%, 75.6% and 97.2% faster. A covering index gave no gain for Q-01 (-0.3%), so the final change is a materialized view. A lab restore of a 6.8 MB dump took 1.9 s with equal row counts. A star-schema ETL passes 5 of 5 reconciliation checks. A BRIN index is 35.7 times smaller than a B-tree and twice as slow to read.

Main limits: NoSQL is not implemented. The Free plan has no read replica. The production project and the static admin host do not exist. Push notifications are deferred. The Supabase pause and rebuild drills were not run. No real-phone or usability test was done. The BI data are synthetic.


# 1. Project Overview


## 1.1 Project Title and Purpose

**Title:** LogBound: An Offline-First OJT Weekly Report and Daily Time Record (DTR) Monitoring System. The repository calls the project OJT-DTR.

The system lets an OJT student record time in and time out with a phone, even with no network. The student writes a weekly report and sends it to a facilitator. The facilitator approves the report or returns it, and decides correction requests. The admin manages users, companies, batches and assignments in a web app. The project summary says that the app replaces the paper time sheet and the weekly report (E-REQ-01).


## 1.2 Problem Statement and Context

Before the system, an OJT student recorded time on a paper time sheet and wrote the weekly report on paper. The facilitator checked both by hand. Phones in a host company often have no stable network, so the app must work offline. The project documents give no interview or survey of the old process. This report therefore does not claim a measured problem size. It states only the design need that the project charter gives: a record that survives a lost network and a review path that keeps the original record.


## 1.3 Objectives

**General objective:** Build a mobile and web system that records DTR and weekly reports offline, syncs them to a cloud database with no loss and no duplicate, and lets the right user see only the right data.

**Specific objectives.** The group wrote these objectives for this report from the charter and the requirements. Table 1 links each objective to its evidence.

**Table 1.** *Specific objectives and acceptance evidence*

| ID | Specific objective | Acceptance evidence |
|---|---|---|
| OBJ-01 | Implement offline DTR, weekly report, correction and sync for OJT and facilitator (FR-DTR, FR-RPT, FR-COR, FR-SYNC). | TC-SI-SYNC-01 to 07; TC-ST-OJT-01, 03, 04; TC-SI-RPT-01; TC-SI-COR-01 (E-TEST-01) |
| OBJ-02 | Protect data with roles, RLS, an append-only punch table and a read-only audit log. | TC-CI-ACL-01 to 03; TC-CI-AUD-01; TC-ST-Q-SE-04 (E-SEC-01) |
| OBJ-03 | Measure and tune query and sync performance against QR-PE targets. | TC-ST-Q-PE-03, TC-ST-Q-PE-04; TC-PERF-01 to 03 (E-PERF-00 to 04) |
| OBJ-04 | Back up the database and prove one restore. | backup.yml (E-OPS-02); TC-DR-01 (E-DR-01) |
| OBJ-05 | Build an analytical copy (star schema), an ETL with reconciliation, and a BI dashboard. | ETL-01 to 05 (E-ETL-01, E-ETL-02); BI-V01 to V04 (E-BI-01) |

**Describe.** Table 1 lists five objectives. Each one has a test ID or an evidence ID.
**Analyze.** OBJ-01 and OBJ-02 come from the product requirements. OBJ-03 to OBJ-05 follow the IM103 minimum evidence rules.
**Interpret.** Every objective is measurable, because each has a named test or artifact. OBJ-04 has weaker evidence than the others: the restore test ran on a lab database and not on the Supabase backup.
**Judge.** The objectives are met in the lab and in automated tests. They are not proven in production, because no production project exists.


## 1.4 Scope, Exclusions, and Assumptions

**Table 2.** *Scope, exclusions, assumptions, and constraints*

| Category | Description |
|---|---|
| Included functions | 59 functional requirements in 11 modules: AUTH, PROF, DTR, COR, RPT, MON, NOTI, EXP, ADM, AUD, SYNC (40 Must, 15 Should, 4 Could). |
| Included technical work | RLS and audit; query tuning on 3 queries; backup and one restore test; star-schema ETL and BI dashboard; a BRIN prototype. |
| Excluded functions | Payroll and allowance; grade calculation; school-system integration; face recognition; desktop apps (project charter, section 2.2). iOS build is optional (D-15). |
| Not built, though planned | Push notifications (FR-NOTI-03, 04; D-77); NoSQL; read replica; production project; static admin host. |
| Assumptions | Backend on the Free plan (D-14). Android 11 or later. One school batch size of about 450 OJTs for the lab (assumption of the lab, not a measured school size). Due date 2026-11-21 was assumed in AGENTS.md; D-75 later moved it to 2026-11-27. |
| Constraints | Free tiers only. 500 MB database and 1 GB file storage on the Free plan. Free projects pause after 7 days with no activity (QR-RE-06 keep-alive). Team of 10 students. All tests ran on one Windows PC and one Android emulator. |

**Describe.** Table 2 states what the report covers and what it leaves out.
**Analyze.** The in-scope list follows the requirement register. The out-of-scope list comes from the charter. The 'not built' row lists planned work that the group did not finish.
**Interpret.** The 'not built' row shows the gap between the plan and the final system. The group must not claim those items.
**Judge.** The scope is clear. The constraints explain most of the gaps: free tiers, one PC and one emulator.


## 1.5 Target Users and Stakeholders

**Table 3.** *User roles and access boundaries*

| User role | Main work | Access boundary (enforced by RLS) |
|---|---|---|
| OJT (mobile) | Time in and out with optional photo and location; weekly report; correction requests; PDF export. | Reads and writes through sync only its own punches, reports, corrections and attachments. |
| Facilitator (mobile) | Monitors assigned OJTs; approves or returns reports; decides corrections. | Reads only the OJTs of its active assignments. Cannot create punches. Cannot read a photo of an OJT that is not assigned. |
| Admin (web) | Creates accounts; manages companies, batches, assignments; reads dashboard and audit log; exports CSV. | Reads all rows. Cannot use sync_push or sync_pull. Cannot change or delete an audit entry. |
| Instructor (stakeholder) | Evaluates the project. | No account. |

**Describe.** Table 3 shows three system roles and one stakeholder.
**Analyze.** The OJT and the facilitator use the same mobile app, which shows different modules for each role. The admin uses only the web app (FR-AUTH-03).
**Interpret.** The access boundary of each role matches the L2 test names TC-CI-ACL-01 to 03.
**Judge.** The role model is complete for the scope. One gap: the real stakeholders (OJT, facilitator, admin of the school) were not interviewed in any recorded session.


## 1.6 Functional Requirements

The requirement register has 59 functional requirements (FR). Table 4 summarizes them by module. The full text is in `docs/02-requirements/functional-requirements.md` (E-REQ-01).

**Table 4.** *Functional requirements by module*

| Module | FR count (Must / Should / Could) | Required behavior (summary) | User | Acceptance tests |
|---|---|---|---|---|
| AUTH | 7 (5 / 2 / 0) | Email and password login; role-based modules; offline start; logout with caution; password change and reset. | O, F, A | TC-U-AUTH-01, 02, 04; TC-CI-AUTH-01, 03; TC-SI-AUTH-01, 02 |
| PROF | 2 (1 / 0 / 1) | Show profile and assignment; change contact number. | O, F | TC-ST-OJT-05 |
| DTR | 11 (8 / 3 / 0) | Time in and out; device time, zone, device ID; location; photo; hours; history; flags. | O, F | TC-SI-SYNC-01 to 07; TC-ST-OJT-01 |
| COR | 3 (3 / 0 / 0) | Correction request; decision; original punch stays. | O, F | TC-SI-COR-01; TC-CI-AUD-01 |
| RPT | 8 (6 / 2 / 0) | Weekly report; hours; photos; submit; approve or return; history. | O, F | TC-CI-RPT-01, 02; TC-SI-RPT-01 |
| MON | 4 (3 / 1 / 0) | Progress for OJT; list for facilitator; admin dashboard and filters. | O, F, A | TC-ST-FAC-01; TC-ST-ADM-01, 02; TC-CI-ADM-01 |
| NOTI | 5 (0 / 4 / 1) | Local reminders; push notifications; notification list. | O, F | TC-SI-NOTI-01 (no recorded result) |
| EXP | 3 (1 / 2 / 0) | DTR and report PDF; admin CSV. | O, A | TC-CI-EXP-02 |
| ADM | 6 (4 / 0 / 2) | Users, companies, batches, assignments; CSV import; company settings. | A | TC-CI-ADM-01; TC-ST-ADM-01, 02 |
| AUD | 2 (1 / 1 / 0) | Audit entry for each decision and change; audit log page. | All, A | TC-CI-AUD-01 |
| SYNC | 8 (8 / 0 / 0) | Local-first save; automatic and manual sync; exactly-once apply; sync issues; status. | O, F | TC-CI-SYNC-01 to 04; TC-SI-SYNC-01 to 07 |

**Describe.** Table 4 gives 59 requirements: 40 Must, 15 Should and 4 Could.
**Analyze.** SYNC and DTR hold the most Must requirements. NOTI holds no Must requirement.
**Interpret.** The weight of the Must requirements is on offline capture and sync. This is why most test effort went to these two modules.
**Judge.** The register is complete. Not every requirement has its own test row in the repository. Section 11.3 lists which ones have a recorded result.


## 1.7 Nonfunctional Requirements

Quality requirements (QR) follow ISO/IEC 25010:2023 (International Organization for Standardization & International Electrotechnical Commission [ISO/IEC], 2023). They use the codes FS, PE, CO, IC, RE, SE, MA, FL and SF (E-REQ-01). The group did not use the template IDs NFR-01 to NFR-04. Table 5 shows the QRs that this report tests.

**Table 5.** *Measurable quality requirements used in this report*

| ID | Quality area | Measurable requirement | Test |
|---|---|---|---|
| QR-SE-01, 05, 07 | Security | 100% of access matrix tests pass; each function validates input; no user can change or delete an audit entry. | TC-CI-ACL-01 to 03; TC-CI-AUD-01; TC-CI-SYNC-04 |
| QR-PE-03 | Performance | p95 of 800 ms or less at 20 concurrent users, warm server. | TC-ST-Q-PE-03; TC-PERF-01 to 03 (lab) |
| QR-PE-04 | Performance | 100 queued changes sync in 30 s or less on Wi-Fi. | TC-ST-Q-PE-04 |
| QR-PE-01, QR-FS-03 | Performance, function | Time in in 1 s or less and two taps or fewer on the reference phone. | TC-ST-Q-PE-01 (emulator) |
| QR-RE-03, 04 | Reliability | 200 operations with random faults give zero duplicates. 10 app stops during sync give zero loss. | TC-SI-SYNC-02, 03 |
| QR-RE-05, 07 | Recovery | Backup 8 days old or less; one restore test; resume in 30 min; rebuild in 2 h. | TC-DR-01 (lab); runbook procedure B |
| QR-SF-05 | Safety | A denied permission still saves the punch with a flag. | D-81; unit tests |
| ETL data quality | Data quality | Warehouse counts and totals equal the source (IM lab rule). | ETL-01 to 05 |

**Describe.** Table 5 lists eight groups of measurable targets.
**Analyze.** Each target has a number and a unit. The test column names the test case or the lab check.
**Interpret.** The security, performance and reliability targets have recorded results. The recovery targets (RPO and RTO) have only a lab result.
**Judge.** The quality model is specific enough to judge the system. Section 11 states which targets are met, partly met or not tested.


# 2. System Architecture and Deployment


## 2.1 Final Architecture Diagram

Figure 1 shows the final architecture. It has four parts: the phone, the Supabase cloud project, the admin browser, and the operations tools (GitHub Actions and cron-job.org). The diagram shows only real components. Dashed boxes mark items that are planned and not built.

**Figure 1.** *Final system architecture of LogBound*

![Final system architecture of LogBound](figures/fig01-architecture.png)

**Describe.** Figure 1 shows the Android app, the admin web app, Supabase (Auth, Data API, Edge Function, Storage, PostgreSQL) and the ops tools.
**Analyze.** All writes from the phone go through `sync_push`. Mobile roles have no write grant on the tables. The admin web app uses the Data API and one Edge Function (`admin-users`).
**Interpret.** This design keeps the business rules in the database. A phone can resend a change at any time, because the server applies each `op_id` once.
**Judge.** The diagram matches the code and the network document (E-ARCH-01). Two planned parts, FCM push and the static admin host, are drawn as not built.


## 2.2 Architecture Component Register

**Table 6.** *Architecture component register*

| Component | Purpose | Host / runtime | Connection / protocol |
|---|---|---|---|
| Mobile app | OJT and facilitator functions; offline capture | Android 11+, Capacitor 8.5.3, Ionic 9, Angular 22.2.3; SQLite replica | HTTPS 443 to Supabase |
| Admin web app | Admin functions | Browser; ng serve on localhost:8100 (static host planned, not deployed) | HTTPS 443 to Supabase |
| Supabase API gateway and Auth | Login, JWT (900 s), refresh rotation, Data API | Supabase Free plan, project ojt-dtr-dev, Singapore | HTTPS (TLS 1.2+) |
| Primary SQL database | All operational data; RLS; sync functions | PostgreSQL 17 (config.toml), one node | Data API; pooler 5432 (TLS) for dump and CLI |
| Edge Function admin-users | Create, update, activate, deactivate users; reset password | Supabase Edge Functions (Deno) | HTTPS 443 |
| Storage | Photos (JPEG, 500 KB or less) | Supabase Storage, private bucket (JPEG only, 500 KB or less) | HTTPS 443; storage policies |
| Replica / recovery | Availability | No read replica on the Free plan. Weekly logical backup by GitHub Actions. | PostgreSQL over TLS 5432 |
| NoSQL service | Specialized records | Not implemented (section 10) | None |
| CI and keep-alive | Tests, build, heartbeat | GitHub Actions; cron-job.org | HTTPS 443 |
| IM lab database | Lab evidence only | Portable PostgreSQL 17.8, Windows, 127.0.0.1:55432 | Local socket |

**Describe.** Table 6 lists ten components.
**Analyze.** Eight run in the product. The lab database exists only for sections 6, 7, 9 and 10. The NoSQL row has no runtime.
**Interpret.** The product uses one managed database node. This is enough for the Free plan but gives no failover.
**Judge.** The register is accurate. The admin web app has no public host, so it cannot be used by a person outside the developer PC.


## 2.3 Architecture Data Flows

**Table 7.** *Architecture data flows*

| Flow ID | Source to destination | Data moved | Trigger / frequency | Protection |
|---|---|---|---|---|
| F1 | Mobile app to Supabase gateway | Login, sync_push, sync_pull, photo upload | On sync: network return, app open, every 5 min, pull-to-refresh | TLS 1.2+; JWT; RLS; request timeout 15 s |
| F2 | Admin browser to static host | Admin web app files | On page load | HTTPS (host not deployed) |
| F3 | Admin browser to Supabase gateway | Admin data access; Edge Function calls | On admin action | TLS; admin role check; JWT |
| F4, F5 | Edge Function to FCM to phone | Push messages | Not built (D-77) | Not applicable |
| F6 | GitHub Actions and cron-job.org to Supabase | Heartbeat | Daily (09:17 and 21:17 Manila) | Secret in a repository secret |
| F7 | GitHub Actions to session pooler | Weekly dump of roles, schema, data | Sunday 02:17 Manila | TLS 5432; GPG AES-256 on the archive |
| F8 | Developer PC to gateway and pooler | Migrations, deploys | On demand | TLS; CLI login |

**Describe.** Table 7 lists flows F1 to F8 of the network document (E-ARCH-01).
**Analyze.** F1 carries all mobile traffic. F7 is the only flow with a direct database connection from a CI job.
**Interpret.** Offline use means F1 is not always open. The app queues changes and sends them when F1 works again.
**Judge.** Six flows are active. F2 has no host and F4 and F5 are not built. The table keeps them to show the gap.


## 2.4 Adaptation from the Proposal

**Table 8.** *Changes from the original plan to the final design*

| Item | Proposed design | Final design | Reason / effect |
|---|---|---|---|
| Environments | Two Supabase projects: dev and prod (D-40) | Only ojt-dtr-dev exists | Time. Release stage S5 was not done. No production data. |
| Edge Functions | admin-users, export-csv, push-notify | Only admin-users | CSV export uses the RPC admin_export_reports (D-76). Push is deferred (D-77). |
| Push notifications | FCM push for FR-NOTI-03, 04 | Not built; local reminders only | D-77. The devices table exists and is not used. |
| Admin hosting | Static host on a free tier | ng serve on localhost | Not deployed. |
| Backup | Own encrypted backup (D-18) | backup.yml weekly, GPG AES-256 | Free plan has no managed backup. Photos not included (D-78). |
| Pause drill | TC-ST-Q-RE-03 | Waived (D-79) | The user accepted the waiver. |
| Due date | 2026-11-21 (assumed, D-29) | 2026-11-27 (D-75) | Schedule moved. |

**Describe.** Table 8 lists seven differences between the plan and the final design.
**Analyze.** Four items reduce scope (prod project, two Edge Functions, push, hosting). One item changes the method (RPC instead of an Edge Function for CSV).
**Interpret.** The changes keep the core offline sync and security. They remove cloud parts that need more setup or paid services.
**Judge.** The changes are recorded as decisions (E-DEC-01). They lower the production readiness of the system.


## 2.5 Technology Stack

**Table 9.** *Technology stack with versions*

| Layer | Tool and version | Selection reason | Implementation evidence |
|---|---|---|---|
| Frontend | Ionic 9; Angular 22.2.3 (standalone components); Capacitor 8.5.3; TypeScript strict | Course need and D-01; one code base for Android and web | system/frontend/package.json |
| Local storage | SQLite via @capacitor-community/sqlite | Offline replica with transactions | system/frontend/src/app/data/ |
| Capacitor plugins | network, sqlite, geolocation, camera, local-notifications, push-notifications (installed), filesystem, share, app, secure storage | Offline, punch location and photo, reminders, PDF export | package.json |
| Backend | Supabase Free plan: Auth, Data API, Storage, Edge Function (Deno), database functions | Free tier (D-14) | system/backend/supabase/ |
| SQL | PostgreSQL 17 (cloud config); PostgreSQL 17.8 (IM lab) | RLS, constraints, functions, materialized views | config.toml; E-DATA-01 |
| NoSQL | Not used | See section 10 | None |
| ETL / BI | SQL function dw.run_etl(); Python 3.14.6; HTML dashboard | Runs on the lab PostgreSQL with no extra service | system/backend/im/; E-BI-02 |
| Test tools | Vitest (backend L2), Karma and Jasmine through ng test (frontend), GitHub Actions | Automatic tests on each push | ci.yml |

**Describe.** Table 9 gives the version of each tool.
**Analyze.** The product uses one code base for Android and web, and one managed backend.
**Interpret.** The stack is typical for an offline mobile app with a Postgres backend. The lab uses a separate local PostgreSQL 17.8 to avoid changing the cloud project.
**Judge.** Versions come from package.json, config.toml and the lab logs. The version of Deno and of the test runners is not recorded in this report.


## 2.6 Installation and Operation Overview

Appendix A has the steps. In short: clone the repository, install Node and Docker, run the local Supabase stack, apply the 11 migrations, start the admin web app with `ng serve`, build the debug APK with Capacitor, and run the tests. The GitHub Actions workflows `ci.yml`, `keepalive.yml`, `backup.yml` and `apk.yml` run the checks, the heartbeat, the weekly backup and the APK build.


# 3. Relational Database Design


## 3.1 Final Entity Relationship Diagram

Figure 2 shows the final entity-relationship diagram (ERD). It has 13 tables in schema public and 3 tables in schema ops. The task statement for this report named 12 public tables. The migrations make 13: 12 data tables and the table processed_ops. This report uses the number 13.

**Figure 2.** *Final entity-relationship diagram*

![Final entity-relationship diagram](figures/fig02-erd.png)

**Describe.** Figure 2 shows 13 public tables and 3 ops tables. Foreign keys link every data table to profiles, to a parent table, or to both.
**Analyze.** profiles is the parent of most tables. weekly_reports owns report_events and attachments. punches refers to itself (corrects_punch_id) and to correction_requests (correction_id). audit_logs and processed_ops have no foreign key by design.
**Interpret.** The self reference keeps the original punch when a correction is approved (D-05). The missing foreign key on audit_logs.actor_id keeps the audit row when a user is removed.
**Judge.** The model is complete for the scope. For readability, some foreign keys to profiles are listed in field lists and are not drawn.


## 3.2 Database Entity Register

**Table 10.** *Database entity register (schema public and ops)*

| Entity / table | Purpose | Primary key | Important foreign keys | Rows in IM lab |
|---|---|---|---|---|
| profiles | User account data and role | id (= auth.users.id) | auth.users | 476 |
| companies | Host companies; photo and location settings | id | None | 30 |
| batches | OJT batch and required hours | id | None | 3 |
| ojt_assignments | OJT to facilitator, company and batch | id | ojt_id, facilitator_id, company_id, batch_id | 450 |
| punches | Time in and out (append-only) | id | ojt_id, photo_id, corrects_punch_id, correction_id | 57,919 |
| weekly_reports | Weekly report text and status | id | ojt_id | 5,819 |
| report_events | Submit, approve, return history | id | report_id, actor_id | 10,935 |
| correction_requests | Add or change a punch time | id | ojt_id, punch_id, decided_by | 758 |
| attachments | Photo records | id | owner_id, report_id | 0 (not generated) |
| notifications | In-app notifications | id | user_id | 6,116 |
| devices | Device and push token (not used) | id | user_id | 0 (not generated) |
| audit_logs | Audit entries (read-only) | id | None (actor_id has no FK) | 7,041 |
| processed_ops | Applied op_id values (idempotency) | op_id | None | 0 (not generated) |
| ops.server_meta, ops.heartbeat, ops.settings | Server epoch, keep-alive rows, settings | id or key | None | Not generated |

**Describe.** Table 10 lists 13 public tables and the three ops tables, with row counts from the IM lab dataset (E-DATA-01).
**Analyze.** Ten tables have rows in the lab. The lab total is 89,547 rows. punches holds 65% of them.
**Interpret.** punches is the growth table. A real batch makes about 138 punches per OJT in the lab model. This is the table that needs the indexes of section 6.
**Judge.** Row counts are from synthetic data. The cloud dev project holds only seed rows.


## 3.3 Data Dictionary

Appendix B has the complete data dictionary with every column. Table 11 shows the main columns that carry business rules.

**Table 11.** *Main columns and rules (excerpt of Appendix B)*

| Table.column | Type / size | Null? | Key / default | Rule or meaning |
|---|---|---|---|---|
| punches.device_time | timestamptz | No | None | Time on the phone. Used for hours. Server time is in server_received_at. |
| punches.type | text | No | check in or out | Time in or time out. |
| punches.doubtful_time | boolean | No | default false | Set when the phone clock differs from the server clock (D-51 flag). |
| punches.corrects_punch_id | uuid | Yes | FK punches(id) | Points to the original punch. The original is never changed. |
| weekly_reports.week_start | date | No | unique(ojt_id, week_start) | Must be a Monday (isodow = 1). |
| weekly_reports.status | text | No | default draft | draft, submitted, approved, returned. |
| attachments.size_bytes | int | No | check 1..512000 | Photo is 500 KB or less. |
| ojt_assignments.active | boolean | No | unique index when true | One active assignment for each OJT. |
| batches.required_hours | int | No | check 1..2000 | Hours that the OJT must finish. |
| *.version, *.change_seq | int, bigint | No | set by trigger touch_row | Version check for updates and the cursor of sync_pull. |
| audit_logs.before_data, after_data | jsonb | Yes | None | Row copy before and after a change (a log note, not a NoSQL design). |

**Describe.** Table 11 lists 11 columns that carry rules.
**Analyze.** Most rules are check constraints, unique indexes or triggers in the migrations, not application code.
**Interpret.** Because the rules live in the database, a wrong client cannot break them. The L2 test TC-CI-SYNC-04 sends invalid input and checks that the database refuses it.
**Judge.** The dictionary is exact for the migrations in the repository (E-DB-01). Appendix B covers all 16 tables.


## 3.4 Normalization and Integrity Controls

The design is in third normal form for the data tables. Companies, batches and profiles are separate tables. An assignment links an OJT, a facilitator, a company and a batch. A report has its events in report_events. The group chose three small denormalizations on purpose:

- `punches.doubtful_time` and `punches.approved` are flags on the punch row. They avoid a join for the monitoring screens.
- `version` and `change_seq` on each synced table support the version check and the pull cursor.
- `audit_logs.before_data` and `after_data` are JSONB copies of a row. They are a log format. They are not a NoSQL design.

Integrity controls in the migrations:

- Foreign keys on all links except audit_logs.actor_id and processed_ops.user_id.
- Check constraints: week_start is a Monday; size_bytes is 1 to 512000; required_hours is 1 to 2000; end_date is not before start_date; latitude and longitude ranges; text lengths; role and status lists.
- Unique indexes: one active assignment for each OJT; one report for each OJT and week; one punch for each correction; one row for each op_id.
- Triggers: `touch_row` (version and change_seq), `check_assignment_roles`, `protect_punch` (append-only), `protect_audit` (read-only), `handle_new_user`, `audit_change`.
- RLS on all public tables (PostgreSQL Global Development Group, n.d.-b). The contract review and the Supabase security advisor check that no public table lacks RLS.


## 3.5 Transaction Design

The CRUD and ACID matrix (`docs/03-architecture/crud-acid-matrix.md`, reviewed 2026-12-05) is the source of Table 12. The group did not change that file for this report.

**Table 12.** *Transaction design (server)*

| Transaction | Steps | Failure / rollback rule | Isolation or concurrency concern |
|---|---|---|---|
| sync_push batch | For each operation (maximum 50): check op_id in processed_ops; apply; store the result. | Each operation runs in its own savepoint. A failed operation rolls back only itself. The next operations continue. | The same op_id sent twice, also at the same time, applies once (TC-CI-SYNC-01). |
| Report decision | Lock the report row; set status; approve the punches of the week; add a notification; add a report event. | One savepoint. All writes or none. | First decision wins. A second decision gets conflict (TC-CI-RPT-02, two parallel requests). |
| Correction approval | Lock the request row; set the decision; add the correction punch; add a notification. | One savepoint. | One correction makes one punch (unique index). Parallel approvals give one punch. |
| Audit entry | An AFTER trigger writes audit_logs in the same transaction. | Rolls back with the change. | Rows of audit_logs cannot be updated or deleted (trigger protect_audit). |
| Admin create user | Edge Function: create the Auth user, then change the profile row. | Two calls, not one transaction. If the second fails, an inactive account stays and the admin sees profile_update_failed. | Accepted gap (CRUD and ACID matrix, section 3.1). TC-CI-ADM-01 'no partial user' was not run in full. |

**Describe.** Table 12 shows five server transactions.
**Analyze.** Four use savepoints and row locks. The admin create-user flow is the exception, because it crosses Auth and the database.
**Interpret.** Savepoints make each operation independent, so one bad record does not block the sync of a whole phone. Row locks and unique indexes give a single winner under concurrency.
**Judge.** Atomicity and isolation are tested for the sync, report and correction paths (L2). The admin flow has a documented gap.


## 3.6 Test Data Design and Provenance

**Table 13.** *Datasets used in this report*

| Dataset | Origin / permission | Row count | Generation or cleaning process | Evidence |
|---|---|---|---|---|
| IM lab operational data (im_lab) | Synthetic. No real student data. | 89,547 rows in 10 tables, load time 1.7 s | 10-generate-dataset.sql on the 11 real migrations plus a compatibility shim; 7 integrity checks gave 0 violations | E-DATA-01 |
| Warehouse (schema dw) | Derived from im_lab by dw.run_etl() | dim_date 730; dim_ojt 450; dim_company 30; dim_batch 3; dim_facilitator 25; fact_attendance_day 28,956; fact_weekly_report 6,150 | Incremental ETL, one transaction | E-ETL-01 |
| Cloud seed (ojt-dtr-dev) | Synthetic seed users and rows | A few users and rows per role | supabase/seed.sql | E-DB-04 |

The lab data have this distribution: time in at hour 07 for 59.6% of days, at hour 08 for 40.4%, and later for 0.0%; 0.74% of punches are flagged as doubtful; the median OJT has 138 punches; punch dates run from 2026-06-01 to 2026-12-04 over 131 distinct dates; reports are 4,971 approved (85.4%), 454 returned, 309 draft and 85 submitted. A compatibility shim (`00-compat-plain-postgres.sql`) replaces the Supabase roles and the auth schema so that the real migrations run on plain PostgreSQL.

**Describe.** Table 13 lists three datasets. The lab data have 89,547 rows, which is above the 10,000-row minimum of the course.
**Analyze.** The distribution has a clear early-morning shape and a small share of faults, which a real batch would also show. Attachments, devices and processed_ops have no lab rows.
**Interpret.** Synthetic data give repeatable timings. They do not prove how real students behave, so the BI findings in section 9 describe the generator, not people.
**Judge.** The data are fit for performance and ETL tests. They are not fit for conclusions about student behavior. The earlier commit message says about 93,000 rows; the check file says 89,547, and this report uses 89,547.


## 3.7 Database Build and Version Control

The database is built only from SQL migrations in `system/backend/supabase/migrations/`. There are 11 files (E-DB-01). Table 14 lists them.

**Table 14.** *Migration files*

| File (date and name) | Content |
|---|---|
| 20261025134548_core_schema | Schemas public, private, ops; 12 data tables and processed_ops; checks; triggers; RLS; helper functions |
| 20261025134615_restrict_anon_functions | Remove function rights from the anon role |
| 20261026070655_sync_functions | sync_push, sync_pull, change_seq, server epoch |
| 20261026071035_strict_time_format | Accept only ISO 8601 times (fix of DEF-008) |
| 20261026080316_attachments_storage | Storage bucket and policies for photos |
| 20261030120000_s3_reports_corrections | Report events, correction requests, notifications fields, report photos |
| 20261108120000_s3_admin | Admin policies and functions: users, companies, batches, assignments, admin_dashboard() |
| 20261125120000_s4_export | admin_export_reports (CSV export, FR-EXP-03) |
| 20261125130000_def019_rls_speed | readable_ojt_ids() set function (fix of DEF-019) |
| 20261125140000_s4_integrity | Device ID length checks; append-only trigger also guards id and deleted_at; null checks in heartbeat and export |
| 20261205120000_s4_profile_contact | Contact number sync (FR-PROF-02) |

**Describe.** Table 14 lists 11 migrations in time order.
**Analyze.** The first migration holds the whole base model. Later ones add sync, reports, admin features and fixes.
**Interpret.** Two migrations are fixes made after tests found a problem (DEF-008, DEF-019). This shows that the tests changed the schema.
**Judge.** Git history is the version control (77 commits on the branch from 2026-10-25 to 2026-12-05). The seed file and the migrations are in the repository, so a clean database can be rebuilt (Appendix A).


# 4. Application Implementation (Mobile App and Admin Web)

The template names this section 'Web Application Implementation'. LogBound has two clients: an Android app for the OJT and the facilitator, and a web app for the admin. This section covers both.


## 4.1 Functional Modules and Status

Status words: **Implemented** (code exists and the recorded tests pass at the level shown), **Partly implemented**, **Not implemented**, **Not applicable**. 'Implemented' does not mean that a person tested it on a real phone. No real phone test exists (section 11).

**Table 15.** *Functional modules and status*

| Module | Business function | User role | Status and reason | Proof |
|---|---|---|---|---|
| AUTH (7 FR) | Login, role modules, offline start, logout caution, password change and reset | O, F, A | Implemented | TC-U-AUTH-01, 02, 04; TC-CI-AUTH-01, 03; TC-SI-AUTH-01, 02 pass (E-TEST-01) |
| PROF (2 FR) | Profile and assignment; contact number change | O, F | Partly implemented: contact number done (D-82); profile photo change not built (FR-PROF-02 is Could) | TC-ST-OJT-05 part pass: unit and L2 tests pass, device run not done |
| DTR (11 FR) | Time in and out, location, photo, hours, history, flags | O, F | Implemented | TC-SI-SYNC-01 to 07 pass; TC-ST-OJT-01 pass; camera on a device not run |
| COR (3 FR) | Correction request and decision; original punch kept | O, F | Implemented | TC-SI-COR-01 pass; TC-CI-AUD-01 pass |
| RPT (8 FR) | Weekly report, photos, submit, approve or return, history | O, F | Implemented | TC-CI-RPT-01, 02; TC-SI-RPT-01 pass; TC-ST-OJT-02 (offline photos, PDF share) not run |
| MON (4 FR) | Progress, OJT list, admin dashboard and filters | O, F, A | Implemented | TC-U-MON-01; TC-ST-FAC-01; TC-ST-ADM-01 pass |
| NOTI-01, 02, 05 | Local reminders; notification list | O, F | Implemented (local reminders have 13 unit tests) | TC-SI-NOTI-01 part pass; device run not done |
| NOTI-03, 04 | Push notifications | O, F | Not implemented: deferred by D-77. The devices table and the push plugin exist and are not used. | Waived (D-77) |
| EXP (3 FR) | DTR and report PDF; admin CSV | O, A | Implemented | TC-CI-EXP-01, 02 part pass: unit and L2 pass; not opened in a PDF reader or Excel |
| ADM (6 FR) | Users, companies, batches, assignments, company settings, CSV import | A | Implemented | TC-CI-ADM-01; TC-ST-ADM-01, 02 pass; TC-CI-ADM-02 part pass (server part not run) |
| AUD (2 FR) | Audit entries; audit log page | All, A | Implemented | TC-CI-AUD-01 pass |
| SYNC (8 FR) | Local-first save, automatic and manual sync, exactly-once, sync issues, status | O, F | Implemented | TC-CI-SYNC-01 to 04; TC-SI-SYNC-01 to 07 pass |
| Admin hosting | Public static host for the admin web app | A | Not implemented: runs with ng serve only | None |
| Production project | ojt-dtr-prod | All | Not implemented (S5 not done) | None |

**Describe.** Table 15 gives a status for 11 modules and two deployment items.
**Analyze.** Nine modules are Implemented. Two are Partly implemented (PROF, NOTI). Push, admin hosting and the production project are Not implemented. No module failed a recorded test.
**Interpret.** The offline core (DTR, COR, RPT, SYNC) has the strongest proof because device tests ran on an emulator. The admin and export modules rely on unit and L2 tests.
**Judge.** The functional scope is largely met. The S4 gate did not pass on 2026-12-05 because quality tests are missing (section 11.5). The functional gaps are small and are disclosed.


## 4.2 Key User Workflows

Figure 3 shows two sequences. Part (a) is an OJT who punches in with no network and syncs later. Part (b) is a weekly report from submit to approval.

**Figure 3.** *User sequence diagrams: (a) offline punch and sync; (b) report approval*

![(a) OJT time in offline, then sync](figures/fig03a-workflow-ojt-sync.png)

![(b) Weekly report submit and approval](figures/fig03b-workflow-report-approval.png)

**Describe.** Figure 3 shows the phone, the local SQLite database, the outbox and Supabase.
**Analyze.** In (a) the phone saves the punch and the outbox record in one local transaction. The server checks op_id and applies the punch once. In (b) the facilitator's decision is one server transaction that also approves the punches of the week.
**Interpret.** The local-first save is why the app works offline. The op_id check is why a retry cannot make a duplicate.
**Judge.** The sequences match the code and tests (TC-SI-SYNC-01, TC-CI-RPT-01). They omit error paths, which Table 16 and section 11 cover.

**Table 16.** *Workflow steps and database effect*

| Step | User action | System response | Database effect |
|---|---|---|---|
| 1 | OJT taps Time in with no network | Shows the punch with status 'pending'. Uses device time, zone and device ID. Location and photo are optional by company setting. | Local SQLite: INSERT punch and outbox operation in one transaction |
| 2 | Network returns (or app opens, 5 min timer, pull-to-refresh) | Sync starts. Sends up to 50 operations. | sync_push: for each operation check processed_ops, INSERT punch, INSERT processed_ops |
| 3 | None | App removes the operation. Shows 'synced'. A rejected operation goes to the Sync issues screen. | Local: DELETE outbox row, UPDATE punch with server copy |
| 4 | OJT submits the weekly report | Report status becomes submitted. A notification is made for the facilitator. | INSERT report_event 'submit'; UPDATE report status; INSERT notification; audit trigger |
| 5 | Facilitator approves or returns the report | Status becomes approved or returned. Punches of the week become approved. | One savepoint: row lock, UPDATE report, UPDATE punches, INSERT report_event, INSERT notification, INSERT audit_logs |

**Describe.** Table 16 lists five steps with their database effect.
**Analyze.** Steps 1 to 3 are one capture-and-sync cycle. Steps 4 and 5 are the review cycle.
**Interpret.** Each user action maps to one transaction. This makes failures easy to isolate and to test.
**Judge.** The table agrees with the CRUD and ACID matrix and the sync design (E-DB-02).


## 4.3 API and Business Rules

**Table 17.** *Server actions and business rules (api-contract.md)*

| Endpoint or action | Input | Access role | Validation / business rule | Response |
|---|---|---|---|---|
| rpc sync_push | Array of operations with op_id, entity, data, base_version (max 50) | O, F (admin and anon refused) | Each operation in a savepoint. Strict ISO 8601 times. Owner and scope checks. Version check for updates. Each op_id applied once. | One result for each operation in order: applied, duplicate, conflict or rejected with a cause |
| rpc sync_pull | Cursor, epoch, page size | O, F | SECURITY INVOKER, so RLS gives the scope. Holds back rows of the last 2 s. Unknown epoch gives epoch_changed and cursor 0. Soft-deleted rows come as tombstones. | Pages of changes with the next cursor |
| Edge Function admin-users (create, update, activate, deactivate, reset_password) | Email, name, role, contact number or user ID | Admin only | Role check. Self-deactivation refused. Clear error codes for bad input. Ended session gives 401 session_ended. Non-admin gives 403 and no account is made. | JSON result or error code |
| rpc admin_export_reports | Batch ID | Admin only | Null batch gives error 22023. Unknown batch gives 0 rows. Rows agree with weekly_reports. | One row for each report |
| rpc admin_dashboard | None | Admin only | One row for each OJT with logged minutes that follow the pairing rule of the app (hours.ts). | Rows for the dashboard |
| rpc heartbeat, heartbeat_status | Source name and a secret; none | Keep-alive caller; admin | A wrong secret or an invalid source is refused. Non-admin sees 0 rows. | Row or status |
| Storage upload attachments/<owner>/<id>.jpg | JPEG file | O (own folder only) | JPEG only, 500 KB or less. No replace. The attachment record is applied only if the file exists. | Stored object |
| Auth token and logout | Email and password, or refresh token | All | Password of 8 or more characters. JWT life 900 s. Refresh token rotates; reuse of an old token is rejected. Logout revokes the refresh token. | Token pair or error |

**Describe.** Table 17 lists eight server actions.
**Analyze.** Two actions (sync_push and sync_pull) carry all mobile traffic. The rest serve the admin, the keep-alive and file upload.
**Interpret.** Rules sit in the database functions and policies, so every client gets the same checks.
**Judge.** The table follows `api-contract.md` and the L2 test names (E-SEC-02). The full contract has all 13 tables, policies and functions (TC-ST-Q-CO-02 pass).


## 4.4 Final Application Screens

No screenshot files exist in the repository. The UI prototype archive (`OJT-DTR-UI-Prototype-Pages.zip`) was not opened, and its file names show no image files. Figures 4 and 5 are therefore placeholders. The group must take the screenshots from the debug APK and the admin web app before it submits the report.

**Figure 4.** *OJT mobile view: DTR page with time in and sync status*

`[Screenshot: OJT DTR page of the Android app, after a time in while offline, showing the 'pending' sync badge]`

**Describe.** [Screenshot pending] The figure must show the DTR page with the Time in button, the network status bar and the sync badge of the new punch.
**Analyze.** [ ] The group must describe what the screenshot shows after it takes it.
**Interpret.** The design goal is two taps from Home to a saved punch (QR-FS-03). The emulator test measured 2 taps and a median of 898 ms for the confirmation (TC-ST-Q-PE-01).
**Judge.** [ ] Judgment waits for the screenshot. The measured claim in this paragraph comes from the S4 test report, not from the figure.

**Figure 5.** *Admin web reporting view: dashboard*

`[Screenshot: admin web dashboard at localhost:8100 with OJT counts by batch and company, late reports, and OJTs behind schedule (FR-MON-03)]`

**Describe.** [Screenshot pending] The figure must show the admin dashboard of FR-MON-03.
**Analyze.** [ ] The group must describe the numbers on the screenshot after it takes it.
**Interpret.** The dashboard reads admin_dashboard() and the lists with filters (FR-MON-04). axe found 0 violations on 7 admin pages at desktop width (TC-ST-Q-IC-02, 2026-11-25).
**Judge.** [ ] Judgment waits for the screenshot.


# 5. Advanced Database Security and Integrity


## 5.1 Protected Assets and Risks

**Table 18.** *Protected assets, threats and controls*

| Asset / data | Threat or failure | Impact | Control and test |
|---|---|---|---|
| Punch records | A user changes or deletes a punch | False hours; no evidence | Trigger protect_punch (append-only, D-05); no update or delete grant. TC-ST-Q-SE-04 |
| Data of another OJT | A user reads or writes rows of another OJT | Privacy loss; false records | RLS on all public tables; helper readable_ojt_ids(). TC-CI-ACL-01, 02 |
| Audit log | A user edits or deletes an audit entry | No accountability | Trigger protect_audit; no policy for write. TC-CI-AUD-01 |
| Accounts and roles | A non-admin makes an account or changes a role | Privilege escalation | Admin check in admin-users; no write policy for own role. TC-CI-ACL-03 |
| Photos | A user reads or uploads into the folder of another OJT | Privacy loss | Storage policies by owner folder and facilitator link. TC-CI-ACL-01 (files), TC-CI-FILE-01 |
| Sync operations | A resend or a parallel send makes a duplicate | Double hours | processed_ops with op_id as primary key. TC-CI-SYNC-01, TC-SI-SYNC-02 |
| Input values | A bad time word or a long text enters the database | Corrupt data | Strict time format; check constraints. TC-CI-SYNC-04 (DEF-008) |
| Database connection | Traffic disclosure | Credential and data loss | TLS 1.2+ by Supabase gateway. No TLS scan recorded (TC-ST-Q-SE-01 part pass) |
| Tokens on the device | Theft of a token from storage | Account takeover | Tokens in secure storage; web uses sessionStorage. TC-ST-Q-SE-03 pass by review |

**Describe.** Table 18 lists nine assets.
**Analyze.** Seven assets have an automatic test. Two (connection and device tokens) rely on platform defaults and a code review.
**Interpret.** The strongest controls are in the database (RLS, triggers, constraints). A broken client cannot bypass them.
**Judge.** The control set fits the risks of a small school system. No third-party penetration test was done.


## 5.2 Role-Based Access Control Matrix

**Table 19.** *Role-based access control matrix*

| Role | Read | Create / update | Delete / approve | Administrative actions |
|---|---|---|---|---|
| OJT | Own assignment, punches, reports, corrections, attachments, notifications, and the company and batch of its assignment | Through sync_push only: punches (append), report drafts, correction requests, photos, own contact number, notification read | No delete anywhere. Cannot approve. | None |
| Facilitator | Data of OJTs in its active assignments; peers' profiles | Through sync_push only: own contact number | Approves or returns reports; approves or rejects corrections (first decision wins) | None |
| Admin | All rows, including audit_logs | Companies, batches, assignments through the Data API; profiles through admin-users | No hard delete (deactivate, end assignment) | Create, update, activate, deactivate users; reset password; CSV import and export; dashboard |
| Anonymous (anon key) | 0 rows | None | None | None |

**Describe.** Table 19 gives four roles.
**Analyze.** Mobile roles have no direct table write grant. All their writes go through sync_push. The admin has no mobile access to sync functions.
**Interpret.** This gives one controlled write path for the app, so the rules are checked in one place.
**Judge.** The matrix agrees with the CRUD matrix of 2026-12-05 and the L2 tests. Admin changes of companies, batches and assignments have no version check: the last change wins.


## 5.3 Authentication, Authorization, and Encryption

**Table 20.** *Authentication, authorization and encryption controls*

| Control | Implemented method | Configuration / code reference | Verification |
|---|---|---|---|
| Password handling | Supabase Auth stores bcrypt hashes. Minimum 8 characters. Sign-up is off; the admin makes accounts. | config.toml; auth-settings.md | TC-U-AUTH-01 pass. Log review found no password (2026-11-25). |
| Session / token | JWT life 900 s. Refresh token rotation with reuse detection. Online logout revokes the session. Offline logout removes tokens from the device. | config.toml; AuthService | TC-U-AUTH-02, TC-CI-AUTH-01, 03 pass |
| Access checks | RLS policies; SECURITY INVOKER pull; role checks in functions; Edge Function admin check | Migrations 1, 3, 7, 9 | TC-CI-ACL-01 to 03 pass |
| Transport protection | HTTPS (TLS 1.2+) at the Supabase gateway. Plain HTTP only for local development. | Supabase managed | dev runs on HTTPS. No TLS check recorded (QR-SE-02 not measured). |
| Data encryption | Managed database storage: provider setting, not verified by group evidence. Local SQLite: not encrypted (QR-SE-10, Could); Android backup is off. Backup archive: GPG AES-256. | AndroidManifest (allowBackup false); backup.yml | Backup decrypt test passed 2026-10-26. Encryption at rest of the cloud database is not tested. |
| Brute-force limit | Auth sign-in rate limit on (D-22) | config.toml; tests-ratelimit/ | TC-U-AUTH-04 pass in S1 (separate suite, run by hand). Not run again in S4. |

**Describe.** Table 20 lists six controls.
**Analyze.** Four controls have a recorded test. Transport and cloud encryption depend on the provider. Local encryption is not used.
**Interpret.** A lost phone keeps its SQLite data readable by a person with root access. The app limits the harm by short JWT life and by secure token storage.
**Judge.** The authentication design meets QR-SE-03 and QR-SE-04. The group does not claim encryption at rest for the cloud database or the phone.


## 5.4 Audit Logging and Integrity

The trigger function `audit_change` writes one row in `audit_logs` for each approval, return, rejection, correction, user change, assignment change, company change and correction punch (FR-AUD-01). The row has the actor ID, the action, the entity, the entity ID and the JSONB copies of the row before and after the change. The trigger runs in the same transaction as the change, so a rolled-back change leaves no audit row. The trigger `protect_audit` refuses UPDATE and DELETE. The admin reads the log in the web app and filters it (FR-AUD-02).

The L2 tests that check this are TC-CI-AUD-01 (a company change makes an entry with the actor, before and after data; no user can change or delete an entry) and TC-CI-ADM-01 (the audit entry of a user change has the calling admin as the actor). The JSONB columns are a log format. They are not a NoSQL design (section 10).


## 5.5 Security Test Results

All L2 tests ran on the local Supabase stack on 2026-12-05. The S4 test report records 137 of 138 L2 tests as passed. The one failure is the CORS OPTIONS test, which is not in Table 21. The console output of the run is not saved in the repository. The test source files are in `system/backend/tests/` (E-SEC-01).

**Table 21.** *Security and integrity test results*

| Test ID | Attempt / precondition | Expected result | Actual result | Status / evidence |
|---|---|---|---|---|
| TC-CI-ACL-01 | OJT ojt4 pushes a punch for ojt6; reads punches of ojt6 through the Data API; writes a punch directly | Rejected; 0 rows; write refused | Rejected; 0 rows; write refused | PASS; E-SEC-01 (sync.test.ts) |
| TC-CI-ACL-01 (files) | ojt4 uploads into the folder of ojt6; ojt6 and an unrelated facilitator read a photo of ojt4; the owner deletes a photo | Denied; the facilitator of ojt4 can read | As expected | PASS; E-SEC-01 (files.test.ts) |
| TC-CI-ACL-02 | After the admin moves ojt5 to fac2, fac1 reads ojt5 and pulls | fac1 reads nothing; the pull reports the change | As expected | PASS; E-SEC-01 (acl-move.test.ts) |
| TC-CI-ACL-03 | A mobile user inserts a company, batch or assignment; changes its own role; reads audit_logs | Refused; 0 audit rows | As expected | PASS; E-SEC-01 (acl-admin.test.ts) |
| TC-CI-ACL-03 | A non-admin calls admin-users; the anon key calls it and the tables | 403 and no account; 401 or 403; 0 rows | As expected | PASS; E-SEC-01 |
| TC-ST-Q-SE-04 | UPDATE or DELETE of a punch through the Data API; decision without or with a too long device ID | Refused; rejected | As expected | PASS; E-SEC-01 (reports-corrections.test.ts) |
| TC-CI-AUD-01 | A user changes or deletes an audit entry | Refused | Refused | PASS; E-SEC-01 |
| TC-CI-SYNC-04 (invalid input) | Device time 'yesterday' and other time words; batch of more than 50 operations; one bad operation in a batch | Bad input rejected; batch limit; next operations continue | As expected. DEF-008 fixed after this test found it. | PASS; E-SEC-01, defect log |
| TC-CI-SYNC-01 and TC-CI-RPT-02 (concurrency) | Same op_id twice at the same time; two report decisions or two approvals of one correction at the same time | One applied, one duplicate or conflict; one correction punch | As expected | PASS; E-SEC-01 |
| TC-CI-AUTH-01, 03; TC-U-AUTH-01, 02 | Wrong password; old refresh token; logout; password change; short password; JWT life | Rejected; old token refused; refresh token revoked; JWT 900 s or less | As expected | PASS; E-SEC-01 |
| TC-CI-FILE-01 | Photo over 500 KB; not JPEG; replace; wrong name; photo linked to another OJT's report | Rejected in each case | As expected | PASS; E-SEC-01 |
| TC-ST-Q-SE-01 (npm audit) | npm audit --omit=dev in frontend and backend | 0 high or critical | 0 vulnerabilities (2026-12-05). Advisor on dev: 0 errors (2026-11-25). | PART PASS; TLS check not done; S4 report |
| TC-ST-Q-SE-02 | Pattern scan of tracked files for JWT, key and token patterns | 0 hits | 0 hits. Only .env.example is tracked. | PART PASS; no dedicated scan tool; S4 report |

**Describe.** Table 21 lists 13 tests or test groups.
**Analyze.** Eleven pass in the L2 suite. Two (the npm audit and the secret scan) pass in part. Every attack case was refused as expected.
**Interpret.** The negative tests show that RLS, triggers and constraints block the actions that the threat table names. The invalid-input test found a real flaw (DEF-008), so the tests have value.
**Judge.** The access-control and integrity evidence is strong. It comes from automatic tests on the local stack, not from a penetration test. TC-ST-Q-SE-01 to 03 are not fully closed.


## 5.6 Security Findings and Gaps

- No TLS check is recorded. QR-SE-02 is 'not measured'.
- Encryption at rest of the managed database is a provider feature that the group did not verify. The local SQLite database is not encrypted (QR-SE-10, Could).
- There is no dedicated SQL-injection test. The migrations contain no dynamic SQL, and TC-CI-SYNC-04 sends invalid input. This is indirect evidence only.
- The Edge Function `create` has two steps, so a failure can leave an inactive account. The CRUD and ACID matrix accepts this limit.
- Two admins who change the same company, batch or assignment at the same time: the last change stays. The audit log records both.
- The login rate-limit test (TC-U-AUTH-04) ran in S1 only.
- The facilitator screen that downloads a photo is not built, although the storage policy allows it.


# 6. Query Optimization and Performance Tuning

This section covers the query tuning that the group ran on a lab database on 2026-12-05. The results are query execution times on local PostgreSQL. They are not API times and they did not run on the Supabase project. Section 6.3 also gives the application-level results of the S4 tests.


## 6.1 Performance Test Environment

**Table 22.** *Performance test environment*

| Item | Detail |
|---|---|
| Hardware | AMD Ryzen 7 5700X, 8 cores and 16 threads, 3.4 GHz; 31.9 GB RAM; Windows 11 Pro 10.0.26300 (64-bit). The PostgreSQL programs are on drive D:, a Kingston SNV2S1000G 1 TB NVMe SSD. The folder of the data files was not recorded. |
| Database software | PostgreSQL 17.8 on x86_64-windows (msvc-19.44.35222), portable build in D:\DevTools\pgsql, port 55432, database im_lab. No configuration change is recorded, so the default settings apply. |
| Tools | Python 3.14.6 (lab.py); Node v24.19.0 (dashboard and app tests). |
| Dataset | 89,547 rows in 10 tables: punches 57,919; weekly_reports 5,819; report_events 10,935; notifications 6,116; audit_logs 7,041; correction_requests 758; ojt_assignments 450; profiles 476; companies 30; batches 3. 450 OJTs, 30 companies, 131 punch dates. The 11 real migrations built the schema. |
| Query workload | Q-01 admin dashboard (logged minutes of each OJT); Q-02 audit log of one actor; Q-03 first time in of each OJT on one day. Each query serves a real function of the app. |
| Measurement method | EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) execution time (PostgreSQL Global Development Group, n.d.-c). 3 warm-up runs, then 20 measured runs, one client, same data. vacuum analyze before each state. The median is the summary value. Script: system/backend/im/lab.py (bench). Date: 2026-12-05. |

**Describe.** Table 22 states the machine, the software, the data and the method.
**Analyze.** The machine is a single desktop PC. One client ran each query, so there was no concurrency.
**Interpret.** The setup gives repeatable query timings. It does not show behavior under many users or on the Supabase Free plan hardware.
**Judge.** The method is valid for comparing before and after on the same machine. It is not valid for predicting the cloud times.


## 6.2 Baseline and Optimization Method

The script put the database in the baseline state (no new index, no materialized view). It ran `vacuum analyze`. It ran each query 3 times for warm-up and 20 times for the measure, and it saved the execution time of each run. It then applied one change, ran `analyze`, and measured again with the same data and the same runs. The text plan of the last run in each state is saved. The raw timings of all 120 data rows are in `E-PERF-04-raw-timings.csv`. The improvement is ((before - after) / before) x 100, the same formula for each query.

Q-01 needed two tries. The first change was a covering index on `punches (ojt_id, device_time, id)`. It gave **no gain (-0.3%)**: the query reads all punches, and the time is in the sort and the window function, not in the scan. The group recorded this first result only in a comment of `lab.py`. It did not keep the raw timings of that first try. The final change is a materialized view `public.ojt_logged_minutes` with a unique index on `ojt_id`.


## 6.3 Performance Comparison Results

**Table 23.** *Query timing before and after tuning (milliseconds, median of 20 runs)*

| Query ID / purpose | Rows returned | Before (ms) | After (ms) | Change (%) | Evidence |
|---|---|---|---|---|---|
| Q-01 / admin dashboard: logged minutes of each active OJT (FR-MON-03) | 450 | 97.876 (95.534 to 115.742) | 0.072 (0.070 to 0.094) | -99.9 (faster) | E-PERF-01, E-PERF-04 |
| Q-02 / audit log of one actor and entity in a date range, newest first, limit 50 (FR-AUD-02) | 50 | 1.071 (0.936 to 1.192) | 0.262 (0.222 to 0.282) | -75.6 (faster) | E-PERF-02, E-PERF-04 |
| Q-03 / first time in of each OJT for one day (FR-MON-02) | 131 | 8.838 (8.635 to 9.065) | 0.252 (0.213 to 0.477) | -97.2 (faster) | E-PERF-03, E-PERF-04 |

*Change = ((before - after) / before) x 100. Ranges show the minimum and maximum of the 20 runs. No query got slower.*

**Describe.** Table 23 shows median times for three queries.
**Analyze.** All three queries got faster. Q-01 went from 97.9 ms to 0.07 ms. Q-02 and Q-03 improved by 75.6% and 97.2%. The after-ranges do not overlap the before-ranges, so the gain is clear in this run.
**Interpret.** Q-01 gained because the view stores the result. The gain has a price: the view must be refreshed. `refresh materialized view concurrently` took a median of 167.9 ms over 5 runs. Q-02 and Q-03 gained from an index and pay a small write cost that the group did not measure for these two indexes.
**Judge.** The results prove that the tuning works on this dataset and machine. The Q-01 view exists only in the lab database. It is not in the app migrations, so the app's admin_dashboard() still runs the live query. The first covering-index try failed and is disclosed.

Table 24 gives the application-level results from the S4 tests. They ran on the Supabase dev project or the local stack and an emulator.

**Table 24.** *Application-level performance results (S4 test report)*

| Test | Method | Target | Result | Date and evidence |
|---|---|---|---|---|
| TC-ST-Q-PE-03 (before DEF-019) | dev, 20 virtual users, ops/load-test.mjs; list of punches | p95 800 ms or less | p95 4.3 s | 2026-11-25; defect log DEF-019 |
| TC-ST-Q-PE-03 (after DEF-019) | Same script after migration def019_rls_speed (readable_ojt_ids()) | p95 800 ms or less; error rate under 1% | p95 456 ms; 0 errors. Punch list 41 to 45 ms (was 415 to 737 ms). | 2026-11-25; S4 report |
| TC-ST-Q-PE-04 (before fix) | Emulator, 102 changes in the outbox, network returns | 30 s or less | About 34 s | 2026-11-25; DEF-020 |
| TC-ST-Q-PE-04 (after fix) | Same, 105 changes | 30 s or less | About 6.7 s | 2026-11-25; DEF-020, D-80 |
| TC-ST-Q-PE-01 | Emulator, 10 offline time-ins | 1 s or less; 2 taps or fewer | 886 to 936 ms, median 898 ms; 2 taps. Real phone not measured. | 2026-11-10; S4 report |

**Describe.** Table 24 gives five application-level results.
**Analyze.** Two defects (DEF-019 and DEF-020) moved the results from failing to passing. The 20-user p95 fell by a factor of about 9.4, and the sync time fell from 34 s to 6.7 s.
**Interpret.** The DEF-019 cause was a row-level function call in the RLS policies. This kind of fault appears only under load, so the load test was necessary.
**Judge.** Both targets are met on the dev project and the emulator. QR-PE-01 has a small margin (898 ms of 1000 ms) and no real phone result.


## 6.4 Execution Plan Analysis

**Table 25.** *Execution plan analysis*

| Query | Baseline plan issue | Change applied | Observed plan difference | Explanation |
|---|---|---|---|---|
| Q-01 | Seq Scans on punches, Hash Anti and Hash Semi joins, Sort of 5,137 kB, WindowAgg; 2,481 buffers | First try: covering index (ojt_id, device_time, id), no gain (-0.3%). Final: materialized view with unique index on ojt_id | Seq Scan on the small view of 450 rows | The query needs every punch of every OJT. An index cannot avoid the sort and the window. Storing the result removes the work. |
| Q-02 | Seq Scan on audit_logs; 6,929 rows removed by the filter; 136 buffers | CREATE INDEX audit_logs_actor_time_idx ON audit_logs (actor_id, entity, created_at DESC) | Bitmap Index Scan; 21 buffers | The index matches the equality filters and the sort order, so far fewer pages are read. |
| Q-03 | Seq Scan on punches; 57,785 rows removed; 1,233 buffers | CREATE INDEX punches_device_time_idx ON punches (device_time) | Index Scan; 15 buffers | The day filter is a narrow range of device_time. The index reads only that range. |

**Describe.** Table 25 compares the plans in three queries.
**Analyze.** Two queries changed from a sequential scan to an index scan. Buffer reads fell from 136 to 21 (Q-02) and from 1,233 to 15 (Q-03). Q-01 changed from heavy work to a read of a small stored table.
**Interpret.** The fall in buffer reads explains the fall in time. For Q-01 the plan shows why the first index failed: the cost is in sort and window work.
**Judge.** The plan changes agree with the timings. Appendix C has the full SQL and the plans' evidence paths.


## 6.5 Interpretation

Three lessons come from the lab. First, the right fix depends on the plan: an index helps a selective filter (Q-02, Q-03) and does not help a query that must read every row (Q-01). Second, a stored result trades read time for freshness and refresh cost. A refresh of 167.9 ms is small for the lab, but the app must decide how often to refresh. Third, the app-level load test found a bigger problem (DEF-019) than the lab tuning, so lab queries do not replace a load test.

Limits: one client; one machine; synthetic data; the lab database is plain PostgreSQL, not Supabase. The write cost of the Q-02 and Q-03 indexes is not measured. These indexes and the view are not in the app migrations. The group did not apply them to the app, because no requirement asks for it (rule 11 of AGENTS.md).


# 7. High Availability and Disaster Recovery


## 7.1 Replication or Failover Topology

The Supabase Free plan has **no read replica and no failover**. The project has one PostgreSQL node. The group therefore did not build or test replication. Figure 6 shows what exists instead: a weekly logical backup to GitHub, a restore path, and the replicas that live on the phones.

**Figure 6.** *Backup and recovery topology (no server replica)*

![Backup and recovery topology (no server replica)](figures/fig06-backup-recovery.png)

**Describe.** Figure 6 shows the primary node, the weekly backup job, the backup storage, the restore steps and the phone replicas.
**Analyze.** The backup path runs left to right. The restore path runs right to left. After a restore, the server gets a new epoch. Each phone then pulls from cursor 0 and sends its records of the last 30 days again (D-19).
**Interpret.** The phones give a second copy of recent data, so the RPO of the database backup is smaller in practice than the age of the backup. Photos in Storage are not in the backup (D-78).
**Judge.** The design is sensible for the Free plan. It is not high availability: a node failure stops the service until a person restores it.


## 7.2 Backup and Recovery Design

**Table 26.** *Backup and recovery design*

| Item | Implemented configuration |
|---|---|
| Backup type and schedule | Logical backup with `supabase db dump`: roles, schema (public, ops) and data (public, ops, auth). Workflow backup.yml, each Sunday 02:17 Manila (18:17 UTC Saturday). |
| Backup storage | tar archive encrypted with GPG AES-256 (passphrase in a repository secret). Stored as a pre-release of the private repository RN22345/ojt-dtr with tag backup-ojt-dtr-<project>-<UTC time>. The newest 8 are kept. |
| Restoration sequence | Runbook sections 5.2 (procedure B) and 6.3: download the newest backup; gpg -d; tar -xzf; python ops/prepare-restore.py (drops sessions, clears server_meta and settings); psql -1 with ON_ERROR_STOP on data-restore.sql; new server epoch. Target: a new Supabase project or the local stack. |
| Target RPO | Backup age 8 days or less (QR-RE-05). Phones resend the last 30 days after a new epoch (QR-RE-07, D-19). |
| Target RTO | Resume in 30 minutes and rebuild in 2 hours (QR-RE-07). |
| Not covered | Storage photos (D-78); the Supabase platform itself; the weekly backup is not tested on a restore to Supabase. |

**Describe.** Table 26 lists six design items.
**Analyze.** The backup is weekly, encrypted and kept 8 times. The restore path has scripts in the repository.
**Interpret.** A weekly backup means that the server copy can be 7 days old in the worst case. The phones reduce the loss, but only for records that still exist on a phone.
**Judge.** The design meets the backup part of QR-RE-05. It does not yet meet the test part: the group has not restored the Supabase backup.


## 7.3 Recovery and Availability Tests

**Table 27.** *Recovery and availability tests*

| Test ID | Failure or recovery action | Expected result | Actual result / time | Evidence |
|---|---|---|---|---|
| TC-DR-01 (lab) | pg_dump -Fc of im_lab; replace the database by an empty one; pg_restore | Equal row counts; pg_restore exit code 0 | Backup 1.3 s; restore 1.9 s; exit code 0; 5 table counts equal. PASS (lab only) | E-DR-01 |
| TC-ST-Q-RE-02 | Restore the encrypted backup of dev to a new database | Records recovered | NOT RUN. A decrypt test passed on 2026-10-26. | S4 test report |
| TC-ST-Q-RE-03 | Pause drill of the project | Resume in 30 min | WAIVED by the user (D-79) | Decision log |
| TC-ST-Q-RE-04 | Rebuild drill from git and the newest backup | Rebuild in 2 h or less | NOT RUN | S4 test report |
| TC-SI-SYNC-06 | Backend not reachable for 17 minutes | Zero loss; session kept | PASS on the emulator (2026-11-10) | S2 report; S4 report |
| TC-SI-SYNC-07 | Server epoch changes | App pulls from 0 and resends the last 30 days; no duplicate | PASS on the emulator | S2 report |
| TC-ST-Q-RE-05 | Keep-alive: newest heartbeat of both sources under 48 h | Pass | PASS at the S1, S2 and S3 gates (2026-11-10). S4: pending | S4 test report |
| TC-DR-02, TC-DR-03 | Stop the primary; check replica consistency | Not applicable | NOT APPLICABLE: no replica on the Free plan | None |

**Describe.** Table 27 lists eight tests.
**Analyze.** One lab restore passed. Two Supabase restore tests did not run. One was waived. Two tests of device recovery passed. Two replica tests do not apply.
**Interpret.** The lab restore proves the method (dump, empty target, restore, count check). It does not prove that the real backup of the dev project restores.
**Judge.** The recovery evidence is partial. QR-RE-05 is 'not met' in the S4 report, because the Supabase restore did not run.


## 7.4 Measured Recovery Performance

**Table 28.** *Measured recovery performance*

| Metric | Target | Observed | Pass / fail | Notes |
|---|---|---|---|---|
| Restore duration | Rebuild in 2 h or less (QR-RE-07) | Lab: 1.9 s for a 6,797,679 byte dump (create and pg_restore); backup 1.3 s | Lab pass; Supabase not measured | Lab data are 89,547 rows plus the warehouse. The lab has no network or auth step. |
| Service outage / RTO | Resume in 30 min | Not measured. Pause drill waived (D-79). | Not measured | No outage was caused on dev. |
| Data loss / RPO | Backup 8 days or less | Not measured. Lab restore lost 0 rows of the 5 tables compared. | Not measured on Supabase | The lab dump is a copy at one moment, not a failure with writes. |
| Replication lag | Not applicable | Not applicable | Not applicable | No replica |

**Describe.** Table 28 compares four metrics.
**Analyze.** Only the restore duration has a number, and it comes from the lab.
**Interpret.** The lab number shows that a 6.8 MB logical restore is fast. The real RTO also includes the download, decryption, a new Supabase project and the app reconnect.
**Judge.** The group must not state an RTO or RPO for the product. It states only the targets and the lab restore time.


## 7.5 Recovery Limitations

- The restore test ran on the lab database (plain PostgreSQL). It did not use the Supabase backup, Supabase roles, Auth or Storage.
- Photos are not in the backup (D-78). A restore loses photos that no phone holds.
- The Free plan has no point-in-time recovery and no read replica.
- The backup passphrase belongs to the user. An agent cannot run the dev restore alone.
- The production project does not exist, so no production recovery exists.


# 8. Cloud and Distributed Database Implementation

This section separates two ideas. **Cloud-hosted** means that a provider runs the database for the group. **Distributed** means that data and work spread over more than one node. LogBound is cloud-hosted. It is distributed only in the sense that every phone holds a replica. It has no distributed server database.


## 8.1 Deployment Model and Justification

**Table 29.** *Deployment model*

| Question | Answer |
|---|---|
| What runs where? | The server side runs on the Supabase Free plan, project ojt-dtr-dev, region Singapore: gateway, Auth, Data API, Edge Function, Storage and PostgreSQL 17. The Android app runs on the phone (tested on an emulator). The admin web app runs on the developer PC (ng serve, localhost:8100). The IM lab runs on a local PostgreSQL 17.8. CI and backup jobs run on GitHub Actions. |
| How many database nodes? | One cloud node (the primary, managed by Supabase) and one lab node. One SQLite replica for each phone. No read replica. |
| Cloud-hosted: what is it? | A single managed PostgreSQL instance in one region. The provider runs the host, the TLS endpoint and the platform updates. The Free plan gives no failover and no backup that the group controls. |
| Distributed: what is it? | Each phone holds a local SQLite replica and an outbox. Sync uses idempotent sync_push and a cursor-based sync_pull. Replicas converge: this is eventual consistency. There is no sharding, no multi-master server and no consensus protocol. |
| How is data protected in transit? | HTTPS with TLS 1.2 or later to the gateway (port 443). The dump job uses PostgreSQL over TLS on port 5432 to the session pooler. JWT in the Authorization header. No TLS scan was recorded. |
| How does the application connect? | The app uses the Supabase client with a project URL and the publishable (anon) key from environment files. Example (placeholders only): SUPABASE_URL=https://<project-ref>.supabase.co and SUPABASE_ANON_KEY=<publishable key>. Only .env.example is tracked. |

**Describe.** Table 29 answers six questions about hosting and distribution.
**Analyze.** The server is one node in the cloud. The distribution is in the phones: many replicas of per-user data.
**Interpret.** A phone replica gives offline use and a second copy of recent data. It does not give server availability. If the node fails, the phones queue changes and wait.
**Judge.** The group may call the system cloud-hosted and offline-first. It must not call the database a distributed database.


## 8.2 Final Deployment Diagram and Setup

**Figure 7.** *Final network and deployment diagram*

![Final network and deployment diagram](figures/fig07-network-deployment.png)

**Describe.** Figure 7 shows the phone, the developer PC, the Supabase cloud project, and GitHub and cron-job.org.
**Analyze.** Flows F1, F3, F6, F7 and F8 are drawn with their ports. The production project is a dashed box because it was not created.
**Interpret.** Only the phone and the developer PC talk to the cloud for users. The CI, keep-alive and backup jobs talk to it for operations.
**Judge.** The diagram shows the tested deployment (dev project, local stack, lab). The dashed box is the only proposed part. This follows the checklist rule that tested and proposed parts must be separate.

Setup summary: create the Supabase project; push the 11 migrations with the CLI; apply `seed.sql`; set the Auth settings of `config.toml`; deploy the Edge Function `admin-users`; set the repository secrets for CI, keep-alive and backup; run `ng serve` for the admin web and build the debug APK with Capacitor. Appendix A gives the commands.


## 8.3 Distribution or Scalability Test

The group did not use the template IDs TC-DIST-01 to 03. The project test IDs below are the distribution and availability tests that exist.

**Table 30.** *Distribution, availability and scalability tests*

| Test ID | Workload / method | Expected behavior | Observed metric | Evidence |
|---|---|---|---|---|
| TC-SI-SYNC-01 | Punch on the emulator; sync to the local stack | Punch reaches the server | Punch on the server in 1.8 to 2.4 s. PASS | S2 test report |
| TC-SI-SYNC-02 | 200 operations with 30% dropped requests and 10% HTTP 500 errors (fault injector) | Exactly 200 server records; zero duplicates | 200 of 200; zero duplicates. PASS (again 2026-11-10) | S2 and S4 reports |
| TC-SI-SYNC-03 | Stop the app during a sync, 10 times | Zero loss and zero duplicates after each restart | 10 of 10 pass | S2 and S4 reports |
| TC-SI-SYNC-05 | Device clock 2 hours ahead | Sync works; punches flagged as doubtful | Flag set; sync worked after DEF-012, DEF-013 fixes. PASS | Defect log |
| TC-SI-SYNC-06 | Server not reachable for 17 minutes | No loss; session kept; 'Server not reachable' shows | Zero loss; session kept. PASS | S4 report |
| TC-SI-SYNC-07 | Server epoch changes (restore case) | App pulls from cursor 0 and resends the last 30 days; no duplicate | PASS | S2 report |
| TC-CI-SYNC-01 (isolation) | Same op_id sent twice at the same time | Applied once | One applied, one duplicate. PASS | E-SEC-01 |
| TC-ST-Q-PE-03 | 20 virtual users, ops/load-test.mjs on dev | p95 800 ms or less | p95 456 ms; 0 errors after DEF-019 (4.3 s before) | Defect log; S4 report |
| TC-ST-Q-PE-04 | 105 queued changes after the network returns | 30 s or less | About 6.7 s | DEF-020 |

**Describe.** Table 30 lists nine tests.
**Analyze.** Eight pass and none fails. They test faults (drops, errors, stops, outages, a wrong clock, a new epoch) and a 20-user load.
**Interpret.** The tests show that the sync protocol tolerates faults and repeats, which is the core of the replica design. The load test shows the server layer holds 20 users after DEF-019.
**Judge.** The evidence supports the claims 'no duplicates' and 'works through faults' at emulator and dev scale. It does not support claims about hundreds of users, other regions or a multi-node database.


## 8.4 Availability, Consistency, and Limitations

- **Availability.** The cloud node has no failover. The Free plan pauses a project after 7 days with no activity. Two keep-alive sources (GitHub Actions and cron-job.org) send a heartbeat each day. The phones keep working while the server is down.
- **Consistency.** Each sync_push operation is atomic (savepoint). Replicas converge by cursor pull. For a report edit, a stale base_version gives a conflict that the phone shows. For decisions, the first decision wins. Only the profile contact number uses last-write-wins.
- **Limits.** One region. One node. No read replica. No sharding. No production project. No load test above 20 users. The capacity estimate in the network document is an estimate and was not re-measured.


# 9. Data Warehousing, ETL, and Business Intelligence

All warehouse and BI work ran on the lab database im_lab on 2026-12-05 (PostgreSQL 17.8). The data are synthetic. The warehouse is not part of the Supabase project and the app does not use it.


## 9.1 Business Questions and Metrics

**Table 31.** *Business questions, metrics and sources*

| Question ID | Management question | Metric / formula | Source |
|---|---|---|---|
| BI-01 | How many hours does each OJT log each week, by batch? Is the 40 h target met? | Sum of worked_minutes / 60 for each OJT and week, averaged for each batch (BI-V01) | fact_attendance_day, dim_date, dim_batch |
| BI-02 | Which host companies have the most OJTs behind schedule? | Behind = logged hours under 90% of expected hours (8 h for each workday of the batch up to 2026-12-04). Percent behind for each company, top 10, companies with 5 or more OJTs (BI-V02) | fact_attendance_day, dim_batch, dim_company |
| BI-03 | How long does each facilitator take to decide a report? | Average hours from first submit to the last approve or return (BI-V03) | fact_weekly_report, dim_facilitator |
| BI-04 | On which weekdays do OJTs arrive late? | Late = first time in after 08:15 Manila. Percent of OJT-days that are late, by weekday (BI-V04) | fact_attendance_day, dim_date |

**Describe.** Table 31 lists four questions that a coordinator needs to answer.
**Analyze.** Each question has a formula and a named source. The late limit (08:15) and the behind rule (90% of expected hours) are choices of the lab. They match the rule of admin_dashboard() for 'behind'.
**Interpret.** The questions support three decisions: whom to call (BI-02), which facilitator needs help (BI-03) and what to teach in orientation (BI-04).
**Judge.** The questions are useful and computable from the warehouse. The thresholds are not school policy. The group must confirm them before it uses the numbers.


## 9.2 Dimensional Model

**Figure 8.** *Star schema of the LogBound warehouse (two fact tables, conformed dimensions)*

![Star schema of the LogBound warehouse (two fact tables, conformed dimensions)](figures/fig08-star-schema.png)

**Table 32.** *Warehouse tables*

| Warehouse table | Type | Grain / key | Main fields | Rows |
|---|---|---|---|---|
| fact_attendance_day | Fact | One row for each OJT and each Manila calendar day with at least one time in (date_key, ojt_key) | sessions, worked_minutes, first_in_minute, is_late, open_sessions, doubtful_punches, corrected_punches; keys to 4 dimensions | 28,956 |
| fact_weekly_report | Fact | One row for each OJT and each full past week of its batch; a missing report is a row (week_date_key, ojt_key) | status, submitted_late, hours_to_decision, return_count | 6,150 |
| dim_date | Dimension | One row for each date, 2026-01-01 to 2027-12-31 | full_date, week start, month, ISO weekday, is_weekend | 730 |
| dim_ojt | Dimension | One row for each OJT | ojt_id, ojt_name, status | 450 |
| dim_company | Dimension | One row for each host company | company_name, city, photo_required, location_required | 30 |
| dim_batch | Dimension | One row for each batch | batch_name, start_date, end_date, required_hours | 3 |
| dim_facilitator | Dimension | One row for each facilitator | facilitator_id, facilitator_name | 25 |
| etl_runs, etl_rejects | Control | One row for each ETL run; one row for each rejected record | watermarks, counts, status; source table, ID, reason | 3 runs; 0 rejects |

**Describe.** Figure 8 and Table 32 show two fact tables around five dimensions.
**Analyze.** The dimensions are shared by both facts (conformed). They use SCD type 1: the ETL overwrites old values, so no history is kept. The date dimension covers two years.
**Interpret.** A star schema lets BI queries join one fact to small dimensions, which is simpler and faster than joins over the operational tables (Kimball & Ross, 2013).
**Judge.** The model fits the four questions. SCD type 1 means that a changed company name or facilitator name changes old reports too. This is acceptable for a school project and would not be for an audit.


## 9.3 ETL Pipeline

The function `dw.run_etl()` in `system/backend/im/40-warehouse.sql` is the ETL. One call is one transaction. A failure leaves the warehouse as it was.

**Table 33.** *ETL pipeline steps*

| Step | Input | Rule or action | Output / proof |
|---|---|---|---|
| Extract | public.profiles, companies, batches, punches, weekly_reports, report_events, ojt_assignments | Dimensions: upsert (SCD 1). Attendance: select OJT-days that have a punch with greatest(server_received_at, updated_at) after the last good watermark. Weekly reports: full reload. | Table etl_runs (watermark_from, watermark_to) |
| Transform | Effective punches of the selected OJTs | Drop a punch that a correction replaced. Order by device time. Pair each time in with the next time out in whole minutes. Use the Manila calendar day. Late if first time in is after 08:15. Count doubtful and corrected punches. | Temporary tables etl_eff, etl_pairs |
| Load | Prepared rows | Delete the reloaded OJT-days, then insert them again (idempotent). Truncate and insert the weekly report fact. | Fact tables; counts in etl_runs |
| Error handling | A day of an OJT with no active assignment | Quarantine the punch in etl_rejects with the reason 'no active assignment for the OJT'. The run status is 'ok' or the whole transaction rolls back. | etl_rejects (0 rows in these runs) |

**Table 34.** *ETL runs of 2026-12-05*

| Run | Condition | Days reloaded | Attendance rows | Report rows | Rejected | Time (ms) |
|---|---|---|---|---|---|---|
| 1 | Full load (watermark -infinity) | 28,955 | 28,955 | 6,150 | 0 | 1,242 (client 1,312) |
| 2 | No source change | 0 | 0 | 6,150 | 0 | 243 (client 312) |
| 3 | 2 new punches for 1 OJT | 1 | 1 | 6,150 | 0 | 267 (client 340) |

**Describe.** Table 33 and Table 34 describe the pipeline and three runs.
**Analyze.** Run 1 loaded 28,955 OJT-days. Run 2 changed nothing and took 243 ms. Run 3 reloaded one day after two new punches, in 267 ms. The weekly fact reloads in full each time (6,150 rows).
**Interpret.** The incremental rule works: only the changed OJT-day is reloaded. The no-change run proves idempotence. The full report reload is simple and is cheap at this size.
**Judge.** The ETL is correct on the tests that ran and is fast at this size. The rejects table was never used in these runs, so the quarantine path is not proven by a run.


## 9.4 ETL Data Quality and Reconciliation

**Table 35.** *ETL reconciliation results*

| Check ID | Rule | Source count / total | Warehouse count / total | Outcome |
|---|---|---|---|---|
| ETL-01 | OJT-day row count: distinct (OJT, Manila day) with a time in | 28,956 | 28,956 | PASS |
| ETL-02 | Total worked minutes (sum of paired sessions) | 14,613,712 | 14,613,712 | PASS |
| ETL-03 | Approved weekly reports in batch weeks | 4,971 | 4,971 | PASS |
| ETL-04 | Doubtful-time punches | 423 | 423 | PASS |
| ETL-05 | Duplicate fact keys (must be 0) | 0 | 0 | PASS |

**Describe.** Table 35 gives five checks run after the third ETL run (E-ETL-02).
**Analyze.** All five agree. The source and warehouse values are equal for counts, minutes, approved reports, doubtful punches and duplicate keys.
**Interpret.** The checks cover row counts, one sum, one status filter and one key rule. The 'source' side is computed again from the operational tables with a separate query, so it is an independent check of the pairing logic.
**Judge.** The warehouse is reconciled for the tested measures. The checks do not cover late flags or hours_to_decision, which BI-03 and BI-04 use.


## 9.5 Business Intelligence Dashboard

**Table 36.** *Dashboard visuals and interpretation (filter: all batches)*

| Visual ID | Chart / KPI | Business interpretation (synthetic data) | Evidence |
|---|---|---|---|
| KPI strip | 450 OJTs; 243,562 hours; 13.4% of days with a late time in; 80.8% of expected reports approved | Size and health of the lab batch set | E-BI-02 |
| BI-V01 | Weekly hours of each OJT by batch (line) | Weekly hours run at about 37 to 39 h against the 40 h target, with dips to about 30 h in some weeks. Decision: look at the weeks of the dips. | E-BI-01 (BI-V01-weekly-hours-*.png) |
| BI-V02 | Percent of OJTs behind schedule by host company, top 10 (bar) | Host Company 08 has 23.1% (3 of 13). Host Company 05 has 16.7%, 03 has 16.0%, and 01 has 14.0% (7 of 50). Decision: which host company to call first. | E-BI-01 (BI-V02-behind-by-company-*.png) |
| BI-V03 | Average hours to decision by facilitator (bar) | The slowest facilitator averages 64.4 h and the fastest 9.7 h. The 48 h line is in the figure. Decision: which facilitator needs help. | E-BI-01 (BI-V03-review-time-*.png) |
| BI-V04 | Late arrival rate by weekday (bar) | Monday has 18.5% late arrivals. Tuesday to Friday are about 12%. Decision: stress the time rule on Monday. | E-BI-01 (BI-V04-late-by-weekday-*.png) |

**Figure 9.** *BI dashboard of LogBound (all batches)*

![BI dashboard of LogBound (all batches)](figures/fig09-dashboard.png)

**Describe.** Figure 9 and Table 36 show a KPI strip and four visuals. The HTML dashboard also has filters for batch a, b and c (E-BI-02).
**Analyze.** The lab shows hours near the target, a few weak companies, a wide spread of review times (9.7 to 64.4 h) and more late arrivals on Monday.
**Interpret.** Each visual answers one question of Table 31 and supports one decision. The Monday effect and the slow-facilitator effect are the sharpest signals in the data.
**Judge.** These insights come from a data generator, not from students. They show that the dashboard can find such patterns. They are not findings about real people. The dashboard is descriptive and does not predict.


## 9.6 BI Findings and Limits

- The data are synthetic (89,547 operational rows). Every insight is a property of the generator.
- The dashboard is a static HTML file built by `bi_dashboard.py` from the lab warehouse. It is not connected to the live app.
- The late limit and the behind rule are lab choices.
- SCD type 1 keeps no history of changed names.


# 10. NoSQL and Emerging Database Technology


## 10.1 NoSQL Requirements and Data Model

**NoSQL is not implemented.** The group did not build a NoSQL component and has no NoSQL test result. Table 37 gives the reasons.

**Table 37.** *NoSQL status*

| Item | Report |
|---|---|
| Status | Not implemented. |
| NoSQL type / engine / version | None. Not applicable. |
| Records stored | None. |
| Why not | No requirement of the 59 FRs and 54 QRs needs a NoSQL store (rule 11 of AGENTS.md forbids work outside a requirement). All data have a fixed structure and need joins and transactions, which PostgreSQL gives. Supabase Free plan has no NoSQL service. A second database would add a second sync path, and the project uses free tiers only. |
| Close candidates | audit_logs.before_data and after_data are JSONB columns inside PostgreSQL. They hold a row copy for the audit log. They are a log note, not a NoSQL design, and the group does not count them as one. |


## 10.2 NoSQL Implementation and Tests

Not applicable. No TC-NOSQL test exists, because there is no NoSQL component.


## 10.3 Relational and NoSQL Comparison

The comparison below is a design analysis. The group did not measure any NoSQL system.

**Table 38.** *Relational and NoSQL comparison (analysis, not measured)*

| Criterion | Relational design (used) | NoSQL design (not used) | Decision / rationale |
|---|---|---|---|
| Data structure | Fixed tables with checks and foreign keys | Flexible documents | Relational: the data are structured and the rules need constraints. |
| Query needs | Joins and aggregates (dashboard, monitoring, export) | Fast key lookups | Relational: the queries of section 6 are joins and windows. |
| Consistency | ACID transactions; savepoints per sync operation | Often eventual or per-document | Relational: a report decision updates four tables at once. |
| Maintenance | One engine, one backup, one set of migrations | A second engine to run and sync | Relational: the group has no capacity for a second store. |

**Describe.** Table 38 compares four criteria.
**Analyze.** In each criterion the relational design fits the app. The NoSQL column is a reasoned comparison only.
**Interpret.** The strongest reason is transactional consistency across tables. The phone replica already covers the 'flexible local storage' case with SQLite.
**Judge.** The decision is sound for this scope. The group cannot claim NoSQL competence from this project.


## 10.4 Emerging Database Technology Prototype

The prototype tests a **BRIN index** (Block Range INdex) on `punches.device_time` in PostgreSQL 17.8. The `punches` table is append-only, and new rows arrive in time order, so the physical order matches the time order (correlation 0.979). BRIN suits this shape. The group compared it with a B-tree index on the same column and the same query (Q-03). BRIN is a feature of PostgreSQL, not a new product, so the group calls it an emerging technology for this project only in the sense of 'new to the team'. The plan is in E-TECH-01 (PostgreSQL Global Development Group, n.d.-a).

**Table 39.** *BRIN prototype*

| Field | Report |
|---|---|
| Technology / engine | BRIN index, PostgreSQL 17.8 (lab database im_lab) |
| Problem addressed | Size and write cost of a time index on an append-only table that will grow. |
| Prototype setup | 57,919 punches. Query Q-03 (first time in per OJT for one day, 131 rows). Index built on device_time. Same data and machine as section 6. Date 2026-12-05. |
| Baseline method | B-tree index punches_device_time_idx on the same column. |
| Measured result | B-tree: 876,544 bytes; build 103.9 ms; Q-03 median 0.248 ms (20 runs); insert of 2,000 rows 26.945 ms (median of 5 runs). BRIN: 24,576 bytes; build 104.1 ms; Q-03 median 0.498 ms; insert 25.358 ms. Size ratio 35.7. |
| Decision | Keep the B-tree in the lab result of Q-03. BRIN is a valid choice when index size matters more than a 2x slower read. |

**Describe.** Table 39 gives sizes and times for a B-tree and a BRIN index.
**Analyze.** BRIN is 35.7 times smaller (24,576 against 876,544 bytes). Its read is about 2 times slower (0.498 against 0.248 ms). Build time and insert time are about equal.
**Interpret.** BRIN stores only a min and max for each block range, so it is small. The plan reads 32 lossy heap blocks and rechecks rows, so it is slower. The size gain grows with the table.
**Judge.** At 57,919 rows both indexes are fast and the absolute gain is small. The result is a correct measure for this dataset. It does not show that BRIN is better for the app. The app does not use either index; they exist only in the lab.


# 11. System Integration, Testing, and Evaluation


## 11.1 Test Strategy

The project uses a bottom-up test approach (D-06). Level L1 tests units. Level L2 tests components against the database. Level L3 tests subsystems. Level L4 tests the whole system and the quality requirements. Level L5 is acceptance (S5). Test IDs use the codes U, CI, SI, ST and UAT. Each stage has a gate in the test plan (E-TEST-03). The group followed the same process with the lab tests of sections 6, 7 and 9.

Environments: frontend unit tests on the developer PC (Vitest through `ng test`); backend L2 tests (Vitest) on the local Supabase stack in Docker, and on the dev project in CI; device tests on the Android 15 emulator `ojt_dtr_api35`; axe on the admin web in Edge (desktop width); lab tests on local PostgreSQL 17.8. No real phone, no second tester and no Mac were available.

Automatic totals on 2026-12-05: frontend unit tests 316 of 316 pass in 33 files (the report author ran `ng test` again on this date). Backend L2 tests 137 of 138 pass on the local stack, as the S4 test report records. The one failure is the CORS OPTIONS test. The local gateway removes the header, and the test passed on the dev project before. The console output of the L2 run is not saved in the repository. Backend coverage is 92.7% of the rule items (76 of 82). Frontend line coverage is 81.1% (2026-11-25). `npm audit --omit=dev` gives 0 vulnerabilities in the frontend and the backend (2026-12-05).


## 11.2 Master Test Matrix

**Table 40.** *Master test matrix (project test IDs and lab test IDs)*

| Test ID | Component / requirement | Expected result | Actual result | Status | Evidence |
|---|---|---|---|---|---|
| L1 (many IDs) | Frontend units: hours, sync engine, outbox, local DB, reminders, PDF, CSV | All pass | 316 of 316 pass, 33 files, 2026-12-05 | PASS | E-TEST-02, S4 report |
| L2 (many IDs) | Backend: ACL, sync, auth, files, reports, admin, export | All pass | 137 of 138 pass. The failure is the CORS test on the local gateway. | PASS (1 environment failure) | E-SEC-01, S4 report |
| TC-CI-ACL-01 to 03 | QR-SE-01 access matrix | Denied actions refused | As expected | PASS | E-SEC-01 |
| TC-CI-SYNC-01 to 04 | FR-SYNC-05, QR-SE-05 | Idempotent; versions; invalid input refused | As expected | PASS | E-SEC-01 |
| TC-CI-AUD-01 | FR-AUD-01, QR-SE-07 | Audit complete and read-only | As expected | PASS | E-SEC-01 |
| TC-SI-SYNC-01 to 07 | FR-SYNC, QR-RE-03, 04, 08 | Sync with faults, stops, outage, clock, epoch | All as expected (section 8.3) | PASS | S2 and S4 reports |
| TC-SI-AUTH-01, 02; TC-ST-OJT-01, 03, 04 | Login; offline start; offline DTR; sync issues; logout caution | As specified | As expected; DEF-014, 016, 021 fixed after tests | PASS | S1 to S3 and S4 reports |
| TC-SI-RPT-01; TC-SI-COR-01; TC-ST-FAC-01; TC-ST-ADM-01, 02; TC-ST-ACC-01; TC-SI-FILE-01 | Reports; corrections; facilitator and admin cycles; account; photos | As specified | As expected | PASS | S3 and S4 reports |
| TC-ST-Q-PE-01 | QR-PE-01, QR-FS-03 | 1 s or less; 2 taps | Median 898 ms; 2 taps (emulator only) | PART PASS | S4 report |
| TC-ST-Q-PE-03; TC-ST-Q-PE-04 | QR-PE-03, QR-PE-04 | p95 800 ms or less; 30 s or less | 456 ms, 0 errors; 6.7 s | PASS | DEF-019, DEF-020 |
| TC-ST-Q-RE-01 | QR-RE-02 offline availability | 11 OJT routes work offline | 11 of 11 in airplane mode (2026-11-25) | PASS | S4 report |
| TC-ST-Q-RE-02; TC-ST-Q-RE-04 | QR-RE-05, QR-RE-07 restore and rebuild | Restore and rebuild of dev backup | Not run | NOT RUN | S4 report |
| TC-ST-Q-RE-03 | QR-RE-07, QR-RE-08 pause drill | Resume in 30 min | Waived (D-79) | WAIVED | Decision log |
| TC-ST-Q-SE-01, 02, 03, 04 | QR-SE-09, SE-02, SE-03, SE-05 | Scans clean; tokens in secure storage; integrity | SE-01, SE-02 part; SE-03, SE-04 pass | PART PASS / PASS | S4 report |
| TC-ST-Q-IC-01; TC-ST-Q-IC-02 | QR-IC-01, 02, 05 usability; QR-IC-03, 06, 07 accessibility | SUS 70 or more; axe zero | IC-01 not run. IC-02: axe 0 violations on 7 admin pages. | NOT RUN / PART PASS | S4 report |
| TC-ST-Q-MA-01 | QR-MA-01 to 05 | Lint 0 errors; coverage targets | Lint 0 errors; typecheck pass; backend 92.7%; frontend 81.1% | PASS | S4 report |
| TC-PERF-01 to 03 (lab Q-01 to Q-03) | Query tuning | Faster after the change | -99.9%, -75.6%, -97.2% (medians of 20 runs) | PASS | E-PERF-00 to 04 |
| TC-DR-01 (lab) | Backup and restore method | Equal row counts after restore | Restore 1.9 s; exit code 0; counts equal | PASS (lab only) | E-DR-01 |
| ETL-01 to 05 | Warehouse reconciliation | Source = warehouse | 5 of 5 equal | PASS | E-ETL-02 |
| TC-SEC, TC-DIST, TC-NOSQL (template IDs) | Not used in this project | Not applicable | Equivalent project tests are listed above | NOT APPLICABLE | None |

**Describe.** Table 40 lists 20 test groups from the unit level to the lab.
**Analyze.** Fourteen groups pass. Three rows have part or mixed results (PE-01, SE-01 to 04, IC-01 and 02). One row did not run (RE-02, RE-04), one was waived, and one row maps template IDs that the project does not use.
**Interpret.** The automatic and device tests of the core are strong. The quality tests that need people or phones (usability, real-phone speed, restore of the dev backup) are the gaps.
**Judge.** The system is well tested at the L1 to L4 level on an emulator. It is not accepted: the S4 gate did not pass on 2026-12-05 and L5 has not started.


## 11.3 Requirement-to-Test Traceability

**Table 41.** *Requirement-to-test traceability (selected requirements)*

| Requirement ID | Implementation location | Test IDs | Result |
|---|---|---|---|
| FR-DTR-01, 02, 03 | punch.repository.ts (local save); private push_punch in sync_push | TC-SI-SYNC-01; TC-CI-SYNC-01; TC-ST-OJT-01 | PASS |
| FR-SYNC-05 | sync_push, table processed_ops | TC-CI-SYNC-01; TC-SI-SYNC-02, 03 | PASS |
| FR-COR-03 | push_correction (correction punch, original kept) | TC-CI-AUD-01; TC-SI-COR-01; TC-U-COR-01 | PASS |
| FR-RPT-05, 07 | push_report_event (one savepoint) | TC-CI-RPT-01, 02; TC-SI-RPT-01 | PASS |
| FR-AUD-01 | trigger audit_change; trigger protect_audit | TC-CI-AUD-01 | PASS |
| FR-ADM-01 | Edge Function admin-users | TC-CI-ADM-01; TC-ST-ADM-01 | PASS (create is two steps) |
| FR-EXP-03 | admin_export_reports | TC-CI-EXP-02 | PART PASS (not opened in Excel) |
| FR-NOTI-03, 04 | Not built | TC-SI-NOTI-01 (push step) | WAIVED (D-77) |
| QR-SE-01, 05, 07 | RLS, constraints, triggers | TC-CI-ACL-01 to 03; TC-CI-SYNC-04; TC-CI-AUD-01 | PASS |
| QR-PE-03 | readable_ojt_ids() (def019 migration) | TC-ST-Q-PE-03 | PASS (456 ms) |
| QR-RE-03, 04 | Outbox and sync_push | TC-SI-SYNC-02, 03 | PASS |
| QR-RE-05 | backup.yml; ops/prepare-restore.py | TC-ST-Q-RE-02; TC-DR-01 (lab) | NOT MET (no Supabase restore) |

**Describe.** Table 41 links 12 requirement groups to code and tests.
**Analyze.** Ten groups pass, one passes in part, one is waived. QR-RE-05 is not met.
**Interpret.** Each Must requirement in this list maps to a function or a trigger and to at least one automatic test. The one failing item is a procedure that needs the user's passphrase.
**Judge.** The traceability is good for the core. The S4 report gives the full picture: of 54 quality requirements, 30 pass, 12 pass in part, 1 is pending, 1 is not met and 10 are not measured.


## 11.4 Defects and Corrective Actions

The defect log (`docs/05-testing/defect-log.md`) has 27 defects, DEF-001 to DEF-027. By severity: S1 1, S2 10, S3 9, S4 7. 26 are Closed. DEF-025 is Fixed in code and is not measured on a device. Table 42 shows the defects that had the most effect.

**Table 42.** *Selected defects and corrective actions*

| Defect ID | Observed problem | Severity | Correction / workaround | Final status |
|---|---|---|---|---|
| DEF-008 | sync_push accepted the device time 'yesterday' (a PostgreSQL cast accepts time words) | S2 | Migration strict_time_format: only ISO 8601 with a time zone | Closed |
| DEF-012, 013 | With the phone clock 2 h ahead, sync failed with 'permission denied' and the open session was wrong | S2 | Do not end the session on clock skew; the open session comes from the punch recorded last (D-51) | Closed |
| DEF-014 | Offline logout took 15 s and the page took taps | S2 | A request fails at once with no network (fetch wrapper) | Closed |
| DEF-016 | Offline app start showed a white screen for about 7.5 s | S3 | Use the local profile at once; check the server later | Closed |
| DEF-019 | 20-user p95 of the punch list was 4.3 s (target 800 ms): RLS function called for each row | S3 | Set function readable_ojt_ids() once for each query. p95 456 ms | Closed |
| DEF-020 | 102 queued changes needed about 34 s to sync | S2 | Batch the local calls; short tries after the network returns (D-80). 105 changes in 6.7 s | Closed |
| DEF-021 | Offline start with an expired token showed the login page | S1 | Open at once from the stored session | Closed |
| DEF-024 | One SQLite connection: a write ran inside another caller's transaction (isolation) | S2 | A serial queue runs writes and transactions one at a time | Closed |
| DEF-025 | Nine mobile controls were smaller than 48 dp (QR-IC-03) | S3 | Minimum 48 px in code | Fixed (not measured on a device) |

**Describe.** Table 42 shows nine of the 27 defects.
**Analyze.** Three are about offline and clock behavior (DEF-012 to 014, 021). Two are about speed (DEF-019, 020). One is about isolation (DEF-024). One is about input validation (DEF-008).
**Interpret.** The tests found real faults: a flaw that allowed time words, a 9x slow policy, and an isolation error in local storage. The first S1 defect was in an offline path, which is the core promise of the app.
**Judge.** The defect process works. Only DEF-025 is not closed. The S4 report also notes that about 20 smaller findings of a static audit were fixed with no DEF number; the project rule asks for a DEF entry for each defect.


## 11.5 Overall Acceptance Summary

**The S4 gate did not pass on 2026-12-05** (S4 test report, section 8). Of 29 S4 test cases: 9 pass, 13 pass in part, 6 did not run and 1 was waived. No test case failed. Five Must quality requirements have no result and no waiver (QR-IC-01, QR-IC-02, QR-FL-03, QR-SE-02 TLS part, QR-RE-05). Eleven more Must requirements have part results. Zero S1 and S2 defects are open. L5 acceptance (S5) has not started. The instructor can judge the offline core, the database controls and the lab work as measured. The group must not call the system release-ready.


# 12. Project Management and Team Contributions


## 12.1 Final Work Plan

**Table 43.** *Work plan: planned and actual dates*

| Milestone | Planned date | Actual date | Output / evidence | Status |
|---|---|---|---|---|
| S0 Plan and design (requirements, architecture, test plan, UI mood board) | 2026-10-21 to 2026-10-27 | Gate passed 2026-10-25 | S0 test report; docs/ | Done |
| S1 Foundation (Ionic app, Supabase schema, RLS, auth, keep-alive) | 2026-10-28 to 2026-11-03 | Gate passed 2026-11-10 | S1 test report; migrations | Done |
| S2 Offline core (DTR, sync, local DB) | 2026-11-04 to 2026-11-10 | Gate passed 2026-11-10 | S2 test report; TC-SI-SYNC | Done |
| S3 Reports, corrections, admin web | 2026-11-11 to 2026-11-14 (started 2026-10-30, D-65) | Gate passed 2026-11-10 | S3 test report | Done |
| S4 Completion and quality tests | 2026-11-15 to 2026-11-18 | Work on 2026-11-23 to 2026-12-05; gate not passed | S4 test report; defect log | In progress |
| S5 Release and documentation (prod project, hosting, APK, manuals) | 2026-11-19 to 2026-11-21 (due date moved to 2026-11-27, D-75) | Not started | None | Not done |
| IT EL5 lab: tuning, restore, ETL, BI, BRIN, this report | [ ] (no plan in the repository) | 2026-12-05 | docs/it-el5/ | Done |

**Describe.** Table 43 lists seven milestones.
**Analyze.** S0 to S3 gates passed by 2026-11-10. S4 is open after its planned end by about 17 days. S5 did not start, and the due date of D-75 passed.
**Interpret.** The early stages ran faster than planned (S3 started on 2026-10-30). The quality stage was slow because it needs people and devices that the group did not have.
**Judge.** The schedule slipped in the last two stages. The user must give a new due date (open issue DUE-02). The IT EL5 submission date is a placeholder.


## 12.2 Team Contributions

The team workbook `Cartalla - Logbound (filled).xlsx` has the role assignment, a task sheet with 46 rows and a version-control sheet. Table 44 shows the roles. The task sheet lists 22 tasks as Complete, 3 as On-Going and 20 as Not Started. Its status column is older than the repository: for example, the admin pages are marked Not Started and exist and pass tests in the repository. The report uses the repository for status and the workbook for who was assigned.

**Table 44.** *Team members and roles*

| Member | Assigned roles (workbook) | Verification by team |
|---|---|---|
| Cartalla, Jesse Aaron D. | Project Leader; planning and timeline; research; database architecture; development and deployment phase lead | [ ] |
| Ostonal, Erich | Planning; research and development; website backend developer; web inspector; web QA | [ ] |
| Garcia, John Kenneth | Planning; research and development; network architecture; website backend developer; web QA; documentation lead | [ ] |
| Guban, Carl Gian | Database architecture; implementation team | [ ] |
| Eusebio, Jane Frances | UI/UX; frontend developer; mobile QA | [ ] |
| Balansag, Clarisse | UI/UX; mobile QA | [ ] |
| Canaria, Maria Isabel | Design phase lead; network architecture; documentation team | [ ] |
| Magsalin, Kyle Christian | Frontend developer; mobile inspector; implementation team | [ ] |
| Samaniego, Jonard | Mobile backend developer; implementation team | [ ] |
| Dalawangbayan, Gomer | Mobile backend developer; testing phase lead; documentation team | [ ] |

**Describe.** Table 44 lists 10 members and their roles.
**Analyze.** Every member has at least one role. Six members hold backend or database roles. Two hold UI/UX roles. Three hold documentation roles.
**Interpret.** The role list shows what the team assigned. It does not show what each member did. The repository has one git author account, and the workbook's version-control sheet credits every commit to one name.
**Judge.** The group must confirm each member's contribution with its own record before it signs the integrity statement (the column 'Verification by team'). The report makes no claim about individual work.

AI assistance: the repository files `AGENTS.md`, `CLAUDE.md` and `.orchestra/` show that AI coding agents (Claude Code and OpenCode) helped to plan, write code, tests and documents, and to review. The group must say this in its own words in the integrity statement. This report and its figures were drafted with Claude Code from the repository evidence.


## 12.3 Risks, Decisions, and Change Control

**Table 45.** *Risks and decisions*

| Risk / decision | Impact | Mitigation or choice | Current state |
|---|---|---|---|
| Free plan pauses after 7 days idle | Service stops | Two keep-alive sources (D-45, D-73); pause drill waived (D-79) | Source A and B pass at S1 to S3 gates; S4 check pending |
| No real phone or test users | Quality targets not measured | Emulator tests; list of skipped tests in the S4 report | Open (S4-03) |
| Push notifications need FCM setup | FR-NOTI-03, 04 not built | Deferred (D-77); local reminders | Closed by decision |
| Photos not in the backup | Photos lost on a rebuild | Accepted (D-78) | Accepted |
| Schedule slip | S4 and S5 late | Due date moved (D-75) | Open (DUE-02) |
| Production project not created | No production deployment | Plan: create before S5 (D-40) | Open (ENV-01) |
| Query tuning only in the lab | App still runs the slow forms | Needs a requirement before a migration (AGENTS.md rule 11) | Open |

**Describe.** Table 45 lists seven risks and decisions.
**Analyze.** Three are accepted by decision. Four are open.
**Interpret.** The open risks are about people, devices and deployment. They are not about code.
**Judge.** The decision log (E-DEC-01) holds the approvals. The user, not the agents, accepts each waiver.


# 13. Discussion, Limitations, and Recommendations


## 13.1 Interpretation of Technical Results

**Security.** The negative tests show that the database blocks cross-user reads and writes, punch edits, audit edits and bad input. The sources are the L2 tests (137 of 138 pass). The tests prove behavior on the local stack and on dev. They do not prove that the managed platform encrypts data at rest or that TLS is configured as expected.

**Performance.** The lab tuning cut three query medians by 75.6% to 99.9%. The application-level load test found a bigger fault (DEF-019, 4.3 s to 456 ms). The lab result for Q-01 shows that an index is not always the fix: the covering index gave -0.3%, and a materialized view with a 167.9 ms refresh was needed.

**Recovery.** The lab restore proves the method (1.9 s, equal counts). The Supabase backup was not restored. The group cannot state an RTO or an RPO for the product.

**Cloud and distributed.** The cloud node did its purpose: it served 20 users at p95 456 ms and supported fault-tolerant sync. The distributed part is the set of phone replicas. There is no server distribution.

**ETL and NoSQL.** The ETL reconciles on 5 of 5 checks and reloads incrementally. The NoSQL requirement is not met, because the project has no requirement for it.


## 13.2 Requirements Not Fully Met

**Table 46.** *Requirements not fully met*

| Requirement | Final status | Reason | Impact | Next action |
|---|---|---|---|---|
| FR-NOTI-03, 04 | Not implemented | Push deferred (D-77) | No push messages; local reminders only | Set up FCM and the Edge Function |
| FR-PROF-02 (photo) | Partly implemented | Could requirement; contact number only (D-82) | Low | None needed |
| QR-RE-05 | Not met | Dev backup not restored | Recovery not proven | Restore the dev backup (needs passphrase) |
| QR-RE-07, QR-RE-08 | Partly met | Pause drill waived; rebuild not run | RTO unknown | Run the rebuild drill |
| QR-IC-01, 02, 05 | Not measured | No test users | Usability unknown | Run a test with 10 users |
| QR-PE-01, 02, 06 | Partly met or not measured | No real phone; no release APK run | Speed on a real phone unknown | Test on a phone |
| QR-IC-03, 06, 07 | Partly met | No device check of touch size, 200% font, TalkBack | Accessibility on a device unknown | Device run |
| QR-SE-02 | Not measured | No TLS check recorded | Transport claim rests on platform default | Run a TLS scan |
| QR-FL-03, QR-FL-05 | Not measured; partly met | No developer-setup.md; no Firefox, Safari, Android 11 | Portability unknown | Write the guide; test browsers |
| Template items: NoSQL; replica; failover; production; admin hosting | Not implemented | No requirement; Free plan; time | Fewer advanced items | See recommendations |

**Describe.** Table 46 lists ten groups of gaps.
**Analyze.** Six are quality tests that need people or devices. Two are deferred features. Two are infrastructure items.
**Interpret.** No gap comes from a failed test. They come from missing resources and from scope decisions.
**Judge.** The gaps lower the release readiness and the strength of the recovery claims. They do not weaken the core results.


## 13.3 Technical and Operational Limitations

- Test scale: 20 virtual users and one emulator. Lab data are synthetic and single-client.
- Platform: Android 15 emulator only. No real phone. No iOS.
- Security: no penetration test; no TLS scan; encryption at rest not verified; SQLite is not encrypted.
- Uptime: the Free plan pauses after 7 days idle. Two keep-alive sources reduce but do not remove the risk. No uptime measure exists.
- Dataset: synthetic (89,547 rows in the 10 operational tables, file E-DATA-01).
- Cost: free tiers only. No read replica, no point-in-time recovery.
- Manual operation: the dev restore needs the user's passphrase. The admin web runs on a developer PC.
- The IM lab uses plain PostgreSQL with a compatibility shim. Results do not transfer exactly to Supabase.


## 13.4 Recommendations

**Table 47.** *Recommendations in priority order*

| Priority | Action | Benefit | Prerequisite |
|---|---|---|---|
| 1 | Restore the dev backup to a new database and run the rebuild drill | Proves QR-RE-05 and measures RTO and RPO | Backup passphrase of the user |
| 2 | Run the app on a real Android phone: speed, camera, TalkBack, touch size | Closes the part results of QR-PE-01, IC-03, IC-06, SF-05 | A phone and the debug APK |
| 3 | Run a usability test with 10 users | Gives SUS and task results | 10 people and a task script |
| 4 | Create ojt-dtr-prod and deploy the admin web app | A real deployment | Decision of the user |
| 5 | Add a requirement for the Q-02 and Q-03 indexes (and decide on the Q-01 view), then a migration | Brings the lab gains into the app | A requirement; a refresh plan for the view |
| 6 | Run a TLS scan and verify encryption at rest with the provider | Closes QR-SE-02 | A scan tool |
| 7 | Build push notifications (FCM) | Closes FR-NOTI-03, 04 | FCM project; Edge Function |

**Describe.** Table 47 lists seven actions.
**Analyze.** Items 1 to 3 close open quality gaps. Items 4 and 5 move lab work and the deployment to the product. Items 6 and 7 close security and feature gaps.
**Interpret.** The order follows the S4 gate: the first three items are the Must requirements that have no result.
**Judge.** These are future work. The report states tested findings only in sections 5 to 11.


# 14. Conclusion

LogBound records DTR and weekly reports offline on an Android phone and syncs them with no duplicate to a Supabase PostgreSQL 17 database. The database has 13 tables in schema public and 3 in schema ops, with RLS, checks, an append-only punch table and a read-only audit log. The test record shows 316 of 316 frontend tests and 137 of 138 backend tests passing. The one failure is a local CORS case. The device tests on the emulator pass for sync with 30% drops and 10% server errors, 10 app stops and a 17-minute outage.

The IM lab on 89,547 synthetic rows shows three tuned queries (-99.9%, -75.6%, -97.2%), a lab restore of 1.9 s, a star schema with an incremental ETL that passes 5 of 5 reconciliation checks, a four-visual BI dashboard and a BRIN index that is 35.7 times smaller than a B-tree. The first attempt at Q-01 did not help (-0.3%) and the final change is a materialized view.

The group did not implement NoSQL, replication, push notifications, a production project or a public admin host. It did not restore the Supabase backup. It did not run usability or real-phone tests. The S4 gate did not pass on 2026-12-05. The system is a strong tested prototype of the offline core and the database controls. It is not release-ready.


# References

International Organization for Standardization & International Electrotechnical Commission. (2023). *ISO/IEC 25010:2023 Systems and software engineering - Systems and software Quality Requirements and Evaluation (SQuaRE) - Product quality model*. ISO.

Kimball, R., & Ross, M. (2013). *The data warehouse toolkit: The definitive guide to dimensional modeling* (3rd ed.). Wiley.

PostgreSQL Global Development Group. (n.d.-a). *PostgreSQL 17 documentation: Chapter 11, Indexes* (including BRIN indexes). https://www.postgresql.org/docs/17/indexes.html

PostgreSQL Global Development Group. (n.d.-b). *PostgreSQL 17 documentation: Row security policies*. https://www.postgresql.org/docs/17/ddl-rowsecurity.html

PostgreSQL Global Development Group. (n.d.-c). *PostgreSQL 17 documentation: EXPLAIN*. https://www.postgresql.org/docs/17/sql-explain.html

Supabase. (n.d.). *Supabase documentation: Row Level Security and Auth*. https://supabase.com/docs

Ionic. (n.d.). *Capacitor documentation*. https://capacitorjs.com/docs

World Wide Web Consortium. (2018). *Web Content Accessibility Guidelines (WCAG) 2.1*. https://www.w3.org/TR/WCAG21/

Brooke, J. (1996). SUS: A quick and dirty usability scale. In P. W. Jordan, B. Thomas, B. A. Weerdmeester, & I. L. McClelland (Eds.), *Usability evaluation in industry* (pp. 189-194). Taylor & Francis.

*The group did not open these links again for this draft. It must check each URL before it submits. The in-text citations are in sections 1.7, 3.4, 6.1, 9.2 and 10.4.*


# Appendix A. Reproducibility and Deployment Guide

These steps let another person install and test the system in a clean environment. They use only names of variables. No secret appears here.

**Table 48.** *Reproducibility guide*

| Step | Required information | Entry |
|---|---|---|
| A1 - Prerequisites | Operating system; versions; hardware / network | Windows 11 Pro. Node.js v24.19.0; npm. Docker Desktop (the local Supabase stack). Supabase CLI. Android Studio with the emulator image Android 15 (name ojt_dtr_api35). Python 3.14.6 and PostgreSQL 17.8 for the IM lab. Internet for the dev project. |
| A2 - Source download | Repository URL, branch, release tag | git clone https://github.com/RN22345/ojt-dtr.git (private; access needed). Branch claude/project-thread-lmyu3c. No release tag exists. |
| A3 - Configuration | Variable names and safe example values | Copy system/backend/.env.example to .env. Variables: SUPABASE_PROJECT_REF, SUPABASE_URL, SUPABASE_ANON_KEY (public by design), KEEPALIVE_SECRET, SEED_PASSWORD (dev and local only). Example: SUPABASE_URL=https://<project-ref>.supabase.co. Do not commit .env. Lab: IM_PGBIN (folder of the PostgreSQL programs) and IM_PGARGS (default -h 127.0.0.1 -p 55432 -U postgres). |
| A4 - Database build | Create schema, migrations, roles | Local: cd system/backend; supabase start; supabase db reset (applies the 11 files in supabase/migrations/ and seed.sql). Cloud dev: supabase link --project-ref <ref>; supabase db push. Deploy the Edge Function: supabase functions deploy admin-users. |
| A5 - Data seed | Data source, generation command, expected counts | Cloud and local: supabase/seed.sql (synthetic users of the three roles; password from SEED_PASSWORD). IM lab: python system/backend/im/lab.py setup. Expected: 11 migrations, 89,547 rows in 10 tables, 7 integrity checks with 0 violations. |
| A6 - Run the application | Start commands, ports | Admin web: cd system/frontend; npm install; npx ng serve --project app --port 8100. Android: npx ng build; npx cap sync android; open in Android Studio and run on the emulator, or use the debug APK from the apk.yml workflow. |
| A7 - Run the tests | Commands and expected results | Frontend: cd system/frontend; npx ng test --watch=false (expected 316 of 316). Backend L2: cd system/backend; npm test (expected 137 of 138 on the local stack; the CORS test fails there). Rate-limit suite: npm run test:ratelimit (run by hand). |
| A8 - Reproduce the IM lab | Commands and evidence files | cd system/backend/im; python lab.py setup; python lab.py bench; python lab.py brin; python lab.py etl; python lab.py backup; python lab.py bi. Evidence goes to docs/it-el5/evidence/. Do not point the script at dev or prod: it drops the databases im_lab and im_restore. |

*The group did not run the clean-environment install on a second computer. The steps come from the repository files and the commands that the group used. A new developer setup guide (developer-setup.md) does not exist yet (QR-FL-03 not measured).*


# Appendix B. Complete Data Dictionary

The dictionary lists the columns of the 13 public tables and the 3 ops tables from the 11 migrations. The row '(sync columns)' stands for the five columns version, created_at, updated_at, deleted_at and change_seq. The trigger touch_row sets version and change_seq.

**Table 49.** *Complete data dictionary*

| Table | Column | Type | Null? | Key / constraint | Description |
|---|---|---|---|---|---|
| profiles | id | uuid | No | PK; FK auth.users(id) on delete cascade | User ID. Same as the Auth user ID. |
| profiles | role | text | No | check ojt, facilitator, admin | Role of the user. |
| profiles | full_name | text | No | default ''; length 200 or less | Full name. |
| profiles | contact_no | text | Yes | check pattern ^[0-9+() -]{0,20}$ | Contact number (FR-PROF-02). |
| profiles | status | text | No | default active; check active, inactive | Account state. |
| profiles | (sync columns) | int, timestamptz, bigint | No (deleted_at: Yes) | version default 1; change_seq | version, created_at, updated_at, deleted_at, change_seq |
| companies | id | uuid | No | PK; default gen_random_uuid() | Company ID. |
| companies | name | text | No | length 1 to 200 | Company name. |
| companies | address | text | No | default ''; length 500 or less | Address. |
| companies | photo_required | boolean | No | default false | The punch needs a photo. |
| companies | location_required | boolean | No | default false | The punch needs a location. |
| companies | (sync columns) | int, timestamptz, bigint | No (deleted_at: Yes) | as profiles | version, created_at, updated_at, deleted_at, change_seq |
| batches | id | uuid | No | PK | Batch ID. |
| batches | name | text | No | length 1 to 100 | Batch name. |
| batches | start_date, end_date | date | No | check end_date >= start_date | Batch dates. |
| batches | required_hours | int | No | check 1 to 2000 | Hours that an OJT must finish. |
| batches | (sync columns) | int, timestamptz, bigint | No (deleted_at: Yes) | as profiles | version, created_at, updated_at, deleted_at, change_seq |
| ojt_assignments | id | uuid | No | PK | Assignment ID. |
| ojt_assignments | ojt_id | uuid | No | FK profiles(id); trigger check role = ojt | The OJT. |
| ojt_assignments | facilitator_id | uuid | No | FK profiles(id); check ojt_id <> facilitator_id | The facilitator. |
| ojt_assignments | company_id, batch_id | uuid | No | FK companies(id), batches(id) | Host company and batch. |
| ojt_assignments | active | boolean | No | default true; unique index: one active for each OJT | Current assignment. |
| ojt_assignments | (sync columns) | int, timestamptz, bigint | No (deleted_at: Yes) | as profiles | version, created_at, updated_at, deleted_at, change_seq |
| weekly_reports | id | uuid | No | PK | Report ID. |
| weekly_reports | ojt_id | uuid | No | FK profiles(id) | Author. |
| weekly_reports | week_start | date | No | check Monday; unique(ojt_id, week_start) | First day of the week. |
| weekly_reports | tasks_done, skills_learned, problems, next_plans | text | No | default ''; length 5000 or less | The four report sections. |
| weekly_reports | status | text | No | default draft; check draft, submitted, approved, returned | Review state. |
| weekly_reports | (sync columns) | int, timestamptz, bigint | No (deleted_at: Yes) | as profiles | version, created_at, updated_at, deleted_at, change_seq |
| attachments | id | uuid | No | PK | Attachment ID. |
| attachments | owner_id | uuid | No | FK profiles(id) | Owner of the photo. |
| attachments | report_id | uuid | Yes | FK weekly_reports(id) | Report link (null for a punch photo). |
| attachments | storage_key | text | No | length 1 to 500 | Object name <owner>/<id>.jpg. |
| attachments | size_bytes | int | No | check 1 to 512000 | Size, 500 KB or less. |
| attachments | (sync columns) | int, timestamptz, bigint | No (deleted_at: Yes) | as profiles | version, created_at, updated_at, deleted_at, change_seq |
| punches | id | uuid | No | PK | Punch ID. |
| punches | ojt_id | uuid | No | FK profiles(id) | The OJT. |
| punches | type | text | No | check in, out | Time in or time out. |
| punches | device_time, time_zone | timestamptz, text | No | time_zone length 1 to 64 | Time and zone on the phone. |
| punches | clock_offset_s | int | Yes | None | Clock difference to the server. |
| punches | server_received_at | timestamptz | No | default now() | Server receive time. |
| punches | lat, lng, accuracy_m | double, double, real | Yes | range checks; accuracy >= 0 | Location and accuracy. |
| punches | photo_id | uuid | Yes | FK attachments(id) | Selfie photo. |
| punches | device_id | text | No | length 1 to 200 | Device ID. |
| punches | corrects_punch_id | uuid | Yes | FK punches(id) | Original punch of a correction punch. |
| punches | correction_id | uuid | Yes | FK correction_requests(id); unique where not null (S3) | Request that made the punch. |
| punches | doubtful_time, approved | boolean | No | default false | Flags. |
| punches | (sync columns) | int, timestamptz, bigint | No (deleted_at: Yes) | trigger protect_punch (append-only) | version, created_at, updated_at, deleted_at, change_seq |
| correction_requests | id | uuid | No | PK | Request ID. |
| correction_requests | ojt_id | uuid | No | FK profiles(id) | Requester. |
| correction_requests | punch_id | uuid | Yes | FK punches(id); check (kind = change) = (punch_id not null) | Punch to change. |
| correction_requests | kind | text | No | check add, change | Add or change. |
| correction_requests | punch_type | text | Yes | check in, out; check (kind = add) = (punch_type not null) (S3) | Type of an added punch. |
| correction_requests | requested_time | timestamptz | No | None | New time. |
| correction_requests | reason | text | No | length 1 to 1000 | Reason. |
| correction_requests | status | text | No | default pending; check pending, approved, rejected | Decision state. |
| correction_requests | decided_by, decided_device_id, decided_at, remark | uuid, text, timestamptz, text | Yes | FK profiles(id); device ID length 1 to 200 (S4); remark 1000 or less | Decision data. |
| correction_requests | (sync columns) | int, timestamptz, bigint | No (deleted_at: Yes) | as profiles | version, created_at, updated_at, deleted_at, change_seq |
| report_events | id | uuid | No | PK | Event ID. |
| report_events | report_id, actor_id | uuid | No | FK weekly_reports(id), profiles(id) | Report and actor. |
| report_events | action | text | No | check submit, approve, return | Action. |
| report_events | device_id, remark | text | Yes | device ID length 1 to 200 (S4); remark 1000 or less | Device and remark. |
| report_events | (sync columns) | int, timestamptz, bigint | No (deleted_at: Yes) | as profiles | version, created_at, updated_at, deleted_at, change_seq |
| devices | id | uuid | No | PK | Device record ID (not used by the app). |
| devices | user_id | uuid | No | FK profiles(id) on delete cascade | Owner. |
| devices | platform, push_token | text | No; Yes | check android, ios, web; token 4096 or less | Platform and push token. |
| devices | created_at, updated_at | timestamptz | No | default now() | Times. |
| notifications | id | uuid | No | PK | Notification ID. |
| notifications | user_id | uuid | No | FK profiles(id) on delete cascade | Receiver. |
| notifications | type, title | text | No | length 1 to 50; 1 to 200 | Kind and title. |
| notifications | body, link | text | No; Yes | body 500 or less; link 200 or less (S3) | Text and in-app link. |
| notifications | read | boolean | No | default false | Read flag. |
| notifications | (sync columns) | int, timestamptz, bigint | No (deleted_at: Yes) | as profiles | version, created_at, updated_at, deleted_at, change_seq |
| audit_logs | id | uuid | No | PK | Entry ID. |
| audit_logs | actor_id | uuid | Yes | No FK, on purpose | User who made the change. |
| audit_logs | action, entity | text | No | None | What and where. |
| audit_logs | entity_id | uuid | Yes | None | Row ID. |
| audit_logs | before_data, after_data | jsonb | Yes | None | Row copy before and after. |
| audit_logs | created_at | timestamptz | No | default now(); trigger protect_audit (read-only) | Time. |
| processed_ops | op_id | uuid | No | PK | Operation ID from the phone. |
| processed_ops | user_id | uuid | No | No FK | Sender. |
| processed_ops | result, processed_at | text, timestamptz | No | None | Result and time. |
| ops.server_meta | id, epoch | int, uuid | No | PK id = 1; default gen_random_uuid() | Server epoch (changes after a restore). |
| ops.heartbeat | id, source, created_at | bigint, text, timestamptz | No | PK identity | Keep-alive rows. |
| ops.settings | key, value | text | No | PK key | Settings (for example the keep-alive secret name). |


# Appendix C. SQL Optimization Evidence Record

One record for each query. The SQL is the text that `system/backend/im/lab.py` ran on 2026-12-05. The text plans are in `docs/it-el5/evidence/performance/E-PERF-01-plans.txt` to `E-PERF-03-plans.txt`. The 120 raw timings (20 runs, before and after, for 3 queries) are in `E-PERF-04-raw-timings.csv`.


## C.1 Q-01 Administrator dashboard: logged minutes of each active OJT

```sql
with asg as (select a.ojt_id from public.ojt_assignments a where a.active and a.deleted_at is null),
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
refresh materialized view concurrently public.ojt_logged_minutes
```

**Table 50.** *Evidence record Q-01*

| Field | Value |
|---|---|
| Query ID and purpose | Q-01. Admin dashboard: logged minutes of each active OJT (FR-MON-03, admin_dashboard()). |
| Initial SQL | The query above (before the 'Final change' line). |
| Initial plan | E-PERF-01-plans.txt, section BEFORE: GroupAggregate over a subquery; WindowAgg; Sort (5,137 kB); Hash Anti Join and Hash Semi Join; Seq Scans on punches; 2,481 buffer hits. Median 97.876 ms. |
| Index / rewrite applied | First try (2026-12-05): covering index on punches (ojt_id, device_time, id). No gain (-0.3%). Reason: the query reads all punches, and the time is in the sort and the window. Only a code comment in lab.py records this try; the raw timings were not saved. Final: materialized view with a unique index on ojt_id. |
| Final plan | E-PERF-01-plans.txt, section AFTER: Seq Scan on public.ojt_logged_minutes (450 rows). Median 0.072 ms. |
| Timing method and runs | EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON); 3 warm-up and 20 measured runs; one client; vacuum analyze before each state. |
| Result | Before 97.876 ms (95.534 to 115.742). After 0.072 ms (0.070 to 0.094). Change -99.9%. |
| Write-side cost | refresh materialized view concurrently: median 167.9 ms of 5 runs (client time). The view must be refreshed when punches change. |
| Limits | The view exists in the lab database only, not in the app migrations. The app admin_dashboard() runs the live query. |
| Evidence IDs | E-PERF-01, E-PERF-04, E-LAB-01 |


## C.2 Q-02 Audit log by actor, entity and date range

```sql
select l.id, l.action, l.entity, l.entity_id, l.created_at from public.audit_logs l
where l.actor_id = (select id from public.profiles where role = 'facilitator' order by full_name limit 1)
  and l.entity = 'weekly_reports'
  and l.created_at >= timestamptz '2026-09-01 00:00+08' and l.created_at < timestamptz '2026-12-01 00:00+08'
order by l.created_at desc limit 50

-- Change:
create index audit_logs_actor_time_idx on public.audit_logs (actor_id, entity, created_at desc);
analyze public.audit_logs
```

**Table 51.** *Evidence record Q-02*

| Field | Value |
|---|---|
| Query ID and purpose | Q-02. Admin audit log: entries of one actor for one entity in a date range, newest first (FR-AUD-02). |
| Initial SQL | The query above (before the 'Change' line). |
| Initial plan | E-PERF-02-plans.txt: Seq Scan on audit_logs; 6,929 rows removed by the filter; 136 buffers. Median 1.071 ms. |
| Index / rewrite applied | create index audit_logs_actor_time_idx on public.audit_logs (actor_id, entity, created_at desc) |
| Final plan | Bitmap Index Scan; 21 buffers. Median 0.262 ms. |
| Timing method and runs | As Q-01. |
| Result | Before 1.071 ms (0.936 to 1.192). After 0.262 ms (0.222 to 0.282). Change -75.6%. 50 rows. |
| Limits | The write cost of the index is not measured. The index is in the lab database only. |
| Evidence IDs | E-PERF-02, E-PERF-04 |


## C.3 Q-03 First time in of each OJT for one day

```sql
select p.ojt_id, min(p.device_time) as first_in, count(*) as punches from public.punches p
where p.device_time >= timestamptz '2026-12-04 00:00+08' and p.device_time < timestamptz '2026-12-05 00:00+08'
  and p.deleted_at is null and p.type = 'in'
group by p.ojt_id

-- Change:
create index punches_device_time_idx on public.punches (device_time);
analyze public.punches
```

**Table 52.** *Evidence record Q-03*

| Field | Value |
|---|---|
| Query ID and purpose | Q-03. Attendance board: first time in today of each OJT (FR-MON-02). |
| Initial SQL | The query above (before the 'Change' line). |
| Initial plan | E-PERF-03-plans.txt: Seq Scan on punches; 57,785 rows removed; 1,233 buffers. Median 8.838 ms. |
| Index / rewrite applied | create index punches_device_time_idx on public.punches (device_time) |
| Final plan | Index Scan; 15 buffers. Median 0.252 ms. |
| Timing method and runs | As Q-01. |
| Result | Before 8.838 ms (8.635 to 9.065). After 0.252 ms (0.213 to 0.477). Change -97.2%. 131 rows. |
| Limits | Index only in the lab database. A BRIN alternative is in section 10.4 (E-TECH-01). |
| Evidence IDs | E-PERF-03, E-PERF-04, E-TECH-01 |


# Appendix D. Recovery Test Record

**Table 53.** *Recovery test record TC-DR-01 (lab)*

| Field | Value |
|---|---|
| Test ID / date | TC-DR-01 / 2026-12-05 (restore 23:25:11 to 23:25:13, Asia/Manila) |
| Initial database state | Database im_lab. audit_logs 7,041; fact_attendance_day 28,956; profiles 476; punches 57,921; weekly_reports 5,819. WAL LSN at backup 0/1E4E02D0. (The 57,921 punches include 2 punches that the ETL test added.) |
| Backup file / checksum | docs/it-el5/evidence/recovery/im_lab.dump; 6,797,679 bytes; sha256 05dcdc1892c3b4f1cbb4a57d1e5b25d6bccb6b488d0f0b2e972f5863b0150280 |
| Failure simulated | The database was replaced by an empty database (im_restore). The group did not stop a server or lose a disk. |
| Recovery procedure | 1. pg_dump -Fc -d im_lab -f im_lab.dump (1.3 s). 2. drop database if exists im_restore; create database im_restore. 3. pg_restore -d im_restore --exit-on-error im_lab.dump. |
| Recovery start / end / duration | 2026-12-05 23:25:11 to 23:25:13; 1.9 s for create and pg_restore. |
| Restored state | Same five counts as the initial state. |
| Pass criteria and result | Row counts equal and pg_restore exit code 0. Result: PASS. pg_restore printed no error. |
| RPO / RTO observed | Not measured. This is a copy at one moment and not a failure with writes in progress. |
| Evidence / limits | E-DR-01. Plain PostgreSQL 17.8 on a PC. It is not the Supabase backup (backup.yml), and it has no Auth, Storage or network step. |


# Appendix E. ETL and Warehouse Validation Record

**Table 54.** *ETL validation record*

| Field | Value |
|---|---|
| ETL job / version | dw.run_etl() in system/backend/im/40-warehouse.sql (no version number; the Git commit of the repository is the version). |
| Run start / end | Run 1 2026-12-05 23:25:07; run 3 ended 23:25:09 (Asia/Manila, UTC+8). Watermark of run 3: 2026-12-05 23:25:08.712503+08 to 23:25:09.09481+08. |
| Source and target | public.profiles, companies, batches, ojt_assignments, punches, weekly_reports, report_events to dw.dim_date, dim_ojt, dim_company, dim_batch, dim_facilitator, fact_attendance_day, fact_weekly_report. |
| Source row count | punches 57,919 at run 1; 57,921 after run 3 (2 test punches). weekly_reports 5,819. Assignments 450. |
| Loaded and rejected rows | Run 1: 28,955 attendance rows, 6,150 report rows, 0 rejected. Run 2: 0 and 6,150, 0 rejected. Run 3: 1 and 6,150, 0 rejected. |
| Warehouse counts after run 3 | dim_date 730; dim_ojt 450; dim_company 30; dim_batch 3; dim_facilitator 25; fact_attendance_day 28,956; fact_weekly_report 6,150. |
| Reconciliation | ETL-01 28,956 = 28,956; ETL-02 14,613,712 = 14,613,712; ETL-03 4,971 = 4,971; ETL-04 423 = 423; ETL-05 0 = 0. All PASS. |
| Duplicate and null checks | Primary keys of both facts prevent duplicates (ETL-05 gives 0). Check constraints on the fact columns forbid negative values. A null test of the dimension columns was not written. |
| Error handling | Quarantine table etl_rejects; 0 rows in these runs. One transaction for each run. |
| Evidence / limits | E-ETL-01, E-ETL-02, E-ETL-03. Lab database, synthetic data, one Windows PC. |


# Appendix F. Evidence Index

Each evidence file has a unique ID. The ID is the same in the report text and in this table. All paths are relative to the repository root. The figures 4 and 5 have no evidence file yet (placeholders).

**Table 55.** *Evidence index and reference table*

| Evidence ID | Short description | File path / URL | Referenced section |
|---|---|---|---|
| E-ARCH-01 | Architecture figure; module and network documents | docs/it-el5/figures/fig01-architecture.png; docs/03-architecture/system-modules.md; network-infrastructure.md | 2.1 to 2.3 |
| E-ARCH-02 | Architecture visual (HTML) | docs/03-architecture/architecture-visual.html | 2.1 |
| E-DB-01 | Migrations (11 files) | system/backend/supabase/migrations/ | 3.1 to 3.7 |
| E-DB-02 | Data model, sync design, CRUD and ACID matrix | docs/03-architecture/data-model.md; offline-sync-design.md; crud-acid-matrix.md | 3.4, 3.5, 4.2 |
| E-DB-03 | ERD figure | docs/it-el5/figures/fig02-erd.png | 3.1 |
| E-DB-04 | Seed file | system/backend/supabase/seed.sql | 3.6 |
| E-REQ-01 | Functional and quality requirements; charter; summary | docs/02-requirements/; docs/01-project/project-charter.md; tldr-summary.md | 1.1 to 1.7 |
| E-DEC-01 | Decision log (D-01 to D-82) | docs/01-project/decision-log.md | 2.4, 12.3 |
| E-SEC-01 | L2 test source (security and integrity) | system/backend/tests/*.test.ts | 5.5, 8.3, 11 |
| E-SEC-02 | API contract | system/backend/supabase/api-contract.md | 4.3 |
| E-SEC-03 | Auth and platform settings | system/backend/supabase/config.toml; auth-settings.md | 5.3 |
| E-DATA-01 | Dataset check of im_lab | docs/it-el5/evidence/data/E-DATA-01-dataset-check.txt | 3.6, 6.1 |
| E-LAB-01 | Lab scripts | system/backend/im/ (lab.py, 00-compat-plain-postgres.sql, 10-generate-dataset.sql, 20-check-dataset.sql) | 6, 7, 9, App. A |
| E-PERF-00 | Performance summary | docs/it-el5/evidence/performance/E-PERF-00-summary.txt | 6.3 |
| E-PERF-01 to 03 | Plans and SQL of Q-01 to Q-03 | docs/it-el5/evidence/performance/E-PERF-01-plans.txt to E-PERF-03-plans.txt | 6.4, App. C |
| E-PERF-04 | Raw timings (120 rows) | docs/it-el5/evidence/performance/E-PERF-04-raw-timings.csv | 6.3 |
| E-PERF-05 | Load test script | system/backend/ops/load-test.mjs (result in defect-log DEF-019) | 6.3 |
| E-TECH-01 | BRIN against B-tree | docs/it-el5/evidence/emerging/E-TECH-01-brin-vs-btree.txt | 10.4 |
| E-ETL-01 | ETL runs and counts | docs/it-el5/evidence/etl/E-ETL-01-runs.txt | 9.3, App. E |
| E-ETL-02 | Reconciliation | docs/it-el5/evidence/etl/E-ETL-02-reconciliation.txt | 9.4, App. E |
| E-ETL-03 | Warehouse and reconciliation SQL | system/backend/im/40-warehouse.sql; 41-reconcile.sql | 9.2, 9.3 |
| E-DR-01 | Restore test and dump | docs/it-el5/evidence/recovery/E-DR-01-restore-test.txt; im_lab.dump | 7.3, App. D |
| E-DR-02 | Backup workflow and runbook | .github/workflows/backup.yml; system/backend/ops/prepare-restore.py | 7.2 |
| E-BI-01 | BI visuals (PNG, filters all, a, b, c) | docs/it-el5/evidence/bi/ | 9.5 |
| E-BI-02 | BI dashboard (HTML) | docs/it-el5/dashboard/logbound-bi-dashboard.html | 9.5 |
| E-BI-03 | Dashboard generator | system/backend/im/bi_dashboard.py | 9.5 |
| E-OPS-01 | Operations runbook | docs/07-operations/free-tier-operations-runbook.md | 7.2, 8.4 |
| E-OPS-02 | Workflows | .github/workflows/ci.yml; keepalive.yml; backup.yml; apk.yml | 2.2, 7.2 |
| E-TEST-01 | Stage test reports S0 to S4 | docs/05-testing/reports/ | 4.1, 8.3, 11 |
| E-TEST-02 | Progress log | PROGRESS.md | 11, 12 |
| E-TEST-03 | Test plan and test cases | docs/05-testing/test-plan.md; test-cases.md | 11.1 |
| E-TEST-04 | Defect log (DEF-001 to DEF-027) | docs/05-testing/defect-log.md | 11.4 |
| E-TEAM-01 | Team workbook (roles, tasks, version control) | Cartalla - Logbound (filled).xlsx (repository root, not tracked) | 12.2 |
| E-FIG-01 | Figure generator | docs/it-el5/source/make_figures.py | Figures 1 to 3, 6 to 9 |

