// TC-U-MON-02 (FR-MON-05): chart values of the admin analytics page.
import { AnalyticsData } from '../../data/admin/admin-models';
import { barWidth, hoursText, pct, runTime, weekLabel, weekdayName, weeklyHoursChart } from './analytics-logic';

const W = (batchId: string, weekStart: string, avgHours: number): AnalyticsData['weeklyHours'][number] => ({
  batchId, batchName: `Batch ${batchId}`, weekStart, avgHours,
});

describe('analytics chart logic (FR-MON-05, TC-U-MON-02)', () => {
  it('makes one line for each batch, in the order of the data, on a shared week axis', () => {
    const chart = weeklyHoursChart([W('a', '2026-10-05', 40), W('a', '2026-10-12', 20), W('b', '2026-10-12', 10)], 400, 200);
    expect(chart.series.map((s) => s.name)).toEqual(['Batch a', 'Batch b']);
    expect(chart.series.map((s) => s.color)).toEqual(['primary', 'warning']);
    const [a, b] = chart.series;
    expect(a.points[0].x).toBe(chart.left);
    expect(a.points[1].x).toBe(chart.right);
    // Batch b has the second week only, so its point is on the right edge.
    expect(b.points[0].x).toBe(chart.right);
    expect(a.path.split(' ')).toHaveLength(2);
    expect(chart.xLabels.map((l) => l.label)).toEqual(['Oct 5', 'Oct 12']);
  });

  it('starts the y axis at 0, keeps room above the 40-hour target, and puts the target line', () => {
    const chart = weeklyHoursChart([W('a', '2026-10-05', 40)], 400, 200);
    expect(chart.yTicks[0]).toEqual({ y: chart.bottom, label: '0' });
    expect(Number(chart.yTicks.at(-1)!.label)).toBeGreaterThanOrEqual(48);
    expect(chart.targetY).toBe(chart.series[0].points[0].y);
  });

  it('grows the y axis for values above the target and puts a single week in the middle', () => {
    const chart = weeklyHoursChart([W('a', '2026-10-05', 61)], 400, 200);
    expect(chart.yTicks.at(-1)!.label).toBe('70');
    expect(chart.series[0].points[0].x).toBe((chart.left + chart.right) / 2);
  });

  it('gives an empty chart with no target for no data', () => {
    const chart = weeklyHoursChart([]);
    expect(chart.series).toEqual([]);
    expect(chart.targetY).toBeNull();
  });

  it('gives bar widths relative to the largest value or to the given maximum', () => {
    expect(barWidth(25, [25, 50])).toBe(50);
    expect(barWidth(50, [25, 50])).toBe(100);
    expect(barWidth(30, [30], 100)).toBe(30);
    expect(barWidth(null, [10])).toBe(0);
    expect(barWidth(0, [0])).toBe(0);
  });

  it('writes percents, hours, weekdays, and week starts', () => {
    expect(pct(12.5)).toBe('12.5%');
    expect(pct(null)).toBe('–');
    expect(hoursText(1234.5)).toBe('1,234.5 h');
    expect(hoursText(null)).toBe('–');
    expect(weekdayName(1)).toBe('Monday');
    expect(weekdayName(5)).toBe('Friday');
    expect(weekLabel('2026-12-28')).toBe('Dec 28');
  });

  it('writes the run time in Asia/Manila', () => {
    expect(runTime('2026-12-05T18:00:00Z')).toBe('Dec 6, 2026, 2:00 AM');
    expect(runTime(null)).toBe('');
  });
});
