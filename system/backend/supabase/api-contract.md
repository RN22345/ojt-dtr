# API contract

This document is the API contract of the OJT-DTR backend (D-23, QR-CO-02). It lists each table, RLS policy, RPC function, and Edge Function. Update it in the same commit as each change to the schema.

Status: S3, migrations `20261025134548_core_schema`, `20261025134615_restrict_anon_functions`, `20261026070655_sync_functions`, `20261026071035_strict_time_format`, `20261026080316_attachments_storage`, `20261030120000_s3_reports_corrections`, `20261108120000_s3_admin`, `20261125120000_s4_export`, `20261125130000_def019_rls_speed`, and `20261125140000_s4_integrity`.

## 1. Interfaces

| Interface | Path | Format |
|---|---|---|
| Data API (PostgREST) | `/rest/v1/<table>` | REST with JSON. Supabase JWT in `Authorization`. Project key in `apikey`. |
| RPC | `/rest/v1/rpc/<function>` | POST with a JSON body |
| Auth | `/auth/v1/*` | Supabase Auth |
| Storage | `/storage/v1/object/attachments/<owner_id>/<id>.jpg` | Upload (POST) and download (GET). See section 3.1. |
| Edge Functions | `/functions/v1/<name>` | POST with a JSON body. Supabase JWT in `Authorization`. See section 6. |

The Data API exposes only the `public` schema. The `private` and `ops` schemas are not exposed.

## 2. Grants

| Role | Grants |
|---|---|
| `anon` | No table access. EXECUTE on `heartbeat` only. |
| `authenticated` | SELECT on all `public` tables (RLS filters the rows). INSERT and UPDATE on `companies`, `batches`, `ojt_assignments`, `devices`. UPDATE on `profiles`. No DELETE. |

The mobile app writes only through `sync_push` (S2). Thus mobile roles have no other write path.

## 3. Tables and RLS policies

"Peer" means a person in an active assignment with the user (the facilitator of an OJT, or an OJT of a facilitator).

| Table | Policy | Action | Who |
|---|---|---|---|
| `profiles` | `profiles_select_own` | SELECT | Own row |
| | `profiles_select_peer` | SELECT | Peers (active OJT or facilitator only) |
| | `profiles_select_admin` | SELECT | Admin |
| | `profiles_update_admin` | UPDATE | Admin |
| `companies` | `companies_select_assigned` | SELECT | OJT and facilitator: companies of own active assignments |
| | `companies_select_admin`, `companies_insert_admin`, `companies_update_admin` | SELECT, INSERT, UPDATE | Admin |
| `batches` | `batches_select_assigned` | SELECT | OJT and facilitator: batches of own active assignments |
| | `batches_select_admin`, `batches_insert_admin`, `batches_update_admin` | SELECT, INSERT, UPDATE | Admin |
| `ojt_assignments` | `assignments_select_ojt` | SELECT | OJT: own assignments |
| | `assignments_select_facilitator` | SELECT | Facilitator: assignments where it is the facilitator |
| | `assignments_select_admin`, `assignments_insert_admin`, `assignments_update_admin` | SELECT, INSERT, UPDATE | Admin |
| `punches` | `punches_select` | SELECT | The OJT, its active facilitator, admin |
| `weekly_reports` | `weekly_reports_select` | SELECT | The OJT, its active facilitator, admin |
| `correction_requests` | `correction_requests_select` | SELECT | The OJT, its active facilitator, admin |
| `attachments` | `attachments_select` | SELECT | The owner OJT, its active facilitator, admin |
| `report_events` | `report_events_select` | SELECT | Users who can read the report |
| `devices` | `devices_select_own`, `devices_insert_own`, `devices_update_own` | SELECT, INSERT, UPDATE | Own rows. INSERT: active OJT or facilitator only. |
| `notifications` | `notifications_select_own` | SELECT | Own rows |
| `audit_logs` | `audit_logs_select_admin` | SELECT | Admin |
| `processed_ops` | None | None | Only `sync_push` (S2) |

An inactive account (`profiles.status = 'inactive'`) gets no role. Thus it reads only its own profile row.

### 3.1 Storage bucket `attachments`

The bucket is private. File limit: 512000 bytes (500 KB, QR-PE-05). Content type: `image/jpeg` only. The file name must be `<owner_id>/<attachment_id>.jpg` (two UUIDs). `private.attachment_owner(name)` gives the owner from the name, or null for a different name.

| Policy | Action | Who |
|---|---|---|
| `attachments_insert_own` | INSERT | An active OJT, into its own folder only |
| `attachments_select` | SELECT | The owner OJT, its active facilitator, admin (`private.can_read_ojt`) |

