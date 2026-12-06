// Admin analytics (FR-MON-05, D-83): KPI tiles and four visuals from the warehouse `dw`, a batch filter,
// "Refresh data" (runs the ETL on the server), and a table view of each visual (QR-IC-06).
import { ChangeDetectionStrategy, Component, OnInit, computed, inject, signal } from '@angular/core';
import { IonButton, IonSelect, IonSelectOption } from '@ionic/angular';
import { AdminApi } from '../../data/admin/admin-api.service';
import { AnalyticsData } from '../../data/admin/admin-models';
import { STRINGS } from '../../shared/strings';
import { ADM_STRINGS } from '../../shared/strings-adm';
import { StatTileComponent } from '../../shared/ui/stat-tile.component';
import { AdminOnline } from './admin-online.service';
import { errorMessage } from './admin-forms';
import { AdminPageComponent } from './admin-page.component';
import {
  REVIEW_TARGET_HOURS,
  barWidth,
  hoursText,
  pct,
  runTime,
  weekLabel,
  weekdayName,
  weeklyHoursChart,
} from './analytics-logic';

@Component({
  selector: 'app-admin-analytics-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [AdminPageComponent, StatTileComponent, IonButton, IonSelect, IonSelectOption],
  template: `
    <app-admin-page [title]="pages.adminAnalytics" [error]="error()" [notice]="notice()">
      <p class="adm-muted an-intro">{{ t.intro }}</p>
      <div class="adm-bar">
        <ion-select [label]="t.filterBatch" labelPlacement="stacked" fill="outline" interface="popover"
          [value]="batchId()" (ionChange)="selectBatch($any($event).detail.value ?? '')" data-testid="filter-batch">
          <ion-select-option value="">{{ s.all }}</ion-select-option>
          @for (b of batches(); track b.id) {
            <ion-select-option [value]="b.id">{{ b.name }}</ion-select-option>
          }
        </ion-select>
        <ion-button class="an-refresh" [disabled]="refreshing() || !online.online()" (click)="refresh()" data-testid="refresh">
          {{ refreshing() ? t.refreshing : t.refresh }}
        </ion-button>
        <span class="adm-muted" role="status" data-testid="last-run">{{ lastRunText() }}</span>
      </div>

      @if (loading() && !data()) {
        <p class="adm-muted" role="status" data-testid="loading">{{ t.loading }}</p>
      }
      @if (data(); as d) {
        <div class="adm-tiles an-kpis">
          <app-stat-tile [label]="t.kpiOjts" [value]="d.kpis.ojts" data-testid="kpi-ojts" />
          <app-stat-tile [label]="t.kpiHours" [value]="hoursText(d.kpis.hours)" data-testid="kpi-hours" />
          <app-stat-tile [label]="t.kpiLate" [value]="pct(d.kpis.lateDayPct)" color="danger" />
          <app-stat-tile [label]="t.kpiApproved" [value]="pct(d.kpis.approvedPct)" color="success" />
        </div>

        <div class="an-grid">
          <section class="an-card" aria-labelledby="an-v01">
            <h2 id="an-v01" class="adm-sub">{{ t.v01 }}</h2>
            <p class="adm-muted">{{ t.v01Note }}</p>
            @if (d.weeklyHours.length) {
              <svg class="an-line" [attr.viewBox]="'0 0 ' + line().width + ' ' + line().height" role="img"
                [attr.aria-label]="t.v01" data-testid="v01-chart">
                @for (tk of line().yTicks; track tk.y) {
                  <line class="an-grid-line" [attr.x1]="line().left" [attr.x2]="line().right" [attr.y1]="tk.y" [attr.y2]="tk.y" />
                  <text class="an-axis" [attr.x]="line().left - 6" [attr.y]="tk.y + 4" text-anchor="end">{{ tk.label }}</text>
                }
                @for (xl of line().xLabels; track xl.x) {
                  <text class="an-axis" [attr.x]="xl.x" [attr.y]="line().bottom + 18" text-anchor="middle">{{ xl.label }}</text>
                }
                @if (line().targetY !== null) {
                  <line class="an-target" [attr.x1]="line().left" [attr.x2]="line().right" [attr.y1]="line().targetY" [attr.y2]="line().targetY" />
                  <text class="an-axis" [attr.x]="line().right" [attr.y]="line().targetY! - 5" text-anchor="end">{{ t.v01Target }}</text>
                }
                @for (sr of line().series; track sr.name) {
                  <polyline class="an-series" [attr.points]="sr.path" [style.stroke]="'var(--ion-color-' + sr.color + ')'" />
                  @for (pt of sr.points; track pt.x) {
                    <circle [attr.cx]="pt.x" [attr.cy]="pt.y" r="3.5" [style.fill]="'var(--ion-color-' + sr.color + ')'">
                      <title>{{ sr.name }}, {{ pt.label }}</title>
                    </circle>
                  }
                }
              </svg>
              <ul class="an-legend">
                @for (sr of line().series; track sr.name) {
                  <li><span class="an-swatch" [style.background]="'var(--ion-color-' + sr.color + ')'"></span>{{ sr.name }}</li>
                }
              </ul>
            } @else {
              <p class="adm-muted">{{ t.noData }}</p>
            }
            <details>
              <summary>{{ t.tableView }}</summary>
              <div class="adm-scroll" tabindex="0">
                <table class="adm-table" data-testid="v01-table">
                  <thead><tr><th>{{ t.colBatch }}</th><th>{{ t.colWeek }}</th><th class="adm-num">{{ t.colAvgHours }}</th></tr></thead>
                  <tbody>
                    @for (w of d.weeklyHours; track w.batchId + w.weekStart) {
                      <tr><td>{{ w.batchName }}</td><td>{{ weekLabel(w.weekStart) }}</td><td class="adm-num">{{ w.avgHours }}</td></tr>
                    }
                  </tbody>
                </table>
              </div>
            </details>
          </section>

          <section class="an-card" aria-labelledby="an-v02">
            <h2 id="an-v02" class="adm-sub">{{ t.v02 }}</h2>
            <p class="adm-muted">{{ t.v02Note }}</p>
            @if (d.behind.length) {
              <ul class="an-bars" data-testid="v02-chart">
                @for (c of d.behind; track c.companyId) {
                  <li>
                    <span class="an-bar-label">{{ c.companyName }}</span>
                    <span class="an-bar-track"><span class="an-bar" [style.width.%]="barWidth(c.behindPct, behindValues(), 100)"></span></span>
                    <span class="an-bar-value">{{ pct(c.behindPct) }} ({{ t.behindOf(c.behind, c.ojts) }})</span>
                  </li>
                }
              </ul>
            } @else {
              <p class="adm-muted">{{ t.noData }}</p>
            }
            <details>
              <summary>{{ t.tableView }}</summary>
              <div class="adm-scroll" tabindex="0">
                <table class="adm-table" data-testid="v02-table">
                  <thead><tr><th>{{ t.colCompany }}</th><th class="adm-num">{{ t.colOjts }}</th><th class="adm-num">{{ t.colBehind }}</th><th class="adm-num">{{ t.colBehindPct }}</th></tr></thead>
                  <tbody>
                    @for (c of d.behind; track c.companyId) {
                      <tr><td>{{ c.companyName }}</td><td class="adm-num">{{ c.ojts }}</td><td class="adm-num">{{ c.behind }}</td><td class="adm-num">{{ c.behindPct }}</td></tr>
                    }
                  </tbody>
                </table>
              </div>
            </details>
          </section>

          <section class="an-card" aria-labelledby="an-v03">
            <h2 id="an-v03" class="adm-sub">{{ t.v03 }}</h2>
            <p class="adm-muted">{{ t.v03Note }}</p>
            @if (reviewed().length) {
              <ul class="an-bars" data-testid="v03-chart">
                @for (f of reviewed(); track f.facilitatorId) {
                  <li>
                    <span class="an-bar-label">{{ f.facilitatorName }}</span>
                    <span class="an-bar-track">
                      <span class="an-bar" [style.width.%]="barWidth(f.avgHours, reviewValues(), reviewTarget)"></span>
                      <span class="an-bar-target" [style.left.%]="barWidth(reviewTarget, reviewValues(), reviewTarget)"></span>
                    </span>
                    <span class="an-bar-value">{{ hoursText(f.avgHours) }}</span>
                  </li>
                }
              </ul>
            } @else {
              <p class="adm-muted">{{ t.noData }}</p>
            }
            <details>
              <summary>{{ t.tableView }}</summary>
              <div class="adm-scroll" tabindex="0">
                <table class="adm-table" data-testid="v03-table">
                  <thead><tr><th>{{ t.colFacilitator }}</th><th class="adm-num">{{ t.colExpected }}</th><th class="adm-num">{{ t.colMissing }}</th><th class="adm-num">{{ t.colSubmittedLate }}</th><th class="adm-num">{{ t.colReview }}</th></tr></thead>
                  <tbody>
                    @for (f of d.reviewTime; track f.facilitatorId) {
                      <tr><td>{{ f.facilitatorName }}</td><td class="adm-num">{{ f.expected }}</td><td class="adm-num">{{ pct(f.missingPct) }}</td><td class="adm-num">{{ pct(f.latePct) }}</td><td class="adm-num">{{ hoursText(f.avgHours) }}</td></tr>
                    }
                  </tbody>
                </table>
              </div>
            </details>
          </section>

          <section class="an-card" aria-labelledby="an-v04">
            <h2 id="an-v04" class="adm-sub">{{ t.v04 }}</h2>
            <p class="adm-muted">{{ t.v04Note }}</p>
            @if (d.lateByWeekday.length) {
              <ul class="an-bars" data-testid="v04-chart">
                @for (w of d.lateByWeekday; track w.isoDow) {
                  <li>
                    <span class="an-bar-label">{{ weekdayName(w.isoDow) }}</span>
                    <span class="an-bar-track"><span class="an-bar" [style.width.%]="barWidth(w.latePct, lateValues(), 0)"></span></span>
                    <span class="an-bar-value">{{ pct(w.latePct) }}</span>
                  </li>
                }
              </ul>
            } @else {
              <p class="adm-muted">{{ t.noData }}</p>
            }
            <details>
              <summary>{{ t.tableView }}</summary>
              <div class="adm-scroll" tabindex="0">
                <table class="adm-table" data-testid="v04-table">
                  <thead><tr><th>{{ t.colWeekday }}</th><th class="adm-num">{{ t.colLatePct }}</th><th class="adm-num">{{ t.colDays }}</th></tr></thead>
                  <tbody>
                    @for (w of d.lateByWeekday; track w.isoDow) {
                      <tr><td>{{ weekdayName(w.isoDow) }}</td><td class="adm-num">{{ w.latePct }}</td><td class="adm-num">{{ w.days }}</td></tr>
                    }
                  </tbody>
                </table>
              </div>
            </details>
          </section>
        </div>
      }
    </app-admin-page>
  `,
  styles: `
    .an-intro { margin: 0; }
    .adm-bar ion-button.an-refresh { min-height: 48px; }
    .an-kpis { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .an-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: var(--space-4);
    }
    .an-card {
      display: flex;
      flex-direction: column;
      gap: var(--space-2);
      min-width: 0;
      padding: var(--space-4);
      border: 1px solid var(--lb-panel-border);
      border-radius: var(--radius-s);
      background: var(--lb-panel);
    }
    .an-card .adm-muted { margin: 0; }
    .an-line { width: 100%; height: auto; }
    .an-grid-line { stroke: var(--lb-panel-border); stroke-width: 1; }
    .an-axis { fill: var(--ion-color-medium-shade); font-size: 11px; }
    .an-target { stroke: var(--ion-color-medium); stroke-width: 1; stroke-dasharray: 4 4; }
    .an-series { fill: none; stroke-width: 2; }
    .an-legend {
      display: flex;
      flex-wrap: wrap;
      gap: var(--space-3);
      margin: 0;
      padding: 0;
      list-style: none;
      font-size: 0.8125rem;
    }
    .an-swatch {
      display: inline-block;
      width: 12px;
      height: 12px;
      margin-inline-end: 6px;
      border-radius: 2px;
      vertical-align: -1px;
    }
    .an-bars {
      display: flex;
      flex-direction: column;
      gap: var(--space-2);
      margin: 0;
      padding: 0;
      list-style: none;
      font-size: 0.8125rem;
    }
    .an-bars li {
      display: grid;
      grid-template-columns: minmax(90px, 32%) 1fr minmax(64px, auto);
      gap: var(--space-2);
      align-items: center;
    }
    .an-bar-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .an-bar-track {
      position: relative;
      height: 14px;
      border-radius: 3px;
      background: var(--ion-color-light);
    }
    .an-bar {
      display: block;
      height: 100%;
      min-width: 2px;
      border-radius: 3px;
      background: var(--ion-color-primary);
    }
    .an-bar-target {
      position: absolute;
      top: -3px;
      bottom: -3px;
      border-left: 2px dashed var(--ion-color-medium-shade);
    }
    .an-bar-value {
      color: var(--ion-color-medium-shade);
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }
    details summary {
      display: flex;
      align-items: center;
      min-height: 48px;
      color: var(--ion-color-primary);
      font-weight: 600;
      font-size: 0.875rem;
      cursor: pointer;
    }
    details summary:focus-visible {
      outline: 2px solid var(--ion-color-primary);
      outline-offset: 2px;
    }
    details .adm-table { min-width: 0; }
    @media (max-width: 900px) {
      .an-grid { grid-template-columns: 1fr; }
      .an-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
  `,
})
export class AdminAnalyticsPage implements OnInit {
  private readonly api = inject(AdminApi);
  protected readonly online = inject(AdminOnline);
  protected readonly pages = STRINGS.pages;
  protected readonly s = ADM_STRINGS;
  protected readonly t = ADM_STRINGS.analytics;
  protected readonly reviewTarget = REVIEW_TARGET_HOURS;
  protected readonly pct = pct;
  protected readonly hoursText = hoursText;
  protected readonly barWidth = barWidth;
  protected readonly weekLabel = weekLabel;
  protected readonly weekdayName = weekdayName;

