"""IT EL5 (IM103) lab runner for LogBound. It makes the lab database, loads the dataset, and writes the
evidence files of the technical report (docs/it-el5/evidence/).

Usage (from system/backend/im/):
    python lab.py setup      # new database im_lab: schema (real migrations) + synthetic dataset + checks
    python lab.py bench      # Q-01 to Q-03: plans and timings before and after the optimization
    python lab.py brin       # emerging technology: BRIN index compared with a B-tree index
    python lab.py etl        # warehouse, three ETL runs, reconciliation
    python lab.py backup     # pg_dump, restore to im_restore, row-count compare, times
    python lab.py bi         # BI visuals (PNG) and dashboard (HTML) from the warehouse
    python lab.py all

The psql and pg_dump commands come from the environment variable IM_PGBIN (folder of the PostgreSQL
binaries) and IM_PGARGS (connection arguments, default: -h 127.0.0.1 -p 55432 -U postgres).
Do not point this script at dev or prod. It drops and makes the databases im_lab and im_restore.
"""
import csv, hashlib, json, os, shlex, statistics, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MIGRATIONS = HERE.parent / "supabase" / "migrations"
EVID = ROOT / "docs" / "it-el5" / "evidence"
PGBIN = Path(os.environ.get("IM_PGBIN", r"D:\DevTools\pgsql\bin"))
PGARGS = shlex.split(os.environ.get("IM_PGARGS", "-h 127.0.0.1 -p 55432 -U postgres"))
DB = "im_lab"
RUNS, WARMUP = 20, 3


def exe(name):
    return str(PGBIN / (name + (".exe" if os.name == "nt" else "")))


def psql(sql=None, file=None, db=DB, check=True, fmt=("-A", "-t")):
    cmd = [exe("psql"), *PGARGS, "-d", db, "-X", "-q", "-v", "ON_ERROR_STOP=1", *fmt]
    cmd += ["-f", str(file)] if file else ["-c", sql]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if check and r.returncode != 0:
        raise SystemExit(f"psql failed ({file or sql[:80]}):\n{r.stderr}")
    return r.stdout


def psql_each(sql, db=DB):
    """Runs each statement of a ';' list in its own transaction (VACUUM cannot run in a transaction)."""
    for stmt in [x.strip() for x in sql.split(";") if x.strip()]:
        psql(stmt, db=db)


def write(rel, text):
    p = EVID / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    print("wrote", p.relative_to(ROOT))
    return p


def stamp():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


# ---------------------------------------------------------------- setup
def setup():
    psql(f"drop database if exists {DB}", db="postgres")
    psql(f"create database {DB}", db="postgres")
    if os.environ.get("IM_SUPABASE") != "1":
        psql(file=HERE / "00-compat-plain-postgres.sql")
    files = sorted(MIGRATIONS.glob("*.sql"))
    for f in files:
        psql(file=f)
    t = time.perf_counter()
    psql(file=HERE / "10-generate-dataset.sql")
    load_s = time.perf_counter() - t
    version = psql("select version()").strip()
    out = psql(file=HERE / "20-check-dataset.sql", fmt=("-P", "pager=off"))
    write("data/E-DATA-01-dataset-check.txt",
          f"Run: {stamp()}\nServer: {version}\nMigrations applied: {len(files)}\n"
          f"Dataset load time: {load_s:.1f} s\n\n{out}")