There is no UPDATE or DELETE policy. Thus a file cannot be replaced or deleted (D-05). An upload of a file that exists gives an error (HTTP 400 or 409, "already exists"). The client counts that as uploaded.

## 4. Server rules (triggers)

| Trigger | Table | Rule |
|---|---|---|
| `touch` | All synced tables | Sets `version`, `created_at`, `updated_at`, `change_seq` (the pull cursor, D-11) |
| `check_roles` | `ojt_assignments` | `ojt_id` must be an OJT. `facilitator_id` must be a facilitator. One active assignment for each OJT (unique index). |
| `append_only` | `punches` | No DELETE. An UPDATE can change only `approved`, `doubtful_time`, and the common columns (D-05). `correction_id` cannot change. |
| `read_only` | `audit_logs` | No UPDATE or DELETE (QR-SE-07) |
| `audit` | `profiles`, `ojt_assignments`, `companies`, `batches` (all changes); `weekly_reports` (status change); `correction_requests` (decision); `punches` (insert of a correction punch: `corrects_punch_id` or `correction_id` is set, D-66) | Writes one `audit_logs` row: actor, action, entity, before and after data (FR-AUD-01) |
| `on_auth_user_created` | `auth.users` | Makes the `profiles` row. The role comes from `app_metadata.role`. No role gives status `inactive`. |

## 5. RPC functions

| Function | Arguments | Returns | Who | Purpose |
|---|---|---|---|---|
| `heartbeat` | `source text`, `secret text` | `timestamptz` | `anon`, `authenticated` (needs the keep-alive secret) | Keep-alive write (runbook, section 3.1). `source`: 1 to 32 letters, digits, `_`, `-`. A null or wrong source: error `22023`. Wrong secret: error `28000`. |
| `heartbeat_status` | None | Table of `source`, `last_at` | `authenticated` (rows only for admin) | Newest heartbeat of each source |
| `server_epoch` | None | `uuid` | `authenticated` | Current server epoch (D-19) |
| `sync_push` | `p_ops jsonb`, `p_device_now timestamptz` (optional) | `jsonb` (see 5.1) | `authenticated`: active OJT and facilitator only | Offline sync design, section 4 |
| `sync_pull` | `p_cursor bigint` (default 0), `p_epoch uuid` (default null), `p_limit int` (1 to 500, default 500) | `jsonb` (see 5.2) | `authenticated`: active OJT and facilitator only | Offline sync design, section 5 |
| `admin_dashboard` | None | Table (see 5.3) | `authenticated`: active admin only (others: error `42501`) | Admin dashboard (D-70) |
| `admin_export_reports` | `p_batch_id uuid` | Table of `ojt_id`, `ojt_name`, `company_name`, `facilitator_name`, `week_start`, `status`, `updated_at`, ordered by `ojt_name`, `week_start` | `authenticated`: active admin only (others: error `42501`) | Report summary of a batch for the CSV export (FR-EXP-03, D-76). A null batch ID: error `22023`. One row for each report that is not deleted, of each OJT with an assignment in the batch. Company and facilitator from the active assignment in the batch, else the newest one. |
| `analytics_refresh` | None | `jsonb`: the run row (see 5.4) | `authenticated`: active admin only (others: error `42501`) | Runs `dw.run_etl()` (FR-MON-05, D-83) |
| `analytics_data` | `p_batch uuid` (default null: all batches) | `jsonb` (see 5.4) | `authenticated`: active admin only (others: error `42501`) | KPI tiles and the four charts of the analytics page (FR-MON-05, D-83) |

### 5.1 `sync_push`

Request: `p_ops` is an array of 1 to 50 operations. Each operation is `{op_id, entity, entity_id, op_type, payload, base_version}`. `p_device_now` is the device clock at the send time (for the doubtful-time rule). A larger batch or a wrong type gives error `22023` for the whole call. An admin or inactive account gives error `42501`.

Response: `{server_time, results: [{op_id, result, cause, record}]}`, one result for each operation, in the request order. Each operation runs in its own subtransaction.

| Result | Meaning | `record` |
|---|---|---|
| `applied` | The server applied the change. | The server record (with `version`, `server_received_at`, `doubtful_time`) |
| `duplicate` | The `op_id` or the record ID is already applied (FR-SYNC-05, section 12). | The current server record |
| `conflict` | `base_version` is old (cause `version`), a report exists for that week (cause `week_exists`), or the report or correction is already decided (cause `decided`, first decision wins, D-67). | The current server record |
| `rejected` | The operation is not valid. | None |

