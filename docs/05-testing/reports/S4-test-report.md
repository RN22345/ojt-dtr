# Stage test report: S4 Completion and quality tests

This report gives the results of the S4 tests and the S4 gate decision. S4 covers MON, NOTI, EXP, the audit views, and the quality tests of ISO/IEC 25010. The planned S4 dates (2026-11-15 to 2026-11-18) passed. The work ran from 2026-11-23 to 2026-12-05. The due date of D-75 (2026-11-27) also passed.

## 1. Summary

| Item | Value |
|---|---|
| Stage | S4 |
| Dates | Planned 2026-11-15 to 2026-11-18. Work and tests: 2026-11-25 and 2026-12-05. |
| Build or commit | Branch `s5/release-and-it-el5`, commit `d5611c5` and the commit of this report. Not merged into `main`. |
| Gate result | NOT PASSED (section 8). Five "Must" quality requirements have no result and no waiver, and 11 more have only part results. |
| Prepared by | Development team |

Test environments:

- Android 15 emulator `ojt_dtr_api35` (development build, local Supabase stack) for the device tests of 2026-11-25.
- PC with Node.js: frontend unit tests, typecheck, lint, and production build (2026-12-05).
- Local Supabase stack in Docker: backend L2 tests (2026-12-05).
- Browser (Edge, desktop width): axe on the admin web (2026-11-25).
- Supabase project `dev`: load test and security advisor (2026-11-25).
- Lab database (local PostgreSQL 17.8, 89,547 synthetic rows) for the IT EL5 course. These results are related evidence only. They did not run on `dev` (section 5, notes 1 and 2).

No real phone, no second tester, and no Mac were available. All device tests ran on the emulator.

Update of 2026-12-06: the cloud `dev` checks and the GitHub APK run were done after the final push. The results are in the rows below.

## 2. Test execution

| Level | Planned | Pass | Part pass | Not run | Waived |
|---|---|---|---|---|---|
| L1 Unit | 1 | 1 | 0 | 0 | 0 |
| L2 Component integration | 3 | 0 | 3 | 0 | 0 |
| L3 Subsystem integration | 1 | 0 | 1 | 0 | 0 |
| L4 System | 24 | 8 | 9 | 6 | 1 |
| L5 Acceptance | 0 | 0 | 0 | 0 | 0 |
| Total | 29 | 9 | 13 | 6 | 1 |

No test case failed. A "Part pass" means that the automated or the emulator part passes and a named part did not run. The L5 tests (TC-UAT-*) are S5 work.

Automated test totals on 2026-12-05:

| Suite | Result |
|---|---|
| Frontend unit tests (L1) | 316 of 316 pass |
| Frontend typecheck and lint | Pass |
| Frontend production build | Pass (style budget warnings only) |
| Backend L2 on the local Supabase stack | 137 of 138 pass |
| `npm audit --omit=dev` (frontend and backend) | 0 vulnerabilities |

The one failed L2 test is the CORS OPTIONS test. It fails only on the local gateway, which removes the header. It passed on `dev` before. It ran again on `dev` after the final push and passed (2026-12-06). This is not a product defect.

### 2.1 Level 1 and level 2

| Test case | Title | Result | Evidence |
|---|---|---|---|
| TC-U-MON-01 | Progress calculation | Pass | `shared/utils/progress.spec.ts`. Approved hours include only approved weeks (A-06). |
| TC-CI-EXP-01 | PDF output | Part pass | 9 unit tests of `pdf-export.spec.ts` check the rows of each day, the totals, and the report sections. Not done: opening a PDF in a standard PDF reader (QR-CO-03). |
| TC-CI-EXP-02 | CSV output | Part pass | 7 unit tests of `csv.spec.ts` (UTF-8 with BOM, CRLF, quotes, formula guard) and the L2 tests of `admin_export_reports` in `export.test.ts` pass (D-76). Not done: opening the CSV in Excel and Google Sheets (QR-CO-03). |
| TC-CI-ADM-02 | CSV user import | Part pass | The unit part passes (parser, row checks, repeated e-mail, line numbers after DEF-026). Not done: the server part "No partial user is made". The Edge Function `create` has two steps (a failed profile update can leave an account with no active profile). The matrix `crud-acid-matrix.md`, section 3.1, accepts this limit. |

