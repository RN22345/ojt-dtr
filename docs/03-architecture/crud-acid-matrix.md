# CRUD and ACID matrix

Status: review of 2026-12-05 (branch `claude/project-thread-lmyu3c`). Sources: the migrations in `system/backend/supabase/migrations/`, the Edge Function `admin-users`, the frontend data layer `system/frontend/src/app/data/`, `data-model.md`, and `offline-sync-design.md`.

## 1. How to read this file

- C, R, U, D: create, read, update, delete.
- O, F, A: OJT, facilitator, admin.
- "sync": the mobile app writes the local SQLite database and the outbox in one local transaction. Then `sync_push` applies the change on the server. Mobile roles have no write grant on the tables (core schema, section 6).
- "RLS": a select policy of the table. The pull (`sync_pull`) is SECURITY INVOKER, so the same policies give the scope of the pull.
- "web": a page of the admin web app. It writes through the Data API (RLS) or the Edge Function `admin-users`.
- "No (design)": the operation is not permitted on purpose. The reason is in the cell.
- No table has a hard delete for a user role. A record that must go away gets `deleted_at` (tombstone, data model section 2). No requirement asks for a hard delete.

## 2. CRUD matrix

| Entity | Role | C | R | U | D |
|---|---|---|---|---|---|
| profiles | O, F | No (design): the admin makes accounts. | RLS `profiles_select_own`, `profiles_select_peer` (own row, assignment peers). Profile page. | Own `contact_no` only: profile page, sync entity `profiles`, `private.push_profile` (FR-PROF-02, D-82). Password: Supabase Auth (FR-AUTH-06). | No (design): deactivate, not delete. |
| profiles | A | Web "Users" page, CSV import (FR-ADM-05). Edge Function `admin-users` action `create`. | RLS `profiles_select_admin`. Web "Users" page. | Web: `admin-users` actions `update`, `activate`, `deactivate`, `reset_password` (FR-ADM-01, FR-AUTH-07). RLS `profiles_update_admin`. | No (design): `deactivate` sets `status = inactive` and bans the Auth user. The history of the user stays. |
| companies | O, F | No (design) | RLS `companies_select_assigned` | No (design) | No (design) |
| companies | A | Web "Companies" page, RLS `companies_insert_admin` | RLS `companies_select_admin` | RLS `companies_update_admin` (FR-ADM-02) | No (design): FR-ADM-02 asks for create and change only. Assignments refer to the company (FK). |
| batches | O, F | No (design) | RLS `batches_select_assigned` | No (design) | No (design) |
| batches | A | Web "Batches" page, RLS `batches_insert_admin` | RLS `batches_select_admin` | RLS `batches_update_admin` (FR-ADM-03) | No (design): same reason as companies. |
| ojt_assignments | O, F | No (design) | RLS `assignments_select_ojt`, `assignments_select_facilitator` | No (design) | No (design) |
| ojt_assignments | A | Web "Assignments" page, RLS `assignments_insert_admin` (FR-ADM-04) | RLS `assignments_select_admin` | End or start: `active` flag, RLS `assignments_update_admin` | No (design): end the assignment (`active = false`). The history stays for the audit (FR-AUD-01). |
| punches | O | Time-in, time-out: DTR page, sync `push_punch` (FR-DTR-01, FR-DTR-02) | RLS `punches_select` (`can_read_ojt`). DTR history. | No (design, D-05): append-only. Trigger `protect_punch`. A correction makes a new punch (FR-COR-03). | No (design, D-05): trigger `protect_punch` refuses a delete. |
| punches | F | No (design): only the server makes a correction punch when the facilitator approves (`push_correction`). | RLS `punches_select`. "My OJTs", OJT DTR page (FR-DTR-10). | `approved` only, by the server when a report is approved (FR-RPT-07). | No (design, D-05) |
| punches | A | No (design) | RLS `punches_select` (admin reads all) | No (design) | No (design) |
| weekly_reports | O | Report page, sync `push_report` create (FR-RPT-01) | RLS `weekly_reports_select` | Content: sync `push_report` update with `base_version` (FR-RPT-06, draft or returned only). Status: through `report_events`. | No (design): a draft stays. No requirement asks for a delete. |
| weekly_reports | F | No (design) | RLS `weekly_reports_select` | Status only, through `report_events` (approve, return) | No (design) |
| weekly_reports | A | No (design) | RLS, CSV export `admin_export_reports` (FR-EXP-03) | No (design) | No (design) |
| attachments | O | Punch selfie and report photos: sync `push_attachment` after the Storage upload (FR-DTR-05, FR-RPT-03) | RLS `attachments_select`. Storage policy `attachments_select`. | No (design): append-only (`append_only` cause). | No (design). Limit: a photo added to a draft report cannot be removed. No requirement asks for it. |
| attachments | F, A | No (design) | RLS (count of photos; the facilitator photo download is not built, see `PROGRESS.md`) | No (design) | No (design) |
| correction_requests | O | Correction page, sync `push_correction` create (FR-COR-01) | RLS `correction_requests_select` | No (design): a request cannot change after the send. | No (design) |
| correction_requests | F | No (design) | RLS. Reviews page. | Decision: sync `push_correction` update (FR-COR-02). First decision wins. | No (design) |
| correction_requests | A | No (design) | RLS | No (design) | No (design) |
| report_events | O | `submit`: sync `push_report_event` (FR-RPT-04) | RLS `report_events_select` (FR-RPT-08) | No (design): append-only history. | No (design) |
| report_events | F | `approve`, `return`: sync `push_report_event` (FR-RPT-05) | RLS | No (design) | No (design) |
| report_events | A | No (design) | RLS | No (design) | No (design) |
| notifications | O, F | No (design): only the server makes them (`private.notify`). | RLS `notifications_select_own`. Notifications page (FR-NOTI-05). | `read = true` only: sync `push_notification` | No (design) |
| notifications | A | No (design) | No (design): the admin has no notification list. | No (design) | No (design) |
| audit_logs | All | No (design): only the triggers `audit` write (FR-AUD-01). | A only: RLS `audit_logs_select_admin`, web "Audit log" page (FR-AUD-02) | No (design): trigger `read_only` | No (design): trigger `read_only` |
| devices | All | Table and RLS (`devices_insert_own`) exist. The app does not write it: the push notifications are deferred (D-77). | RLS `devices_select_own` | RLS `devices_update_own` (not used) | No (design) |

