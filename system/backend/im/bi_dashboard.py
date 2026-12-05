"""IT EL5 (IM103): BI visuals from the LogBound warehouse (schema dw).
lab.py calls build(). It writes one PNG for each visual and each batch filter (for the report) and one
self-contained HTML dashboard with a batch filter and a table view of each visual.
Colors: reference data-viz palette, categorical slots 1 to 3 in fixed order, one hue for magnitude.
"""
import html, io, json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SERIES = ["#257de0", "#f47230", "#00b894"]   # categorical slots 1-3 (batch identity, fixed order)
SEQ = "#257de0"                               # one hue for magnitude
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID,
                     "axes.labelcolor": TEXT2, "xtick.color": TEXT2, "ytick.color": TEXT2,
                     "axes.spines.top": False, "axes.spines.right": False})


def rows(psql, sql):
    out = psql(sql).strip()
    return [line.split("|") for line in out.splitlines() if line]


def q_weekly_hours(where):
    return f"""select b.batch_name, d.week_start, round(sum(f.worked_minutes) / 60.0 / (select count(distinct f2.ojt_key) from dw.fact_attendance_day f2
             where f2.batch_key = b.batch_key), 1)
      from dw.fact_attendance_day f join dw.dim_date d using (date_key) join dw.dim_batch b using (batch_key)
      where {where} group by b.batch_key, 1, 2 order by 1, 2"""


def q_behind(where):
    # Behind schedule = the logged hours are under 90% of the expected hours (8 h for each workday in the
    # batch dates up to the data cut-off), the rule of admin_dashboard().
    return f"""with o as (
        select f.company_key, f.ojt_key, sum(f.worked_minutes) / 60.0 as hours, b.start_date, b.end_date, b.required_hours
        from dw.fact_attendance_day f join dw.dim_batch b using (batch_key) where {where}
        group by 1, 2, 4, 5, 6),
      e as (select o.*, least(o.required_hours, 8 * (select count(*) from dw.dim_date d
              where d.full_date between o.start_date and least(o.end_date, date '2026-12-04') and not d.is_weekend)) as expected
            from o)
      select c.company_name, count(*), count(*) filter (where hours < 0.9 * expected),
             round(100.0 * count(*) filter (where hours < 0.9 * expected) / count(*), 1)
      from e join dw.dim_company c using (company_key) group by 1 having count(*) >= 5 order by 4 desc, 1 limit 10"""


def q_reports(where):
    return f"""select fa.facilitator_name, count(*),
        round(100.0 * count(*) filter (where r.status = 'missing') / count(*), 1),
        round(100.0 * count(*) filter (where r.submitted_late) / nullif(count(*) filter (where r.submitted_late is not null), 0), 1),
        round(avg(r.hours_to_decision), 1)
      from dw.fact_weekly_report r join dw.dim_facilitator fa using (facilitator_key) join dw.dim_batch b using (batch_key)
      where {where} group by 1 order by 5 desc nulls last"""


def q_arrival(where):
    return f"""select d.iso_dow, round(100.0 * avg(f.is_late::int), 1), count(*)
      from dw.fact_attendance_day f join dw.dim_date d using (date_key) join dw.dim_batch b using (batch_key)
      where {where} and not d.is_weekend group by 1 order by 1"""


def q_kpis(where):
    return f"""select count(distinct f.ojt_key), round(sum(f.worked_minutes) / 60.0), round(100.0 * avg(f.is_late::int), 1),
        (select round(100.0 * avg((r.status = 'approved')::int), 1) from dw.fact_weekly_report r
           join dw.dim_batch b using (batch_key) where {where})
      from dw.fact_attendance_day f join dw.dim_batch b using (batch_key) where {where}"""


def fig_to(fig, png_path):
    fig.savefig(png_path, dpi=200, bbox_inches="tight")
    buf = io.StringIO()
    fig.savefig(buf, format="svg", bbox_inches="tight")
    plt.close(fig)
    return buf.getvalue()[buf.getvalue().index("<svg"):]