### 2.2 Level 3

| Test case | Title | Result | Evidence |
|---|---|---|---|
| TC-SI-NOTI-01 | Notifications | Part pass | The local reminders (time-out and report) pass 13 unit tests (`reminders.spec.ts`). The server writes each notification row, and the in-app list shows it after a sync (FR-NOTI-05). The push step (FR-NOTI-03, FR-NOTI-04) is waived by D-77. Not done: the reminders on a device, offline. |

### 2.3 Level 4: functional system tests

| Test case | Title | Result | Evidence |
|---|---|---|---|
| TC-ST-OJT-02 | OJT week | Not run | The report with photos offline, the PDF export, and the share sheet need a device. The unit tests of the PDF pass (TC-CI-EXP-01). |
| TC-ST-OJT-05 | Profile and progress | Part pass | The unit part (D-82, contact number change and outbox) and the L2 test `tests/profile.test.ts` (6 tests, local stack) pass. The progress rule passes (TC-U-MON-01). Not done: the run on a device (profile and progress offline, contact number sync). |
| TC-ST-ADM-01 | Admin full cycle | Pass | The S3 part passed on 2026-11-08 (S3 report, section 2.4). The CSV export part (FR-EXP-03) passed on 2026-11-25. |

### 2.4 Level 4: quality system tests

| Test case | Title | Result | Evidence |
|---|---|---|---|
| TC-ST-Q-PE-01 | Time-in speed and taps | Part pass | 2 taps from Home. 10 offline punches: 886 to 936 ms, median 898 ms, on the emulator (2026-11-10). Not done: the run on a real phone (OBS-S2-01: the margin to 1 s is small). |
| TC-ST-Q-PE-02 | Start time and app size | Not run | Needs the release APK on a real phone. The GitHub APK run passed (2026-12-06). Debug APK 24.1 MB; unsigned release APK 17.9 MB (local build). |
| TC-ST-Q-PE-03 | API load test | Pass | `dev`, 20 virtual users, script `ops/load-test.mjs`, after DEF-019: p95 456 ms, 0 errors (target 800 ms). Related lab evidence: section 5, note 1. |
| TC-ST-Q-PE-04 | Sync of a full outbox | Pass | 105 changes synced in about 6.7 s after the network returned (emulator, local stack, 2026-11-25, DEF-020 and D-80). Target 30 s. |
| TC-ST-Q-CO-01 | Device and browser matrix | Part pass | The manifest review passes: no unexpected background service. The exact-alarm permission and the device backup were removed (`3f4f0de`). Not done: the matrix of QR-FL-05 (only Android 15 emulator, Edge and Chromium desktop). |
| TC-ST-Q-CO-02 | API contract | Pass | The review of 2026-11-25: each `public` table (13), each policy, each RPC function, and each Edge Function is in `api-contract.md`. An L2 test calls each RPC function. The contract status line was updated. |
| TC-ST-Q-IC-01 | Usability test | Not run | Needs 10 test users (5 OJT, 3 facilitator, 2 admin). See section 7, item 1. |
| TC-ST-Q-IC-02 | Accessibility test | Part pass | axe: 0 violations on 7 admin web pages (desktop width) after DEF-022 (zoom, contrast, focusable regions). The 48 dp touch targets were fixed in code (DEF-025). Not done: touch targets on a device, 200% font size, TalkBack, mobile contrast. |
| TC-ST-Q-IC-03 | Error protection and status | Part pass | The audit of 2026-11-25 found gaps. Fixes in `dc02990`: confirmations, field errors, and a sync badge (icon and text) on each record. Unit tests pass. Not done: a repeat audit and a device check. Known limit: the login page shows no network status (finding F7, not decided). |
| TC-ST-Q-RE-01 | Offline availability | Pass | 11 OJT routes in airplane mode after one online login (2026-11-25). The facilitator offline cycle passed in TC-ST-FAC-01 (S3). |
| TC-ST-Q-RE-02 | Backup restore | Not run | The weekly backup exists, and a decrypt test passed (2026-10-26). No restore to a new database is recorded. Needs the backup passphrase of the user. The restore script `ops/prepare-restore.py` exists. |
| TC-ST-Q-RE-03 | Pause drill | Waived (D-79) | The user waived the drill on 2026-11-25. Related passes: TC-SI-SYNC-06 (S2) and TC-ST-Q-RE-05. |
| TC-ST-Q-RE-04 | Rebuild drill | Not run | Same cause as TC-ST-Q-RE-02. The drill needs the newest backup and the passphrase. D-78 limits it to the database (no photos). |
| TC-ST-Q-RE-05 | Keep-alive check | Not run for S4 | It passed at the S1, S2, and S3 gates (2026-11-10). It must run again at this gate on `dev`: still open (not run after the final push). |
| TC-ST-Q-SE-01 | Security scans | Part pass | `npm audit --omit=dev`: 0 vulnerabilities (frontend and backend, 2026-12-05). Supabase security advisor on `dev`: 0 errors (2026-11-25). All 13 `public` tables have RLS (contract review). Not done: advisor run again after the S4 migrations, and a TLS check (still open). |
| TC-ST-Q-SE-02 | Secrets and logs | Part pass | Fixes: JSON log lines with a request ID (`d53b6a2`) and no fault injector in the release build (`dc02990`, `fault-setup.prod.ts`). A pattern scan of the tracked files (JWT, key, and token patterns) gives 0 hits. Only `.env.example` is tracked as an env file. Not done: a scan with a dedicated tool, a log check on `dev`, and a check of the release bundle (still open). |
| TC-ST-Q-SE-03 | Token storage on the device | Pass | The mobile app keeps tokens in secure storage. The web app uses `sessionStorage`. No `localStorage` use (review 2026-11-25). QR-SE-10 is not done, so the second condition does not apply. |
| TC-ST-Q-SE-04 | Record integrity | Pass | The migration `20261125140000_s4_integrity` adds the decision device ID, input checks, and the punch check. L2 tests (UPDATE and DELETE of a punch refused, concurrent decisions, concurrent same `op_id`) pass on the local stack. |
| TC-ST-Q-MA-01 | Static quality | Pass | Lint 0 errors, typecheck passes, strict mode on, feature import rule and complexity rule on. Backend coverage 92.7% of the rule items (76 of 82). Frontend line coverage 81.1% (2026-11-25), target 60%. |
| TC-ST-Q-FL-01 | Install and build | Part pass | Android (debug APK) and web builds come from one repository. iOS is not built (no Mac, D-15). The code review of statelessness passes. Not done: the APK install time, and the setup by a classmate (no `developer-setup.md` exists). |
| TC-ST-Q-SF-01 | Data protection | Part pass | The warning for changes unsynced 72 hours or more passes on the emulator (DEF-023). The denied location permission passes on the emulator. A sync error does not delete a record (TC-U-SYNC-06, DEF-024). The denied or failed camera passes in unit tests (D-81, DEF-027). Not done: the camera part on a device. |