Cause codes of `rejected`: `file_missing` (attachment: no file in Storage at `storage_key`; the client must upload the file first), `invalid_data` (missing, wrong type, out of range, or not ISO 8601), `invalid_reference` (photo or other reference not found or not own), `forbidden` (wrong role or wrong owner, or a client correction punch), `id_conflict` (the ID belongs to a different user), `append_only` (punch or attachment update or delete), `not_found`, `not_editable` (report not in `draft` or `returned`), `unsupported` (entity or operation type), `incomplete` (submit with no text in `tasks_done` or `skills_learned`), `remark_required` (a return or a rejection with no remark), `too_many_photos` (a sixth photo for one report).

Entities (S2, S3, and S4):

| Entity | Operations | Rules |
|---|---|---|
| `punches` | `create` | OJT only. `ojt_id` must be the caller. Times: ISO 8601 with a time zone. The server sets `server_received_at`, `doubtful_time` (offline sync design, section 8), `approved`, `version`. |
| `weekly_reports` | `create`, `update` (content only) | OJT only. `week_start`: ISO date, a Monday. `update` needs `base_version`. A status change is a `report_events` operation. |
| `report_events` | `create` | Payload: `id`, `report_id`, `action`, `remark`, `device_id` (necessary, 1 to 200 characters). `submit`: the OJT of the report, status `draft` or `returned`, text in `tasks_done` and `skills_learned`. `approve` and `return`: the active facilitator of the OJT, status `submitted` (else `conflict`, cause `decided`); `return` needs a remark. `approve` sets `approved = true` on the punches of the week (Asia/Manila, FR-RPT-07). Each action writes a notification (D-67). |
| `correction_requests` | `create`, `update` (decision) | `create`: OJT only. Payload: `id`, `ojt_id`, `kind`, `punch_id` (kind `change`, an own punch), `punch_type` (kind `add`), `requested_time` (not more than 2 minutes after the server time), `reason` (1 to 1000 characters). `update`: the active facilitator of the OJT. Payload: `status` (`approved` or `rejected`), `remark` (needed for `rejected`), `decided_device_id` (necessary, 1 to 200 characters). Not `pending`: `conflict`, cause `decided`. `approved` makes a new punch with `correction_id` and, for kind `change`, `corrects_punch_id` (D-66). |
| `notifications` | `update` | The owner only. Payload: `{read: true}`. Last write wins. |
| `profiles` | `update` | S4 (FR-PROF-02, D-82, migration `20261205120000_s4_profile_contact`). OJT or facilitator, own row only (`entity_id` must be the caller, else `forbidden`). Payload: `{contact_no}` only, a text or null; other keys give `invalid_data`. The server trims the text, and an empty text clears the number. The column check `^[0-9+() -]{0,20}$` stays (`invalid_data`). Last write wins: `base_version` is not compared. The audit trigger records the change. |
| `attachments` | `create` | OJT only. `owner_id` must be the caller. `storage_key` must be `<owner_id>/<id>.jpg`. The file must be in Storage. The server sets `size_bytes` from the Storage file. `report_id` (optional): an own report in `draft` or `returned`, five photos or less for each report (FR-RPT-03). An update gives `append_only`. Send the attachment operation before the punch or report that refers to it. |

### 5.2 `sync_pull`

Response: `{epoch, epoch_changed, server_time, records: [{entity, change_seq, data}], cursor, has_more}`. The function runs as the caller, so the RLS select policies give the scope. Records come in `change_seq` order. Soft-deleted records come as tombstones (`data.deleted_at` is set). Rows changed in the last 2 seconds wait for the next call, so that a transaction that is not committed yet cannot leave a gap. If `p_epoch` is not the current epoch, the response has `epoch_changed: true`, no records, and cursor 0 (section 12).

Entities in the pull: `profiles`, `companies`, `batches`, `ojt_assignments`, `punches`, `weekly_reports`, `report_events`, `correction_requests`, `attachments`, `notifications`.

NOTE: When an assignment ends, the records of that OJT leave the scope of the facilitator. The pull does not send tombstones for them. The client removes them when the assignment record changes, and pulls again from cursor 0 for a new OJT (D-69).

### 5.3 `admin_dashboard`

One row for each active assignment that is not deleted. Order: OJT name.

| Column | Type | Meaning |
|---|---|---|
| `ojt_id`, `ojt_name`, `ojt_status` | uuid, text, text | OJT account (`ojt_status`: `active` or `inactive`) |
| `company_id`, `company_name` | uuid, text | Company of the assignment |
| `batch_id`, `batch_name` | uuid, text | Batch of the assignment |
| `facilitator_id`, `facilitator_name` | uuid, text | Facilitator of the assignment |
| `required_hours` | int | Required hours of the batch |
| `logged_minutes` | bigint | Minutes of the closed work sessions. Same pairing rule as `hours.ts`: deleted punches and corrected punches do not count. An open session counts zero. |
| `late_reports` | int | Full past weeks (Monday to Sunday, Asia/Manila) that are in the batch dates and have no report with the status `submitted` or `approved` |
| `behind` | boolean | `late_reports > 0` or `logged_minutes < 0.9 x expected`. Expected = full past weeks x 2400 minutes, not more than `required_hours` x 60. |

