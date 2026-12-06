// TC-CI-MON-01 (FR-MON-05, D-83): the admin analytics RPCs `analytics_refresh` and `analytics_data`.
// The warehouse is in the schema `dw`. Only an admin can refresh it or read it.
// The tests do not count rows that other tests change. They compare the warehouse with admin_dashboard()
// at the same time, and they compare two refreshes with each other.
// NOTE: One test pushes one time-in punch of ojt4 (punches are append-only, D-05). It stays on the project.
import { randomUUID } from 'node:crypto';
import { beforeAll, describe, expect, it } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { SEED, newClient, signedIn } from './helpers';

interface Run {
  run_id: number;
  status: string;
  trigger: string;
  started_at: string;
  ended_at: string;
  days_reloaded: number;
  attendance_rows: number;
  report_rows: number;
  rejected_rows: number;
}

interface Analytics {
  last_run: Run | null;
  batches: { id: string; name: string }[];
  kpis: { ojts: number; total_minutes: number; hours: number; late_day_pct: number | null; approved_pct: number | null };
  weekly_hours: { batch_id: string; batch_name: string; week_start: string; avg_hours: number }[];
  behind: { company_id: string; company_name: string; ojts: number; behind: number; behind_pct: number }[];
  review_time: { facilitator_id: string; facilitator_name: string; expected: number; avg_hours: number | null }[];
  late_by_weekday: { iso_dow: number; late_pct: number; days: number }[];
}

interface DashRow {
  ojt_id: string;
  batch_id: string;
  logged_minutes: number;
}

let admin: SupabaseClient;

beforeAll(async () => {
  admin = await signedIn(SEED.admin.email);
});

async function refresh(): Promise<Run> {
  const { data, error } = await admin.rpc('analytics_refresh');
  expect(error).toBeNull();
  return data as Run;
}

async function analytics(batch: string | null = null): Promise<Analytics> {
  const { data, error } = await admin.rpc('analytics_data', batch ? { p_batch: batch } : {});
  expect(error).toBeNull();
  return data as Analytics;
}

/** All rows of admin_dashboard(). The API gives at most 1000 rows in one response, so read all pages. */
async function dashboard(): Promise<DashRow[]> {
  const all: DashRow[] = [];
  for (let from = 0; ; from += 1000) {
    const { data, error } = await admin.rpc('admin_dashboard').range(from, from + 999);
    expect(error).toBeNull();
    all.push(...((data ?? []) as DashRow[]));
    if (!data || data.length < 1000) {
      return all;
    }
  }
}

const sum = (rows: DashRow[]) => rows.reduce((t, r) => t + Number(r.logged_minutes), 0);

describe('TC-CI-MON-01 analytics access (QR-SE-01)', () => {
  for (const who of ['ojt1', 'fac1'] as const) {
    it(`TC-CI-MON-01 ${who} cannot refresh or read the analytics (42501)`, async () => {
      const client = await signedIn(SEED[who].email);
      const r1 = await client.rpc('analytics_refresh');
      expect(r1.error?.code).toBe('42501');
      expect(r1.data).toBeNull();
      const r2 = await client.rpc('analytics_data');
      expect(r2.error?.code).toBe('42501');
      expect(r2.data).toBeNull();
    });
  }

  it('TC-CI-MON-01 the anon key cannot refresh or read the analytics', async () => {
    const anon = newClient();
    const r1 = await anon.rpc('analytics_refresh');
    expect(r1.error).not.toBeNull();
    expect(r1.data).toBeNull();
    const r2 = await anon.rpc('analytics_data');
    expect(r2.error).not.toBeNull();
    expect(r2.data).toBeNull();
  });

  it('TC-CI-MON-01 the Data API does not give the warehouse schema', async () => {
    const client = await signedIn(SEED.ojt1.email);
    const { data, error } = await client.schema('dw').from('fact_attendance_day').select('*').limit(1);
    expect(error).not.toBeNull();
    expect(data).toBeNull();
  });
});