### 2.5 Regression

Test plan, section 9, rule 2. The S4 work changed the sync engine, the outbox, the local database (DEF-024), the login restore (DEF-021), and `sync_push` (D-82). The L1 and L2 suites ran in full on 2026-12-05 (section 2). The device regression of the L3 and L4 tests of S1 to S3 did not run again on 2026-12-05. Device runs of 2026-11-25 cover TC-ST-Q-PE-04, TC-ST-Q-RE-01, and the TC-SI-AUTH-02 case of DEF-021. The device check of DEF-024 and DEF-025 is open (section 6).

## 3. Common gate rules (test plan, section 7)

| Rule | Result | Evidence |
|---|---|---|
| G1 All planned test cases run | No | 6 of 29 did not run. 13 ran in part. See section 2. |
| G2 "Must" test cases pass | No | See section 4. Five "Must" quality requirements have no result. |
| G3 Zero open S1 and S2 defects | Yes | Section 6. DEF-020, DEF-021, and DEF-024 are closed. |
| G4 Lint, type check, and builds pass | Yes | 2026-12-05. The Android release build is pending the GitHub APK run. |
| G5 Regression suites pass | Part | L1: 316 of 316. L2: 137 of 138 (local gateway only). Device regression: section 2.5. CI on the final push: pending. |
| G6 Coverage meets QR-MA-05 | Yes | Backend 92.7% (76 of 82 items), target 70%. Frontend 81.1% lines (2026-11-25), target 60%. |
| G7 This report exists | Yes | This file |
| G8 `PROGRESS.md` updated | Yes | Stage row, open issues, and session log (2026-12-05) |
| G9 Keep-alive check passes | Pending | TC-ST-Q-RE-05 at this gate: still open (not run after the final push). |