# ---------------------------------------------------------------- bench
QUERIES = {
    "Q-01": {
        "purpose": "Admin dashboard: logged minutes of each active OJT (FR-MON-03, admin_dashboard())",
        "sql": """
with asg as (select a.ojt_id from public.ojt_assignments a where a.active and a.deleted_at is null),
eff as (
  select p.ojt_id, p.id, p.type, p.device_time from public.punches p
  where p.deleted_at is null and p.ojt_id in (select ojt_id from asg)
    and not exists (select 1 from public.punches c where c.corrects_punch_id = p.id and c.deleted_at is null)),
paired as (
  select e.ojt_id, e.type, e.device_time, lag(e.type) over w as prev_type, lag(e.device_time) over w as prev_time
  from eff e window w as (partition by e.ojt_id order by e.device_time, e.id))
select ojt_id, sum(floor(extract(epoch from (device_time - prev_time)) / 60))::bigint as minutes
from paired where type = 'out' and prev_type = 'in' group by ojt_id""",
        # A first try with a covering index (ojt_id, device_time, id) gave no gain (-0.3%, 2026-12-05 run):
        # the query reads all punches, so the time is in the sort and the window, not in the scan. The final
        # change is a materialized view with a unique index. REFRESH ... CONCURRENTLY keeps it current.
        "baseline": "drop materialized view if exists public.ojt_logged_minutes",
        "optimize": "create materialized view public.ojt_logged_minutes as {sql}; "
                    "create unique index on public.ojt_logged_minutes (ojt_id); analyze public.ojt_logged_minutes",
        "sql_after": "select ojt_id, minutes from public.ojt_logged_minutes",
        "refresh": "refresh materialized view concurrently public.ojt_logged_minutes",
    },
    "Q-02": {
        "purpose": "Admin audit log: entries of one actor for one entity in a date range, newest first (FR-AUD-02)",
        "sql": """
select l.id, l.action, l.entity, l.entity_id, l.created_at from public.audit_logs l
where l.actor_id = (select id from public.profiles where role = 'facilitator' order by full_name limit 1)
  and l.entity = 'weekly_reports'
  and l.created_at >= timestamptz '2026-09-01 00:00+08' and l.created_at < timestamptz '2026-12-01 00:00+08'
order by l.created_at desc limit 50""",
        "baseline": "drop index if exists public.audit_logs_actor_time_idx",
        "optimize": "create index audit_logs_actor_time_idx on public.audit_logs (actor_id, entity, created_at desc); "
                    "analyze public.audit_logs",
    },
    "Q-03": {
        "purpose": "Attendance board: first time-in today of each OJT (facilitator and admin monitoring, FR-MON-02)",
        "sql": """
select p.ojt_id, min(p.device_time) as first_in, count(*) as punches from public.punches p
where p.device_time >= timestamptz '2026-12-04 00:00+08' and p.device_time < timestamptz '2026-12-05 00:00+08'
  and p.deleted_at is null and p.type = 'in'
group by p.ojt_id""",
        "baseline": "drop index if exists public.punches_device_time_idx; drop index if exists public.punches_device_time_brin",
        "optimize": "create index punches_device_time_idx on public.punches (device_time); analyze public.punches",
    },
}


def timed_runs(sql, runs=RUNS, warmup=WARMUP):
    times = []
    for i in range(warmup + runs):
        out = psql("explain (analyze, buffers, format json) " + sql)
        plan = json.loads(out)[0]
        if i >= warmup:
            times.append(plan["Execution Time"])
    text_plan = psql("explain (analyze, buffers, costs, verbose off) " + sql, fmt=("-P", "pager=off"))
    return times, text_plan


def bench(names=None):
    rows, raw = [], [["query", "state", "run", "ms"]]
    for qid, q in QUERIES.items():
        if names and qid not in names:
            continue
        psql_each(q["baseline"])
        psql("vacuum analyze")
        before, plan_b = timed_runs(q["sql"])
        psql_each(q["optimize"].replace("{sql}", q["sql"]))
        after, plan_a = timed_runs(q.get("sql_after", q["sql"]))
        extra = ""
        if q.get("refresh"):
            rt = []
            for _ in range(5):
                t = time.perf_counter(); psql(q["refresh"]); rt.append((time.perf_counter() - t) * 1000)
            extra = f"Write-side cost: {q['refresh']}: median {statistics.median(rt):.1f} ms of 5 runs (client time).\n"
        mb, ma = statistics.median(before), statistics.median(after)
        change = (mb - ma) / mb * 100
        nrows = psql(f"select count(*) from ({q['sql']}) x").strip()
        write(f"performance/E-PERF-{qid[-2:]}-plans.txt",
              f"{qid}: {q['purpose']}\nRun: {stamp()}\nRows returned: {nrows}\n\nSQL:{q['sql']}\n\n"
              f"Baseline state: {q['baseline']}\nOptimization: {q['optimize'].replace('{sql}', '<the SQL above>')}\n"
              f"SQL after: {q.get('sql_after', 'the same SQL')}\n{extra}\n"
              f"--- BEFORE (median {mb:.3f} ms of {RUNS} runs, {WARMUP} warm-up runs not counted)\n{plan_b}\n"
              f"--- AFTER (median {ma:.3f} ms of {RUNS} runs)\n{plan_a}")
        for st, ts in (("before", before), ("after", after)):
            raw += [[qid, st, i + 1, f"{t:.3f}"] for i, t in enumerate(ts)]
        rows.append([qid, q["purpose"], nrows, f"{mb:.3f}", f"{ma:.3f}", f"{change:.1f}",
                     f"{min(before):.3f}-{max(before):.3f}", f"{min(after):.3f}-{max(after):.3f}"])
    with open(EVID / "performance" / "E-PERF-04-raw-timings.csv", "w", newline="") as f:
        csv.writer(f).writerows(raw)
    summary = "query | purpose | rows | before median ms | after median ms | change % | before range | after range\n"
    summary += "\n".join(" | ".join(map(str, r)) for r in rows)
    write("performance/E-PERF-00-summary.txt", f"Run: {stamp()}\nRuns: {RUNS} measured, {WARMUP} warm-up, one client, "
          f"same data, EXPLAIN ANALYZE execution time.\n\n{summary}\n")