### 2.1 Gaps against the requirements

| Requirement | Finding | Status |
|---|---|---|
| FR-PROF-02 (Could) | The contact number change is built (D-82). The profile photo change is not built. | Open, Could. Not a defect: the requirement is "can". |
| FR-NOTI-01 (Should) | The time-out reminder is at 17:00 Asia/Manila (`DEFAULT_TIME_OUT_REMINDER`, A-04). There is no setting screen. | Accepted. "At a set time" is met by a fixed time that the system sets. A setting screen is not necessary for a Should requirement. |
| FR-NOTI-03, FR-NOTI-04 | Push notifications are deferred (D-77). The `devices` table is not used. | Deferred by decision. |
| All other FR (create, read, update) | Each create, read, and update that a requirement asks for has a path in the table above. | No gap. |

## 3. ACID

### 3.1 Server (PostgreSQL)

| Property | Write path | Evidence |
|---|---|---|
| Atomicity | `sync_push`: one call is one transaction. Each operation runs in its own `begin ... exception` block, which is a savepoint. A failed operation rolls back only its own changes. The next operations continue. | `20261205120000_s4_profile_contact.sql`, `sync_push` loop. L2: TC-CI-SYNC-04 "a rejected operation does not stop the next operations of the batch" (`tests/sync.test.ts:218`). |
| Atomicity | A report decision writes the report status, the approved punches of the week, the notification, and the report event in one savepoint. A correction approval writes the decision, the correction punch, and the notification in one savepoint. | `20261125140000_s4_integrity.sql`, `push_report_event`, `push_correction`. L2: TC-CI-RPT-01, TC-CI-AUD-01. |
| Atomicity | The audit entry is written by an AFTER trigger in the same transaction as the change. | `20261025134548_core_schema.sql`, `audit_change`. L2: TC-CI-AUD-01. |
| Atomicity (gap, accepted) | Edge Function `admin-users`, action `create`: the Auth user is made first, then the profile row is changed. These are two calls, not one transaction. If the second call fails, an inactive account stays. The admin sees the error `profile_update_failed` and can activate or change the account. Actions `activate` and `deactivate` have the same two steps. A retry gives the correct state, because each step is idempotent. For the CSV import, this is the "no partial user" check of TC-CI-ADM-02: the row shows "Not created" with the cause, and the inactive account is visible on the Users page. | `supabase/functions/admin-users/index.ts:138-159`, `:182-198`. Not tested by L2: the second call cannot be made to fail from a test. |
| Consistency | Check constraints (lengths, enums, `week_start` is a Monday, `end_date >= start_date`, coordinates, photo size, contact number pattern), foreign keys, `not null`. | `20261025134548_core_schema.sql`, section 2. L2: TC-CI-SYNC-04. |
| Consistency | Triggers: `touch_row` (version, `change_seq`), `check_assignment_roles`, `protect_punch` (append-only, D-05), `protect_audit` (read-only). | Core schema, sections 3 and 4. L2: TC-ST-Q-SE-04 (`tests/reports-corrections.test.ts`). |
| Consistency | Unique indexes: one active assignment for each OJT (`ojt_assignments_one_active`), one report for each OJT and week, one punch for each correction (`punches_one_for_each_correction`), one row for each `op_id` (`processed_ops` primary key). | Core schema; S3 migration. L2: TC-CI-SYNC-02 "a second report for the same week gives conflict". |
| Isolation | Report actions lock the report row (`select ... for update`). Correction actions lock the request row. An attachment with a report link locks the report row. The contact number change locks the profile row. | `push_report_event`, `push_correction`, `push_report`, `push_attachment`, `push_profile`. |
| Isolation | First decision wins: after the lock, a second decision sees the new status and gets `conflict` with the cause `decided`. | L2: TC-CI-RPT-02, and the new tests "two report decisions at the same time" and "two approvals of one correction at the same time" (`tests/reports-corrections.test.ts`). Both run two requests in parallel. |
| Isolation | Version check: a report update with an old `base_version` gets `conflict` (offline sync design, section 7). | L2: TC-CI-SYNC-02. |
| Isolation | Double submit: the same `op_id` two times (also at the same time) is applied one time. The second gets `duplicate` (FR-SYNC-05). | L2: TC-CI-SYNC-01, and the new test "the same op_id sent two times at the same time". |
| Isolation | The pull holds back rows of the last 2 seconds, so a transaction that is not committed cannot leave a gap behind the cursor. | `sync_pull`, `20261026070655_sync_functions.sql`. L2: TC-CI-SYNC-03. |
| Isolation (accepted) | Admin web changes of companies, batches, and assignments have no version check. Two admins who change the same row at the same time: the last change stays. The audit log records both changes. | `admin-api.service.ts:215`, `:237`. One admin is the normal case. |
| Durability | PostgreSQL write-ahead log (Supabase). The own backup: workflow `backup.yml` each Sunday (roles, schema, data, encrypted, newest 8 kept). Restore script and drill: runbook, TC-ST-Q-RE-04. | `.github/workflows/backup.yml`, `docs/07-operations/free-tier-operations-runbook.md`. Limit BK-01: Storage photos are not in the backup (`PROGRESS.md`). |