## 4. Stage exit criteria (test plan, section 8)

| Criterion | Result | Evidence |
|---|---|---|
| S3 gate passed (entry criterion) | Yes | 2026-11-10 |
| Test environment deployed with seed data | Yes | `dev` and the local stack |
| Common gate rules | No | Section 3 |
| Each quality requirement has a measured result in this report | No | Section 5. Of 54 quality requirements: 10 show "not measured", 1 "not met", 1 "pending", and 12 "part". |
| Each "Must" QR passes, or the user accepts a waiver in the decision log | No | Section 5 lists the "Must" quality requirements with no result and no waiver. |

## 5. Quality measures in this stage

Priority is in the second column. A result with "Part" means that a named part of the target is not measured.

| QR ID | Pri. | Target | Measured value | Result |
|---|---|---|---|---|
| QR-FS-01 | Must | 100% of "Must" FRs pass at S5 | S5 gate. Not measured now. | Not measured (S5) |
| QR-FS-02 | Must | Hours data set correct | TC-U-UTIL-01 to 05 pass (S1) and stay green in the 316 tests. | Pass |
| QR-FS-03 | Must | 2 taps or fewer | 2 taps from Home (emulator, 2026-11-10) | Pass |
| QR-PE-01 | Must | 1 s or less on the reference phone | Median 898 ms on the emulator. Real phone not measured (no phone). | Part |
| QR-PE-02 | Should | Cold start 3 s or less | Not measured: no release APK on a phone. The offline start in the DEF-021 test was a median of 3.3 s with the clock at +73 h. It is not a cold-start measure. | Not measured |
| QR-PE-03 | Should | p95 800 ms or less, 20 users | p95 456 ms, 0 errors (`dev`, after DEF-019) | Pass |
| QR-PE-04 | Must | 100 changes in 30 s | 105 changes in about 6.7 s (emulator) | Pass |
| QR-PE-05 | Must | Photo 500 KB or less | TC-CI-FILE-01 pass. A 7.5 MB image gave 234 KB (S2). | Pass |
| QR-PE-06 | Should | Release APK 25 MB or less | Debug APK 19.5 MB (S1). The release APK is not measured: pending the GitHub APK run. | Not measured |
| QR-PE-07 | Should | QR-PE-03 with the seed data | Same as QR-PE-03. Lab: note 1. | Pass |
| QR-CO-01 | Should | No background service | Manifest review (2026-11-25): none | Pass |
| QR-CO-02 | Must | The contract describes 100% | TC-ST-Q-CO-02 | Pass |
| QR-CO-03 | Must | PDF and CSV open in common tools | Unit tests only. No reader, Excel, or Sheets check. | Part |
| QR-IC-01 | Must | All users find the primary action in 10 s | Not measured: usability test not run | Not measured |
| QR-IC-02 | Must | 4 of 5 new users complete the tasks | Not measured: usability test not run | Not measured |
| QR-IC-03 | Must | Touch target 48 dp or more | Fixed in code (DEF-025). Not measured on a device. | Part |
| QR-IC-04 | Must | Confirmation and field errors | Audit gaps fixed in `dc02990`. No repeat audit. | Part |
| QR-IC-05 | Should | SUS 70 or more | Not measured: usability test not run | Not measured |
| QR-IC-06 | Must | Contrast 4.5:1, usable at 200% font | axe: 0 violations on 7 admin pages. 200% font size and mobile contrast not measured. | Part |
| QR-IC-07 | Should | All controls named, axe zero | axe: 0 violations on 7 admin pages. TalkBack not run. | Part |
| QR-IC-08 | Must | Network and sync status on each screen | Sync bar on each feature page. Sync badge on each record. The login page has no network status (F7). | Part |
| QR-RE-01 | Must | Zero open S1 and S2 defects at S5 | Zero open now (section 6). S5 gate. | Pass now |
| QR-RE-02 | Must | Offline functions work | TC-ST-Q-RE-01 pass (11 OJT routes), TC-ST-FAC-01 pass | Pass |
| QR-RE-03 | Must | 200 operations, zero duplicates | 200 of 200, zero duplicates (S2, again 2026-11-10) | Pass |
| QR-RE-04 | Must | 10 app stops, zero loss | 10 of 10 (S2, again 2026-11-10) | Pass |
| QR-RE-05 | Must | Backup 8 days or less, one restore test passes | The backup exists. The restore test did not run. | Not met |
| QR-RE-06 | Must | Two keep-alive sources, heartbeat under 48 h | Pass at the S3 gate (2026-11-10). S4 check: still open (not run after the final push). | Pending |
| QR-RE-07 | Must | Resume in 30 min, rebuild in 2 h, resend 30 days | Resend: TC-SI-SYNC-07 pass. Pause drill waived (D-79). Rebuild drill not run. | Part |
| QR-RE-08 | Must | 24 h backend not reachable, zero loss | 17-minute outage, zero loss, session kept (S2, again 2026-11-10). The app has no test clock. The pause drill is waived (D-79). | Part (D-79) |
| QR-SE-01 | Must | 100% access matrix tests pass | All ACL tests pass in the L2 run of 2026-12-05 | Pass |
| QR-SE-02 | Must | TLS 1.2 or later | `dev` runs on HTTPS. No TLS check recorded. The production check is TC-ST-DEP-01 (S5). | Not measured |
| QR-SE-03 | Must | Short tokens, secure storage | JWT 900 s (TC-U-AUTH-02). Secure storage reviewed. | Pass |
| QR-SE-04 | Must | bcrypt, 8 characters, no password in logs | Supabase Auth. Minimum 8 (TC-U-AUTH-01). The log review found no password (2026-11-25). | Pass |
| QR-SE-05 | Must | Input validation, append-only punches | L2 tests pass (S4 migration `20261125140000`) | Pass |
| QR-SE-06 | Must | User ID, device ID, server time | L2 tests pass for each punch and each decision | Pass |
| QR-SE-07 | Must | Audit log complete and read-only | TC-CI-AUD-01 pass (S3) and the L2 run of 2026-12-05 | Pass |
| QR-SE-08 | Must | Login rate limit | TC-U-AUTH-04 pass (S1). It did not run again in S4. | Pass (S1) |
| QR-SE-09 | Should | Zero high or critical, zero advisor errors | npm audit 0 (2026-12-05). Advisor 0 errors (2026-11-25). RLS on 13 tables. | Pass |
| QR-SE-10 | Could | SQLite encrypted | Not done | Not measured |
| QR-MA-01 | Must | Zero cross-feature imports | Lint 0 errors | Pass |
| QR-MA-02 | Should | Shared components | No check recorded in S4 | Not measured |
| QR-MA-03 | Must | JSON logs with a request ID, sync log of 200 events | JSON log fix made (`d53b6a2`). Not checked on `dev`. The sync log of 200 events is not examined. | Part |
| QR-MA-04 | Must | Zero lint errors, strict mode, complexity 10 or less | Lint 0 errors, typecheck passes | Pass |
| QR-MA-05 | Must | Coverage 80% / 70% / 60% | Backend 92.7%. Frontend 81.1% lines. `data/sync` and `core/auth` were 92.3% and 93.8% in S3. | Pass |
| QR-FL-01 | Must | One repository for Android and web | Debug APK and web build from one repository. iOS needs a Mac (D-15, optional). | Pass |
| QR-FL-02 | Should | Stateless backend | Code review 2026-11-25 | Pass |
| QR-FL-03 | Must | APK installs in 2 min, new developer setup in 30 min | Not measured. No `developer-setup.md` exists. | Not measured |
| QR-FL-04 | Should | Storage replaceable | TC-CI-DB-01 pass (S1) | Pass |
| QR-FL-05 | Must | Android 11 or later, two latest Chrome, Edge, Firefox, Safari | Only the Android 15 emulator, Edge, and Chromium ran. Android 11, Firefox, and Safari did not run. | Part |
| QR-SF-01 | Must | CAUTION with count at logout and clear data | TC-ST-OJT-04 pass (S2, again 2026-11-10) | Pass |
| QR-SF-02 | Must | Sync issues and doubtful times visible | TC-SI-SYNC-05 and TC-ST-OJT-03 pass | Pass |
| QR-SF-03 | Must | No deletion of `pending` or `issue` records | TC-U-SYNC-06 pass. DEF-024 fix (one connection, one transaction at a time). | Pass |
| QR-SF-04 | Should | Warning at 72 hours | Pass on the emulator (DEF-023) | Pass |
| QR-SF-05 | Must | A denied permission does not stop a punch | Location: pass on the emulator. Camera: unit tests (D-81). Device test not run. | Part |