# ---------------------------------------------------------------- brin
def brin():
    q = QUERIES["Q-03"]["sql"]
    psql_each(QUERIES["Q-03"]["baseline"])
    res = []
    for name, ddl, idx in (
        ("B-tree", "create index punches_device_time_idx on public.punches (device_time)", "punches_device_time_idx"),
        ("BRIN", "create index punches_device_time_brin on public.punches using brin (device_time) "
                 "with (pages_per_range = 16)", "punches_device_time_brin"),
    ):
        t = time.perf_counter(); psql(ddl); build = (time.perf_counter() - t) * 1000
        psql("analyze public.punches")
        size = psql(f"select pg_relation_size('public.{idx}')").strip()
        times, plan = timed_runs(q)
        # Write cost: insert 2,000 punches in one transaction, then roll back.
        ins = """explain (analyze, format json) insert into public.punches
          (ojt_id, type, device_time, time_zone, device_id)
          select ojt_id, 'in', now() + make_interval(secs => g), 'Asia/Manila', 'brin-test'
          from (select ojt_id from public.ojt_assignments limit 1) a, generate_series(1, 2000) g"""
        wt = []
        for _ in range(5):
            out = psql("begin; set local session_replication_role = replica; " + ins + "; rollback;")
            wt.append(json.loads(out[out.index("["):out.rindex("]") + 1])[0]["Execution Time"])
        res.append((name, int(size), build, statistics.median(times), statistics.median(wt), plan))
        psql(f"drop index public.{idx}")
    corr = psql("select correlation from pg_stats where tablename = 'punches' and attname = 'device_time'").strip()
    lines = [f"Run: {stamp()}", f"Physical order correlation of punches.device_time: {corr}", "",
             "index | size bytes | build ms | Q-03 median ms (20 runs) | insert 2,000 rows median ms (5 runs)"]
    lines += [f"{n} | {s} | {b:.1f} | {m:.3f} | {w:.3f}" for n, s, b, m, w, _ in res]
    lines += ["", "Size ratio B-tree / BRIN: %.1f" % (res[0][1] / res[1][1])]
    for n, *_, plan in res:
        lines += ["", f"--- Plan with {n}", plan]
    write("emerging/E-TECH-01-brin-vs-btree.txt", "\n".join(lines))
    psql_each(QUERIES["Q-03"]["optimize"])


