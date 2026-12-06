// Typed models of the admin web app (D-70). The admin app reads the server only (D-13).
export type AdminRole = 'ojt' | 'facilitator' | 'admin';

export interface AdminUser {
  id: string;
  role: AdminRole;
  fullName: string;
  contactNo: string | null;
  status: 'active' | 'inactive';
}

export interface Company {
  id: string;
  name: string;
  address: string;
  photoRequired: boolean;
  locationRequired: boolean;
}

export interface Batch {
  id: string;
  name: string;
  startDate: string;
  endDate: string;
  requiredHours: number;
}

export interface Assignment {
  id: string;
  ojtId: string;
  facilitatorId: string;
  companyId: string;
  batchId: string;
  active: boolean;
}

export interface AssignmentInput {
  ojtId: string;
  facilitatorId: string;
  companyId: string;
  batchId: string;
}

/** One row of the RPC `admin_dashboard()`: one row for each active assignment. */
export interface DashboardRow {
  ojtId: string;
  ojtName: string;
  ojtStatus: string;
  companyId: string;
  companyName: string;
  batchId: string;
  batchName: string;
  facilitatorId: string;
  facilitatorName: string;
  requiredHours: number;
  loggedMinutes: number;
  lateReports: number;
  behind: boolean;
}

/** One row of the RPC `admin_export_reports()` (FR-EXP-03): one report of a batch. */
export interface ReportSummaryRow {
  ojtId: string;
  ojtName: string;
  companyName: string;
  facilitatorName: string;
  weekStart: string;
  status: string;
  updatedAt: string;
}

export interface AuditEntry {
  id: string;
  actorId: string | null;
  action: string;
  entity: string;
  entityId: string | null;
  beforeData: Record<string, unknown> | null;
  afterData: Record<string, unknown> | null;
  createdAt: string;
}

export interface AuditFilter {
  entity: string;
  actorId: string;
  /** First day (YYYY-MM-DD, Asia/Manila). Empty: no limit. */
  from: string;
  /** Last day (YYYY-MM-DD, Asia/Manila). Empty: no limit. */
  to: string;
}

export interface AuditPage {
  rows: AuditEntry[];
  total: number;
}

export interface NewUserInput {
  email: string;
  password: string;
  fullName: string;
  role: AdminRole;
  contactNo: string;
}

export interface UserChanges {
  fullName: string;
  contactNo: string;
  role: AdminRole;
}

/** One ETL run of the analytics warehouse (FR-MON-05, D-83). */
export interface AnalyticsRun {
  runId: number;
  startedAt: string;
  endedAt: string | null;
  status: string;
  trigger: string;
  daysReloaded: number;
  attendanceRows: number;
  reportRows: number;
  rejectedRows: number;
}

/** The data of the analytics page: the RPC `analytics_data(p_batch)` (FR-MON-05). Hours and percents have one decimal. */
export interface AnalyticsData {
  lastRun: AnalyticsRun | null;
  batches: { id: string; name: string }[];
  kpis: { ojts: number; totalMinutes: number; hours: number; lateDayPct: number | null; approvedPct: number | null };
  /** V01: average hours for each OJT, for each batch and week. */
  weeklyHours: { batchId: string; batchName: string; weekStart: string; avgHours: number }[];
  /** V02: OJTs behind schedule for each host company (top 10). */
  behind: { companyId: string; companyName: string; ojts: number; behind: number; behindPct: number }[];
  /** V03: review time of weekly reports for each facilitator. */
  reviewTime: {
    facilitatorId: string;
    facilitatorName: string;
    expected: number;
    missingPct: number | null;
    latePct: number | null;
    avgHours: number | null;
  }[];
  /** V04: late time-in rate for each weekday (1 = Monday to 5 = Friday). */
  lateByWeekday: { isoDow: number; latePct: number; days: number }[];
}

/** An error of the admin API. `code` is a code of the Edge Function, or `network`, `forbidden`, `duplicate`, `invalid_data`, `unknown`. */
export class AdminError extends Error {
  constructor(readonly code: string) {
    super(code);
  }
}