Notes:

1. Lab evidence for QR-PE-03 and QR-PE-07 (IT EL5 load lab, `docs/it-el5/evidence/performance/`). It ran on a lab database (local PostgreSQL 17.8, 89,547 synthetic rows), not on `dev`. It gives query times (EXPLAIN ANALYZE, median of 20 runs), not API times. Q-01 (admin dashboard, logged minutes of each OJT): 97.9 ms before and 0.07 ms after the lab change. Q-02 (audit log of one actor): 1.07 ms before and 0.26 ms after. Q-03 (first time-in of each OJT today): 8.8 ms before and 0.25 ms after. This evidence shows that the queries stay fast at 10 times the seed volume after the lab change. It does not replace the `dev` result of TC-ST-Q-PE-03.
2. Lab evidence for QR-RE-05 and QR-RE-07 (`docs/it-el5/evidence/recovery/E-DR-01-restore-test.txt`). A `pg_dump` backup of the lab database restored in 1.9 s with equal row counts (PASS). It shows the method. It is not the restore test of TC-ST-Q-RE-02 and TC-ST-Q-RE-04: those need the backup of `dev` (encrypted, `backup.yml`) and its passphrase. It does not close QR-RE-05.
3. Counts of the 54 quality requirements: 30 Pass (QR-RE-01 passes for now only; QR-SE-08 passes from S1), 12 Part, 1 Pending (QR-RE-06), 1 Not met (QR-RE-05), 10 Not measured (QR-FS-01, QR-PE-02, QR-PE-06, QR-IC-01, QR-IC-02, QR-IC-05, QR-SE-02, QR-SE-10, QR-MA-02, QR-FL-03).