### 5.4 `analytics_refresh` and `analytics_data`

The warehouse is the schema `dw` (migration `20261206120000_s5_analytics`). It is not a Data API schema, and `anon` and `authenticated` have no grant on it. A pg_cron job `dw-nightly-etl` runs `dw.run_etl('schedule')` at 18:00 UTC (02:00 Asia/Manila).

Run row: `{run_id, started_at, ended_at, status, trigger, days_reloaded, attendance_rows, report_rows, rejected_rows}`. `trigger` is `admin` or `schedule`. `days_reloaded` is 0 when no punch and no assignment changed after the last good run. The watermark of a run is not after the start of the oldest other open write transaction, so the next run also reads a punch that commits while a run operates.

`analytics_data` response: `{last_run, batches: [{id, name}], kpis: {ojts, total_minutes, hours, late_day_pct, approved_pct}, weekly_hours: [{batch_id, batch_name, week_start, avg_hours}], behind: [{company_id, company_name, ojts, behind, behind_pct}] (top 10), review_time: [{facilitator_id, facilitator_name, expected, missing_pct, late_pct, avg_hours}], late_by_weekday: [{iso_dow, late_pct, days}] (1 to 5)}`. Hours and percents have one decimal. The minutes use the pairing rule of `admin_dashboard` (5.3), so `total_minutes` is the sum of its `logged_minutes`. `behind` uses the rule of 5.3. A late time-in is a first time-in after 08:15 Asia/Manila. `batches` always lists all batches.

## 6. Edge Functions

Planned: `push-notify` (S4). The `export-csv` function is not made: the CSV export uses `admin_export_reports` and `admin_dashboard` (D-76).

### 6.1 `admin-users` (S3, D-70)

`POST /functions/v1/admin-users`. Body: JSON `{ "action": ..., ... }`. CORS: any origin. The caller must be an active admin. Other callers get HTTP 403 `{"error":"forbidden"}`. A token of a session that ended on the server (for example after a global sign-out) gives HTTP 401 `{"error":"session_ended"}` (DEF-018). The function uses the service role key of its own environment. It changes `profiles` with the JWT of the calling admin, so the audit entry has the admin as the actor. The audit entry of a new user has no actor (the trigger on `auth.users` makes the profile).

| Action | Fields | Success | Notes |
|---|---|---|---|
| `create` | `email`, `password` (8 to 72 characters), `full_name` (1 to 200), `role` (`ojt`, `facilitator`, `admin`), `contact_no` (optional) | 200 `{"user_id": "<uuid>"}` | The email is confirmed. The status is `active`. |
| `update` | `user_id`, and one or more of `full_name`, `contact_no`, `role` | 200 `{"ok":true}` | A role change also changes `app_metadata.role`. An admin cannot change the own role. |
| `deactivate` | `user_id` | 200 `{"ok":true}` | Status `inactive`, and the Auth user is banned. An admin cannot deactivate the own account. |
| `activate` | `user_id` | 200 `{"ok":true}` | Status `active`, and the ban is removed. |
| `reset_password` | `user_id`, `password` | 200 `{"ok":true}` | FR-AUTH-07 |

Errors: HTTP 400 `{"error":"<code>"}` with these codes: `invalid_json`, `unknown_action`, `invalid_email`, `weak_password`, `invalid_full_name`, `invalid_role`, `invalid_contact_no`, `invalid_user_id`, `email_taken`, `no_changes`, `self_deactivate`, `self_role_change`. HTTP 404 `not_found` (the user does not exist). HTTP 405 `method_not_allowed`. HTTP 500 for a failure of the server (`create_failed`, `profile_update_failed`, `auth_update_failed`, `internal_error`).


## 7. Known advisor notes

| Note | Reason |
|---|---|
| `heartbeat`, `heartbeat_status`, `server_epoch`, `sync_push` are SECURITY DEFINER functions that signed-in users can call | On purpose. `heartbeat` checks the secret. `heartbeat_status` returns rows only for an admin. `server_epoch` returns one UUID. `sync_push` checks the role and the owner of each operation itself (TC-CI-ACL-01). |
| Leaked password protection is off | It needs a paid plan (D-16). Minimum password length 8 (QR-SE-04). |
| `heartbeat` can be called with the anon key | On purpose. The keep-alive sources have no user account. |
| Multiple permissive policies on `profiles`, `companies`, `batches`, `ojt_assignments` | Backend rule 3: one policy for one role and one action. The cost is small at this data size. |
| `processed_ops` has RLS and no policy | On purpose. Only `sync_push` uses it. |