describe('TC-CI-MON-01 analytics refresh and data', () => {
  it('TC-CI-MON-01 the admin refreshes the warehouse and reads the analytics of the last run', async () => {
    const run = await refresh();
    expect(run.status).toBe('ok');
    expect(run.trigger).toBe('admin');
    expect(run.run_id).toBeGreaterThan(0);
    expect(new Date(run.ended_at).getTime()).toBeGreaterThanOrEqual(new Date(run.started_at).getTime());
    const data = await analytics();
    expect(data.last_run?.run_id).toBe(run.run_id);
    expect(Object.keys(data).sort()).toEqual(
      ['batches', 'behind', 'kpis', 'last_run', 'late_by_weekday', 'review_time', 'weekly_hours'],
    );
    expect(data.batches.map((b) => b.id)).toContain(SEED.batch1);
    for (const d of data.late_by_weekday) {
      expect(d.iso_dow).toBeGreaterThanOrEqual(1);
      expect(d.iso_dow).toBeLessThanOrEqual(5);
      expect(d.late_pct).toBeGreaterThanOrEqual(0);
      expect(d.late_pct).toBeLessThanOrEqual(100);
    }
    for (const c of data.behind) {
      expect(c.behind).toBeLessThanOrEqual(c.ojts);
    }
    expect(data.behind.length).toBeLessThanOrEqual(10);
  });

  it('TC-CI-MON-01 a second refresh with no change reloads no day and gives the same data (idempotent)', async () => {
    await refresh();
    const before = await analytics();
    const run = await refresh();
    expect(run.days_reloaded).toBe(0);
    expect(run.attendance_rows).toBe(0);
    const after = await analytics();
    expect(after.last_run?.run_id).toBe(run.run_id);
    const { last_run: _a, ...restBefore } = before;
    const { last_run: _b, ...restAfter } = after;
    expect(restAfter).toEqual(restBefore);
  });

  it('TC-CI-MON-01 a new punch reloads only the days of that OJT', async () => {
    await refresh();
    const ojt4 = await signedIn(SEED.ojt4.email);
    const id = randomUUID();
    const payload = {
      id,
      ojt_id: SEED.ojt4.id,
      type: 'in',
      device_time: new Date().toISOString(),
      time_zone: 'Asia/Manila',
      clock_offset_s: 0,
      lat: 14.6996,
      lng: 120.9842,
      accuracy_m: 5,
      photo_id: null,
      device_id: 'l2-test-device',
      corrects_punch_id: null,
    };
    const push = await ojt4.rpc('sync_push', {
      p_ops: [{ op_id: randomUUID(), entity: 'punches', entity_id: id, op_type: 'create', payload, base_version: null }],
      p_device_now: new Date().toISOString(),
    });
    expect(push.error).toBeNull();
    const run = await refresh();
    expect(run.days_reloaded).toBeGreaterThan(0);
    expect(run.attendance_rows).toBeGreaterThan(0);
    expect(run.attendance_rows).toBeLessThanOrEqual(run.days_reloaded);
  });

  it('TC-CI-MON-01 reconciliation: the warehouse minutes are the admin_dashboard() logged minutes, for each batch', async () => {
    await refresh();
    const rows = await dashboard();
    const all = await analytics();
    expect(all.kpis.total_minutes).toBe(sum(rows));
    const batches = [...new Set(rows.map((r) => r.batch_id))];
    expect(batches.length).toBeGreaterThan(0);
    for (const batch of batches) {
      const one = await analytics(batch);
      expect(one.kpis.total_minutes, `batch ${batch}`).toBe(sum(rows.filter((r) => r.batch_id === batch)));
    }
  });

  it('TC-CI-MON-01 the batch filter gives only the series of that batch', async () => {
    await refresh();
    const all = await analytics();
    const one = await analytics(SEED.batch1);
    expect(one.weekly_hours.every((w) => w.batch_id === SEED.batch1)).toBe(true);
    expect(one.kpis.ojts).toBeLessThanOrEqual(all.kpis.ojts);
    expect(one.kpis.total_minutes).toBeLessThanOrEqual(all.kpis.total_minutes);
    // The filter list stays complete, so the admin can change the batch.
    expect(one.batches).toEqual(all.batches);
  });

  it('TC-CI-MON-01 a batch with no warehouse data gives empty series', async () => {
    const none = await analytics(randomUUID());
    expect(none.kpis.ojts).toBe(0);
    expect(none.kpis.total_minutes).toBe(0);
    expect(none.weekly_hours).toEqual([]);
    expect(none.behind).toEqual([]);
    expect(none.review_time).toEqual([]);
    expect(none.late_by_weekday).toEqual([]);
  });
});