## 6. Defects

Defects found in S4 (DEF-019 to DEF-027). DEF-018 was found in S3.

| Severity | Found | Closed | Open |
|---|---|---|---|
| S1 | 1 | 1 | 0 |
| S2 | 2 | 2 | 0 |
| S3 | 4 | 3 | 1 |
| S4 | 2 | 2 | 0 |

| ID | Severity | Status | Summary |
|---|---|---|---|
| DEF-019 | S3 | Closed | The punch list took 4.3 s at p95 with 20 users. The select policies called a function for each row. Fix: one set function for each query. Retest: p95 456 ms. |
| DEF-020 | S2 | Closed | 102 changes needed about 34 s to sync. Fix: batch the local calls and short tries after the network returns (D-80). Retest: 105 changes in about 6.7 s. |
| DEF-021 | S1 | Closed | An offline start with an expired token showed the login page. Fix: open at once from the stored session. Retest on the emulator at +73 h. |
| DEF-022 | S3 | Closed | axe findings on the admin web (zoom, badge contrast, focusable regions). Retest: 0 violations. |
| DEF-023 | S3 | Closed | The 72-hour warning (QR-SF-04) was missing. Added and checked on the emulator. |
| DEF-024 | S2 | Closed | A write during a transaction ran in that transaction (one connection). Fix: a queue. Two unit tests. No device run. |
| DEF-025 | S3 | Fixed, not closed | Nine mobile controls were smaller than 48 dp (QR-IC-03). Fixed in code. Not measured on a device. |
| DEF-026 | S4 | Closed | Wrong line numbers in the CSV import. Fixed. Two unit tests. |
| DEF-027 | S4 | Closed | A camera fault showed the permission message. Fixed. Unit test. |

NOTE: The static audits of 2026-11-25 (backend contract and security, mobile IC-03, sync) found about 20 smaller findings. They were fixed in `d53b6a2` and `dc02990` with no DEF number. The record is in `.orchestra/reports/s4-rev-*.md`. The project rule asks for a DEF entry for each defect. Decide if the entries are necessary (section 7, item 11).

Gate rule G3 (zero open S1 and S2 defects) passes.

## 7. Skipped tests, limits, and open issues

Tests that did not run, and what each one needs:

