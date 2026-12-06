// Chart values of the admin analytics page (FR-MON-05, D-83). Pure functions, so the unit tests need no page.
// The charts are plain SVG and CSS bars. The app adds no chart library.
import { AnalyticsData } from '../../data/admin/admin-models';

/** The colors of the batch lines, in a fixed order (Ionic color names). */
export const SERIES_COLORS = ['primary', 'warning', 'tertiary', 'success', 'danger', 'medium'] as const;

/** The work hours of a full week (5 days of 8 hours), the target line of V01. */
export const WEEK_TARGET_HOURS = 40;
/** The review time target of V03 in hours (two days). */
export const REVIEW_TARGET_HOURS = 48;

export interface LinePoint {
  x: number;
  y: number;
  label: string;
}

export interface LineSeries {
  name: string;
  color: string;
  points: LinePoint[];
  /** The `points` attribute of the SVG polyline. */
  path: string;
}

export interface LineChart {
  width: number;
  height: number;
  /** The plot area inside the SVG. */
  left: number;
  right: number;
  top: number;
  bottom: number;
  yTicks: { y: number; label: string }[];
  xLabels: { x: number; label: string }[];
  targetY: number | null;
  series: LineSeries[];
}

const round1 = (v: number) => Math.round(v * 10) / 10;

/** Short date text of a week start, for example "Oct 5". The date is a calendar date (no time zone). */
export function weekLabel(date: string): string {
  const [y, m, d] = date.split('-').map(Number);
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' });
}

/** V01: one line for each batch over the weeks. The y axis starts at 0 and shows the 40-hour target. */
export function weeklyHoursChart(rows: AnalyticsData['weeklyHours'], width = 640, height = 240): LineChart {
  const left = 40;
  const right = width - 12;
  const top = 12;
  const bottom = height - 28;
  const weeks = [...new Set(rows.map((r) => r.weekStart))].sort();
  const max = Math.max(WEEK_TARGET_HOURS + 8, ...rows.map((r) => r.avgHours));
  const yMax = Math.ceil(max / 10) * 10;
  const xOf = (i: number) => (weeks.length <= 1 ? (left + right) / 2 : left + (i * (right - left)) / (weeks.length - 1));
  const yOf = (v: number) => bottom - (v / yMax) * (bottom - top);

  const names: { id: string; name: string }[] = [];
  for (const r of rows) {
    if (!names.some((n) => n.id === r.batchId)) {
      names.push({ id: r.batchId, name: r.batchName });
    }
  }
  const series = names.map((n, i) => {
    const points = rows
      .filter((r) => r.batchId === n.id)
      .map((r) => ({ x: round1(xOf(weeks.indexOf(r.weekStart))), y: round1(yOf(r.avgHours)), label: `${weekLabel(r.weekStart)}: ${r.avgHours} h` }));
    return {
      name: n.name,
      color: SERIES_COLORS[i % SERIES_COLORS.length],
      points,
      path: points.map((p) => `${p.x},${p.y}`).join(' '),
    };
  });
  const step = Math.max(1, Math.ceil(weeks.length / 8));
  return {
    width,
    height,
    left,
    right,
    top,
    bottom,
    yTicks: [0, 0.25, 0.5, 0.75, 1].map((f) => ({ y: round1(yOf(f * yMax)), label: String(round1(f * yMax)) })),
    xLabels: weeks
      .map((w, i) => ({ x: round1(xOf(i)), label: weekLabel(w) }))
      .filter((_, i) => i % step === 0),
    targetY: rows.length ? round1(yOf(WEEK_TARGET_HOURS)) : null,
    series,
  };
}

/** The width of a bar in percent of the largest value (or of `max`). */
export function barWidth(value: number | null, values: (number | null)[], max = 0): number {
  const top = Math.max(max, ...values.map((v) => v ?? 0));
  return top > 0 && value ? round1((value / top) * 100) : 0;
}

const WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

/** The name of an ISO weekday (1 = Monday). */
export function weekdayName(isoDow: number): string {
  return WEEKDAYS[isoDow - 1] ?? String(isoDow);
}

/** A percent with one decimal, or a dash when there is no value. */
export function pct(value: number | null): string {
  return value === null ? '–' : `${value}%`;
}

/** Hours with one decimal and thousands separators, or a dash when there is no value. */
export function hoursText(value: number | null): string {
  return value === null ? '–' : `${value.toLocaleString('en-US', { maximumFractionDigits: 1 })} h`;
}

/** The time of the last ETL run in Asia/Manila, for example "Dec 6, 2026, 11:40 AM". */
export function runTime(iso: string | null | undefined): string {
  if (!iso) {
    return '';
  }
  return new Date(iso).toLocaleString('en-US', {
    timeZone: 'Asia/Manila',
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  }).replace(/\u202f/g, ' ');
}