  protected readonly data = signal<AnalyticsData | null>(null);
  protected readonly batchId = signal('');
  protected readonly loading = signal(false);
  protected readonly refreshing = signal(false);
  protected readonly error = signal('');
  protected readonly notice = signal('');

  protected readonly batches = computed(() => this.data()?.batches ?? []);
  protected readonly line = computed(() => weeklyHoursChart(this.data()?.weeklyHours ?? []));
  protected readonly behindValues = computed(() => (this.data()?.behind ?? []).map((c) => c.behindPct));
  /** V03 shows only the facilitators with at least one decision. The table shows all. */
  protected readonly reviewed = computed(() => (this.data()?.reviewTime ?? []).filter((f) => f.avgHours !== null));
  protected readonly reviewValues = computed(() => this.reviewed().map((f) => f.avgHours));
  protected readonly lateValues = computed(() => (this.data()?.lateByWeekday ?? []).map((w) => w.latePct));
  protected readonly lastRunText = computed(() => {
    const run = this.data()?.lastRun;
    return run ? this.t.lastRun(runTime(run.endedAt ?? run.startedAt)) : this.data() ? this.t.noRun : '';
  });

  ngOnInit(): void {
    void this.load();
  }

  protected selectBatch(id: string): void {
    this.batchId.set(id);
    void this.load();
  }

  /** Runs the ETL on the server, then reads the data again. */
  protected async refresh(): Promise<void> {
    this.refreshing.set(true);
    this.error.set('');
    this.notice.set('');
    try {
      await this.api.refreshAnalytics();
      await this.load();
      this.notice.set(this.t.refreshed);
    } catch (e) {
      this.error.set(`${this.t.refreshFailed} ${errorMessage(e)}`);
    } finally {
      this.refreshing.set(false);
    }
  }

  /** The number of the newest load. A response of an older load (an earlier batch) is ignored. */
  private loadSeq = 0;

  protected async load(): Promise<void> {
    const seq = ++this.loadSeq;
    this.loading.set(true);
    this.error.set('');
    try {
      const data = await this.api.analytics(this.batchId());
      if (seq === this.loadSeq) {
        this.data.set(data);
      }
    } catch (e) {
      if (seq === this.loadSeq) {
        this.error.set(`${this.s.loadFailed} ${errorMessage(e)}`);
      }
    } finally {
      if (seq === this.loadSeq) {
        this.loading.set(false);
      }
    }
  }
}
