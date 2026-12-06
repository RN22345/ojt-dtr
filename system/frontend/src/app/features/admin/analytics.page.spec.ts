// TC-U-MON-02 (FR-MON-05, D-83) at page level: the analytics page shows the KPI tiles, the four visuals with
// a table view, the batch filter, and "Refresh data" with the time of the last run.
import { Component, input } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { AdminApi } from '../../data/admin/admin-api.service';
import { AdminError, AnalyticsData } from '../../data/admin/admin-models';
import { NETWORK } from '../../plugins/network.plugin';
import { PageHeaderComponent } from '../../shared/page-header/page-header.component';
import { AdminPageComponent } from './admin-page.component';
import { AdminAnalyticsPage } from './analytics.page';

@Component({ selector: 'app-page-header', template: '' })
class HeaderStubComponent {
  readonly title = input('');
}

const DATA: AnalyticsData = {
  lastRun: {
    runId: 3, startedAt: '2026-12-05T18:00:00Z', endedAt: '2026-12-05T18:00:01Z', status: 'ok', trigger: 'schedule',
    daysReloaded: 2, attendanceRows: 2, reportRows: 8, rejectedRows: 0,
  },
  batches: [{ id: 'b1', name: 'Batch 1' }, { id: 'b2', name: 'Batch 2' }],
  kpis: { ojts: 5, totalMinutes: 60_000, hours: 1000, lateDayPct: 12.5, approvedPct: 80 },
  weeklyHours: [
    { batchId: 'b1', batchName: 'Batch 1', weekStart: '2026-10-05', avgHours: 38 },
    { batchId: 'b1', batchName: 'Batch 1', weekStart: '2026-10-12', avgHours: 41 },
  ],
  behind: [{ companyId: 'c1', companyName: 'Acme', ojts: 4, behind: 1, behindPct: 25 }],
  reviewTime: [
    { facilitatorId: 'f1', facilitatorName: 'Fe', expected: 6, missingPct: 0, latePct: 10, avgHours: 30 },
    { facilitatorId: 'f2', facilitatorName: 'Gil', expected: 2, missingPct: 100, latePct: null, avgHours: null },
  ],
  lateByWeekday: [{ isoDow: 1, latePct: 20, days: 5 }, { isoDow: 2, latePct: 0, days: 5 }],
};

describe('admin analytics page (FR-MON-05, TC-U-MON-02)', () => {
  let online = true;
  const api = {
    analytics: vi.fn(async (_batch?: string) => DATA),
    refreshAnalytics: vi.fn(async () => DATA.lastRun),
  };

  beforeEach(() => {
    vi.clearAllMocks();
    api.analytics.mockImplementation(async () => DATA);
    online = true;
    TestBed.resetTestingModule();
    TestBed.configureTestingModule({
      providers: [
        { provide: AdminApi, useValue: api },
        { provide: NETWORK, useValue: { isOnline: async () => online, onChange: async () => () => undefined } },
      ],
    });
    TestBed.overrideComponent(AdminPageComponent, {
      remove: { imports: [PageHeaderComponent] },
      add: { imports: [HeaderStubComponent] },
    });
  });

  async function render() {
    const fixture = TestBed.createComponent(AdminAnalyticsPage);
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    const q = (id: string) => el.querySelector(`[data-testid="${id}"]`) as (HTMLElement & { disabled?: boolean }) | null;
    const page = fixture.componentInstance as unknown as { selectBatch(id: string): void; refresh(): Promise<void> };
    const settle = async () => {
      await fixture.whenStable();
      fixture.detectChanges();
    };
    return { fixture, el, q, page, settle };
  }

  it('shows the KPI tiles and the time of the last run', async () => {
    const { el, q } = await render();
    expect(api.analytics).toHaveBeenCalledWith('');
    expect(q('kpi-ojts')!.textContent).toContain('5');
    expect(q('kpi-hours')!.textContent).toContain('1,000 h');
    expect(el.textContent).toContain('12.5%');
    expect(el.textContent).toContain('80%');
    expect(q('last-run')!.textContent).toContain('Last refresh: Dec 6, 2026, 2:00 AM');
  });

  it('shows the four charts and a table view of each chart', async () => {
    const { q } = await render();
    const chart = q('v01-chart')!;
    expect(chart.querySelectorAll('polyline')).toHaveLength(1);
    expect(chart.getAttribute('role')).toBe('img');
    expect(q('v02-chart')!.textContent).toContain('1 of 4');
    // V03 shows only the facilitators with a decision. The table shows all.
    expect(q('v03-chart')!.querySelectorAll('li')).toHaveLength(1);
    expect(q('v03-table')!.querySelectorAll('tbody tr')).toHaveLength(2);
    expect(q('v04-chart')!.textContent).toContain('Monday');
    const summaries = ['v01-table', 'v02-table', 'v03-table', 'v04-table'].map(
      (id) => q(id)!.closest('details')!.querySelector('summary')!.textContent,
    );
    expect(summaries.every((t) => t!.includes('Table view'))).toBe(true);
  });

  it('reads the data of the selected batch', async () => {
    const { page, settle } = await render();
    page.selectBatch('b2');
    await settle();
    expect(api.analytics).toHaveBeenLastCalledWith('b2');
  });

  it('shows a loading text, and ignores the response of an older batch selection', async () => {
    let releaseOld!: (d: AnalyticsData) => void;
    api.analytics.mockImplementationOnce(() => new Promise<AnalyticsData>((r) => (releaseOld = r)));
    const fixture = TestBed.createComponent(AdminAnalyticsPage);
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('[data-testid="loading"]')?.textContent).toContain('Getting the data');
    const page = fixture.componentInstance as unknown as { selectBatch(id: string): void };
    page.selectBatch('b2');
    await fixture.whenStable();
    releaseOld({ ...DATA, kpis: { ...DATA.kpis, ojts: 99 } });
    await fixture.whenStable();
    fixture.detectChanges();
    expect(el.querySelector('[data-testid="kpi-ojts"]')!.textContent).toContain('5');
    expect(el.querySelector('[data-testid="loading"]')).toBeNull();
  });

  it('refreshes the warehouse, then reads the data again and shows a notice', async () => {
    const { q, settle, el } = await render();
    q('refresh')!.click();
    await settle();
    await vi.waitFor(() => expect(api.analytics).toHaveBeenCalledTimes(2));
    await settle();
    expect(api.refreshAnalytics).toHaveBeenCalledOnce();
    expect(el.querySelector('[data-testid="notice"]')?.textContent).toContain('new data');
  });

  it('shows an error when the refresh fails', async () => {
    api.refreshAnalytics.mockRejectedValueOnce(new AdminError('forbidden'));
    const { page, settle, el } = await render();
    await page.refresh();
    await settle();
    expect(el.querySelector('[data-testid="error"]')?.textContent).toContain('Only an active admin can do this.');
  });

  it('asks for a refresh when the warehouse has no run, and shows no chart for empty series', async () => {
    api.analytics.mockImplementation(async () => ({
      ...DATA, lastRun: null, weeklyHours: [], behind: [], reviewTime: [], lateByWeekday: [],
    }));
    const { q, el } = await render();
    expect(q('last-run')?.textContent).toContain('Refresh data');
    expect(q('v01-chart')).toBeNull();
    expect(el.textContent).toContain('No data for this selection.');
  });

  it('disables "Refresh data" while offline', async () => {
    online = false;
    const { q, settle } = await render();
    await vi.waitFor(async () => {
      await settle();
      expect(q('refresh')?.disabled).toBe(true);
    });
  });
});