### 3.2 Mobile app (local SQLite)

| Property | Write path | Evidence |
|---|---|---|
| Atomicity | Each local change and its outbox operation are in one local transaction: punch (and its photo record), report draft, submit, decision, correction, notification read, contact number. | `punch.repository.ts` `saveNew`, `report.repository.ts` `saveDraft`, `submit`, `decide`, `correction.repository.ts`, `notification.repository.ts`, `profile.repository.ts` `saveContactNo`. L1: TC-U-SYNC-01, TC-CI-DB-02. |
| Atomicity | The push result of a batch (remove the operations, write the server copies) is one transaction. The merge of one pull page and the new cursor are one transaction. The epoch change is one transaction. | `sync-engine.ts` `pushAll`, `pullAll`, `handleEpochChange`. L1: TC-U-SYNC-02, TC-U-SYNC-05. |
| Atomicity | An app stop during a push leaves operations with status `sending`. The next sync sets them to `queued` again. The server gives `duplicate` for an operation that it applied. | `outbox.ts` `recoverSending`. L4: TC-SI-SYNC-03. |
| Isolation (fixed, DEF-024) | The app has one SQLite connection. Before the fix, a transaction set a flag on the connection. A write or a transaction of a different caller (for example a punch during the merge of a pull page) then ran in the open transaction. A rollback of that transaction also removed the punch, and a failure in the punch did not roll back its first writes. Now each write and each transaction of the connection go through a queue (`SerialQueue`) and run one at a time. In a transaction, the work uses the transaction handle. | `local-db.ts` `SerialQueue`, `capacitor-sqlite.db.ts`, `sqljs.db.ts`. L1: TC-CI-DB-01 (DEF-024) tests in `migrate.spec.ts`. |
| Isolation (fixed, DEF-024) | "Clear data" and logout counted the unsynced changes before the transaction that deletes. Now the count is in the same transaction, so a change saved between the two steps is not deleted without the confirmation (QR-SF-03). | `local-data.ts` `clearLocalData`. L1: TC-U-SYNC-06. |
| Isolation (accepted) | Reads do not wait for the queue. A read during a transaction can see its writes before the commit. The pages read again after each change, so the screen shows the committed state. | `capacitor-sqlite.db.ts` `query`. |
| Consistency | Local check constraints (for example `sync_status`), the merge rule (a `pending` or `issue` record is not replaced by the pull), the base version = local version + open operations. | `schema.ts`, `local-merge.ts`, `outbox.ts` `countOpenChanges`. L1: TC-CI-DB-01, TC-U-SYNC-05. |
| Durability | SQLite file in the app data folder. A change is on the device when the transaction commits. Logout and "clear data" never delete an unsynced change without the CAUTION confirmation (FR-AUTH-05, QR-SF-01). The Android backup is off (no copy of the data to the cloud backup of the phone). | `local-data.ts`. L1: TC-U-SYNC-06. |
