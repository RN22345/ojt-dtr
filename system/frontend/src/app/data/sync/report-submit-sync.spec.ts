import { TestBed } from '@angular/core/testing';
import { PlatformService } from '../../core/platform.service';
import { SUPABASE } from '../../core/supabase.client';
import { LocalDb } from '../local-db/local-db';
import { LOCAL_DB_OPENER, LocalDbService } from '../local-db/local-db.service';
import { migrate } from '../local-db/migrate';
import { SqlJsDb } from '../local-db/sqljs.db';
import { ReportRepository } from '../repositories/report.repository';
import { listOutbox } from './outbox';
import { SyncEngine } from './sync-engine';
import { PullResponse, PushOp, PushResponse, SyncTransport } from './sync-transport';

const OJT = '00000000-0000-4000-a000-000000000021';
const WEEK = '2026-11-30';
const NOW = new Date('2026-12-06T08:00:00.000Z');
const CONTENT = { tasksDone: 'a', skillsLearned: 'b', problems: '', nextPlans: '' };

/**
 * A fake server that follows the real rules: each change of the report row adds 1 to its version,
 * and a report event changes the status of the report. A pull gives nothing, because the real
 * pull holds back the rows of the last 2 seconds.
 */
class VersionedServer implements SyncTransport {
  report: { id: string; version: number; status: string } | null = null;
  results: { entity: string; opType: string; result: string; cause?: string }[] = [];

  /** Applies one operation. Returns the cause of a refusal, or null. */
  private apply(op: PushOp): string | null {
    const report = this.report;
    if (op.entity === 'weekly_reports' && op.op_type === 'create') {
      this.report = { id: op.entity_id, version: 1, status: 'draft' };
    } else if (op.entity === 'weekly_reports' && report) {
      if (op.base_version !== report.version) {
        return 'version';
      }
      report.version++;
    } else if (op.entity === 'report_events') {
      if (!report || !['draft', 'returned'].includes(report.status)) {
        return 'not_editable';
      }
      report.status = 'submitted';
      report.version++;
    }
    return null;
  }

  async push(ops: PushOp[]): Promise<PushResponse> {
    return {
      server_time: NOW.toISOString(),
      results: ops.map((op) => {
        const cause = this.apply(op);
        const result = cause ? 'conflict' : 'applied';
        this.results.push({ entity: op.entity, opType: op.op_type, result, cause: cause ?? undefined });
        const payload = op.payload as Record<string, unknown>;
        const record = op.entity === 'weekly_reports'
          ? { ...payload, id: op.entity_id, ojt_id: OJT, week_start: WEEK, status: this.report?.status, version: this.report?.version, deleted_at: null }
          : { ...payload, actor_id: OJT, created_at: NOW.toISOString(), version: 1, deleted_at: null };
        return cause ? { op_id: op.op_id, result: 'conflict' as const, cause } : { op_id: op.op_id, result: 'applied' as const, record };
      }),
    };
  }

  async pull(cursor: number): Promise<PullResponse> {
    return { epoch: 'e1', epoch_changed: false, server_time: NOW.toISOString(), records: [], cursor, has_more: false };
  }
}

describe('report submit and sync: version arithmetic', () => {
  let db: SqlJsDb;
  let server: VersionedServer;
  let engine: SyncEngine;
  let repo: ReportRepository;

  beforeEach(async () => {
    db = await SqlJsDb.create();
    await migrate(db);
    TestBed.resetTestingModule();
    TestBed.configureTestingModule({
      providers: [
        { provide: PlatformService, useValue: { platform: 'mobile' } },
        { provide: LOCAL_DB_OPENER, useValue: () => Promise.resolve(db as LocalDb) },
        { provide: SUPABASE, useValue: {} },
      ],
    });
    TestBed.inject(LocalDbService);
    repo = TestBed.inject(ReportRepository);
    server = new VersionedServer();
    engine = new SyncEngine({ db: async () => db, transport: server, userId: () => OJT, now: () => NOW });
  });
  afterEach(async () => {
    await db.close();
  });

  it('a new report that is submitted at once stays "submitted" locally after the sync', async () => {
    await repo.submit(OJT, WEEK, CONTENT, OJT, 'dev-1');
    await engine.requestSync();
    expect(server.results.every((r) => r.result === 'applied')).toBe(true);
    expect((await repo.getByWeek(OJT, WEEK))?.status).toBe('submitted');
  });

  it('a synced draft that is edited and submitted stays "submitted" locally after the sync', async () => {
    await repo.saveDraft(OJT, WEEK, CONTENT, OJT);
    await engine.requestSync();
    await repo.submit(OJT, WEEK, { ...CONTENT, tasksDone: 'a2' }, OJT, 'dev-1');
    await engine.requestSync();
    expect(server.results.every((r) => r.result === 'applied')).toBe(true);
    expect((await repo.getByWeek(OJT, WEEK))?.status).toBe('submitted');
    expect(await listOutbox(db, OJT)).toEqual([]);
  });
});