| # | Test or requirement | Cause | Needs |
|---|---|---|---|
| 1 | TC-ST-Q-IC-01 (QR-IC-01, QR-IC-02, QR-IC-05) | No test users | 10 people and the task script, or a waiver |
| 2 | QR-PE-01 and QR-PE-02 on a real phone; TC-ST-Q-PE-02 | No real phone; no release APK run | A phone, and the release APK from the GitHub run |
| 3 | TC-ST-OJT-02, the device part of TC-ST-OJT-05, TC-SI-NOTI-01 on a device, camera part of TC-ST-Q-SF-01 | Device runs not done after the S4 features | A device run (emulator or phone) |
| 4 | TalkBack, 200% font size, touch targets on a device (QR-IC-03, QR-IC-06, QR-IC-07) | No device check | A device run |
| 5 | TC-ST-Q-CO-01: Firefox, Safari, Android 11 (QR-FL-05) | No such device or browser; Safari needs a Mac | Devices, or a waiver |
| 6 | TC-ST-Q-FL-01: setup by a new developer (QR-FL-03) and APK install time | No classmate; `developer-setup.md` does not exist | A document and a tester, or a waiver |
| 7 | TC-ST-Q-RE-02 and TC-ST-Q-RE-04 (QR-RE-05, QR-RE-07): restore and rebuild | No record of a restore of the `dev` backup | The backup passphrase of the user. Then the run on the local stack. |
| 8 | TC-ST-Q-RE-03: pause drill | Waived (D-79) | None |
| 9 | Push notifications (FR-NOTI-03, FR-NOTI-04) | Deferred (D-77) | None |
| 10 | TC-ST-Q-SE-01, SE-02, RE-05, and the CORS L2 test on `dev` | Done 2026-12-06 (L2 on `dev`: all pass, CORS included); scans and keep-alive check: see the rows above | Developer |
| 11 | The audit findings have no DEF entry | Fixed in the same commits | Decision of the user |

Open limits:

1. The login page shows no network status (finding F7 of the IC-03 audit). QR-IC-08 says each mobile screen shows it. Fix it or accept the limit.
2. The offline start measure of DEF-021 (median 3.3 s at +73 h) is above the 3 s target of QR-PE-02 on the emulator. The real cold start is not measured.
3. The profile photo change of FR-PROF-02 (Could) is not built (D-82).
4. The Edge Function `create` has two steps (TC-CI-ADM-02 server part).
5. `docs/06-user-docs/how-to-run-guide.md` now agrees with the app. The manuals `user-manual.md` and `admin-manual.md` exist.
6. The planned dates and the due date of D-75 (2026-11-27) passed. The user must give a new due date (open issue DUE-02).

## 8. Decision

The S4 gate does NOT pass on 2026-12-05.

Reasons:

1. G1 fails: 6 of 29 test cases did not run, and 13 ran in part.
2. G2 fails: these "Must" quality requirements have no result and no waiver: QR-IC-01, QR-IC-02, QR-FL-03, QR-SE-02 (TLS part), and QR-RE-05 (no restore test). QR-FS-01 is S5 work.
3. These "Must" quality requirements have part results: QR-PE-01, QR-FL-05, QR-IC-03, QR-IC-04, QR-IC-06, QR-IC-08, QR-CO-03, QR-SF-05, QR-MA-03, QR-RE-07, and QR-RE-08. D-79 waives the pause drill only.

What works: zero open S1 and S2 defects. Lint, typecheck, build, 316 of 316 unit tests, and 137 of 138 L2 tests pass. The backend and the offline core have measured results. The S4 functions (MON, EXP, NOTI local, AUD, profile contact, CSV import) are built and tested at unit and L2 level.

Do not start S5 (release) until the user decides each item in section 7. The user can pass the gate in two ways: run the tests, or accept a waiver for each item in the decision log (next ID D-83). Only the project owner can approve a waiver.

Done after the final push (2026-12-06): the migration `20261205120000_s4_profile_contact` is on `dev` (`20261125140000_s4_integrity` was already there); CI passes on `dev` (frontend and all backend L2 tests, the CORS test included); the GitHub APK workflow passes (debug APK 24.1 MB; unsigned release APK 17.9 MB in a local build). The keep-alive workflow passed on 2026-12-05. TC-ST-Q-RE-05 as a full gate check, and the security advisor run on `dev`, are still open.