# ---------------------------------------------------------------- etl
def etl():
    psql(file=HERE / "40-warehouse.sql")
    log = [f"Run: {stamp()}"]
    for label in ("Run 1 (full load)", "Run 2 (no source change: must reload 0 days)"):
        t = time.perf_counter(); run = psql("select dw.run_etl()").strip(); ms = (time.perf_counter() - t) * 1000
        log.append(f"{label}: run_id {run}, {ms:.0f} ms")
    # Run 3: one new punch pair for one OJT today. Only that OJT-day must reload.
    psql("""set session_replication_role = replica;
      insert into public.punches (ojt_id, type, device_time, time_zone, device_id)
      select ojt_id, t, ts, 'Asia/Manila', 'etl-test' from (select ojt_id from public.ojt_assignments
        a join public.batches b on b.id = a.batch_id where b.name = '2026 First Sem C' order by ojt_id limit 1) o,
      (values ('in', timestamptz '2026-12-05 08:01+08'), ('out', timestamptz '2026-12-05 17:03+08')) v(t, ts)""")
    t = time.perf_counter(); run = psql("select dw.run_etl()").strip(); ms = (time.perf_counter() - t) * 1000
    log.append(f"Run 3 (2 new punches for 1 OJT): run_id {run}, {ms:.0f} ms")
    log.append("\n" + psql("select run_id, watermark_from, watermark_to, days_reloaded, attendance_rows, report_rows, "
                           "rejected_rows, status, round(extract(epoch from ended_at - started_at) * 1000) as ms "
                           "from dw.etl_runs order by run_id", fmt=("-P", "pager=off")))
    log.append(psql("select 'dim_date' t, count(*) from dw.dim_date union all select 'dim_ojt', count(*) from dw.dim_ojt "
                    "union all select 'dim_company', count(*) from dw.dim_company union all select 'dim_batch', count(*) "
                    "from dw.dim_batch union all select 'dim_facilitator', count(*) from dw.dim_facilitator "
                    "union all select 'fact_attendance_day', count(*) from dw.fact_attendance_day "
                    "union all select 'fact_weekly_report', count(*) from dw.fact_weekly_report", fmt=("-P", "pager=off")))
    write("etl/E-ETL-01-runs.txt", "\n".join(log))
    write("etl/E-ETL-02-reconciliation.txt", f"Run: {stamp()}\n\n" +
          psql(file=HERE / "41-reconcile.sql", fmt=("-P", "pager=off")))


# ---------------------------------------------------------------- backup
def backup():
    dump = EVID / "recovery" / "im_lab.dump"
    dump.parent.mkdir(parents=True, exist_ok=True)
    counts_sql = ("select string_agg(t || '=' || n, ', ' order by t) from (select 'punches' t, count(*) n from public.punches "
                  "union all select 'weekly_reports', count(*) from public.weekly_reports union all select 'audit_logs', "
                  "count(*) from public.audit_logs union all select 'profiles', count(*) from public.profiles union all "
                  "select 'fact_attendance_day', count(*) from dw.fact_attendance_day) x")
    before = psql(counts_sql).strip()
    lsn = psql("select pg_current_wal_lsn()").strip()
    t0 = time.perf_counter()
    subprocess.run([exe("pg_dump"), *PGARGS, "-d", DB, "-Fc", "-f", str(dump)], check=True)
    t_dump = time.perf_counter() - t0
    sha = hashlib.sha256(dump.read_bytes()).hexdigest()
    stop = stamp()
    psql("drop database if exists im_restore", db="postgres")
    t1 = time.perf_counter()
    psql("create database im_restore", db="postgres")
    r = subprocess.run([exe("pg_restore"), *PGARGS, "-d", "im_restore", "--exit-on-error", str(dump)],
                       capture_output=True, text=True)
    t_restore = time.perf_counter() - t1
    restored = stamp()
    after = psql(counts_sql, db="im_restore").strip()
    ok = (r.returncode == 0 and before == after)
    write("recovery/E-DR-01-restore-test.txt", "\n".join([
        f"Test: TC-DR-01 restore of the lab database from a pg_dump custom-format backup",
        f"Initial state ({DB}): {before}", f"WAL LSN at backup: {lsn}",
        f"Backup file: evidence/recovery/{dump.name}, {dump.stat().st_size} bytes, sha256 {sha}",
        f"Backup time: {t_dump:.1f} s", f"Failure simulated: database replaced by an empty database (im_restore)",
        f"Restore started: {stop}", f"Restore ended: {restored}", f"Restore time (create + pg_restore): {t_restore:.1f} s",
        f"pg_restore exit code: {r.returncode}", f"Restored state (im_restore): {after}",
        f"Row counts equal: {before == after}", f"Result: {'PASS' if ok else 'FAIL'}",
        "", "pg_restore stderr:", r.stderr.strip() or "(none)"]))


# ---------------------------------------------------------------- bi
def bi():
    import bi_dashboard
    bi_dashboard.build(psql, EVID / "bi", ROOT / "docs" / "it-el5")


if __name__ == "__main__":
    steps = {"setup": setup, "bench": bench, "brin": brin, "etl": etl, "backup": backup, "bi": bi}
    args = sys.argv[1:] or ["all"]
    for a in (list(steps) if args == ["all"] else args):
        print("==", a)
        steps[a]()