def build(psql, out_dir: Path, report_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    batches = [r[0] for r in rows(psql, "select batch_name from dw.dim_batch order by start_date")]
    filters = [("All batches", "true")] + [(b, f"b.batch_name = '{b}'") for b in batches]
    panels = {}
    for fname, where in filters:
        key = "all" if fname == "All batches" else fname.split()[-1].lower()
        p = {}
        # BI-V01: average logged hours per OJT per week, one line per batch.
        data = rows(psql, q_weekly_hours(where))
        fig, ax = plt.subplots(figsize=(7.5, 3.4))
        for i, b in enumerate(batches):
            pts = [(r[1], float(r[2])) for r in data if r[0] == b]
            if pts:
                ax.plot([x for x, _ in pts], [y for _, y in pts], color=SERIES[i], lw=2, marker="o", ms=4, label=b)
        ax.axhline(40, color=TEXT2, lw=1, ls="--")
        ax.text(0, 40.5, "Target 40 h/week", fontsize=8, color=TEXT2)
        ax.set_ylabel("Hours per OJT"); ax.set_ylim(0, 48); ax.grid(axis="y", color=GRID)
        ax.tick_params(axis="x", rotation=60, labelsize=7)
        ax.legend(frameon=False, fontsize=8, loc="lower left", ncol=3)
        p["v01"] = (fig_to(fig, out_dir / f"BI-V01-weekly-hours-{key}.png"),
                    ["Batch", "Week start", "Avg hours per OJT"], data)
        # BI-V02: % of OJTs behind schedule by company (top 10).
        data = rows(psql, q_behind(where))
        fig, ax = plt.subplots(figsize=(7.5, 3.4))
        names = [r[0] for r in data][::-1]; vals = [float(r[3]) for r in data][::-1]
        ax.barh(names, vals, color=SEQ, height=0.6)
        for y, v, r in zip(range(len(vals)), vals, data[::-1]):
            ax.text(v + 0.5, y, f"{v:.0f}% ({r[2]} of {r[1]})", va="center", fontsize=8, color=TEXT2)
        ax.set_xlabel("OJTs behind schedule (%)"); ax.grid(axis="x", color=GRID); ax.set_xlim(0, max(vals + [10]) * 1.3)
        p["v02"] = (fig_to(fig, out_dir / f"BI-V02-behind-by-company-{key}.png"),
                    ["Company", "OJTs", "Behind", "Behind %"], data)
        # BI-V03: average hours from submit to decision, by facilitator.
        data = rows(psql, q_reports(where))
        data_s = [r for r in data if r[4]]
        fig, ax = plt.subplots(figsize=(7.5, 4.2))
        ax.barh([r[0] for r in data_s][::-1], [float(r[4]) for r in data_s][::-1], color=SEQ, height=0.6)
        ax.axvline(48, color=TEXT2, lw=1, ls="--"); ax.text(48.5, 0, "48 h", fontsize=8, color=TEXT2)
        ax.set_xlabel("Average hours from submit to decision"); ax.grid(axis="x", color=GRID)
        ax.tick_params(axis="y", labelsize=7)
        p["v03"] = (fig_to(fig, out_dir / f"BI-V03-review-time-{key}.png"),
                    ["Facilitator", "Expected reports", "Missing %", "Submitted late %", "Avg h to decision"], data)
        # BI-V04: late arrival rate by weekday.
        data = rows(psql, q_arrival(where))
        days = ["Mon", "Tue", "Wed", "Thu", "Fri"]
        fig, ax = plt.subplots(figsize=(7.5, 2.8))
        vals = [float(r[1]) for r in data]
        ax.bar(days[:len(vals)], vals, color=SEQ, width=0.55)
        for x, v in enumerate(vals):
            ax.text(x, v + 0.3, f"{v:.1f}%", ha="center", fontsize=8, color=TEXT2)
        ax.set_ylabel("Days with time-in after 08:15 (%)"); ax.grid(axis="y", color=GRID)
        p["v04"] = (fig_to(fig, out_dir / f"BI-V04-late-by-weekday-{key}.png"),
                    ["ISO weekday", "Late %", "OJT-days"], data)
        p["kpi"] = rows(psql, q_kpis(where))[0]
        panels[key] = (fname, p)
    (report_dir / "dashboard").mkdir(parents=True, exist_ok=True)
    page = render_html(panels)
    (report_dir / "dashboard" / "logbound-bi-dashboard.html").write_text(page, encoding="utf-8")
    print("wrote dashboard and", len(list(out_dir.glob('*.png'))), "PNG files")


TITLES = {
    "v01": ("BI-V01 Weekly hours per OJT, by batch", "Decision: which batch needs a schedule follow-up this week."),
    "v02": ("BI-V02 OJTs behind schedule, by host company (top 10)", "Decision: which host company the coordinator visits or calls first."),
    "v03": ("BI-V03 Review time of weekly reports, by facilitator", "Decision: which facilitator gets a reminder or a smaller OJT load."),
    "v04": ("BI-V04 Late arrivals, by weekday", "Decision: on which days the OJT orientation stresses the time rules."),
}


def table(head, data):
    th = "".join(f"<th>{html.escape(h)}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in r) + "</tr>" for r in data)
    return f"<details><summary>Table view</summary><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></details>"


def render_html(panels):
    buttons = "".join(f'<button data-k="{k}" aria-pressed="{str(k == "all").lower()}">{html.escape(n)}</button>'
                      for k, (n, _) in panels.items())
    sections = []
    for k, (n, p) in panels.items():
        ojts, hours, late, appr = p["kpi"]
        tiles = "".join(f'<div class="tile"><div class="v">{v}</div><div class="l">{l}</div></div>' for v, l in [
            (ojts, "OJTs with attendance"), (f"{int(float(hours)):,}", "Hours logged"),
            (f"{late}%", "Days with late time-in"), (f"{appr}%", "Expected reports approved")])
        cards = "".join(f'<section class="card"><h2>{TITLES[v][0]}</h2><p class="d">{TITLES[v][1]}</p>'
                        f'{p[v][0]}{table(p[v][1], p[v][2])}</section>' for v in ("v01", "v02", "v03", "v04"))
        sections.append(f'<div class="panel" data-k="{k}"{"" if k == "all" else " hidden"}><div class="tiles">{tiles}</div>'
                        f'<div class="grid">{cards}</div></div>')
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>LogBound BI dashboard (IT EL5 lab data)</title><style>
body{{font-family:system-ui,Segoe UI,sans-serif;margin:24px;color:#191919;background:#f7f7f5}}
h1{{font-size:20px;margin:0 0 4px}} .sub{{color:#666;margin:0 0 16px;font-size:13px}}
.filters{{display:flex;gap:8px;margin-bottom:16px}} button{{border:1px solid #ccc;background:#fff;border-radius:6px;padding:6px 12px;cursor:pointer}}
button[aria-pressed=true]{{background:#191919;color:#fff;border-color:#191919}}
.tiles{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:16px}}
.tile{{background:#fff;border-radius:8px;padding:12px 16px}} .v{{font-size:26px;font-weight:600}} .l{{color:#666;font-size:12px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px}} .card{{background:#fff;border-radius:8px;padding:12px 16px}}
.card h2{{font-size:14px;margin:0}} .d{{color:#666;font-size:12px;margin:2px 0 8px}} svg{{width:100%;height:auto}}
table{{border-collapse:collapse;font-size:12px;margin-top:6px}} td,th{{border-bottom:1px solid #eee;padding:2px 8px;text-align:left}}
@media (max-width:900px){{.grid,.tiles{{grid-template-columns:1fr}}}}
</style></head><body>
<h1>LogBound BI dashboard</h1><p class="sub">Source: warehouse schema dw (lab dataset, synthetic data, cut-off 2026-12-04). Units: hours, percent.</p>
<div class="filters" role="group" aria-label="Batch filter">{buttons}</div>{''.join(sections)}
<script>document.querySelectorAll('.filters button').forEach(b=>b.onclick=()=>{{
document.querySelectorAll('.filters button').forEach(x=>x.setAttribute('aria-pressed',x===b));
document.querySelectorAll('.panel').forEach(p=>p.hidden=p.dataset.k!==b.dataset.k);}});</script></body></html>"""
