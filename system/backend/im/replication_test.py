"""IT EL5 (IM103) lab: streaming replication and failover test for the LogBound schema.

It runs only on the developer PC, in Docker. It does not touch dev, prod, or the local Supabase stack.
  1. Primary: postgres:17-alpine, WAL level replica. The lab dump im_lab.dump (89,547 rows) is restored into it.
  2. Replica: pg_basebackup -R from the primary, then a hot standby (asynchronous streaming replication).
  3. Checks: replication state, equal row counts, the standby refuses writes, replication lag (probe rows), bulk catch-up.
  4. Failover: the primary is killed (crash), the replica is promoted, and the first write on the new primary is timed.
  5. Result: docs/it-el5/evidence/recovery/E-DR-04-replication-failover.txt

Usage (from system/backend/im/):  python replication_test.py         (removes the containers at the end)
                                  python replication_test.py --keep  (keeps them for a demonstration)
No port is published. The containers use trust authentication on a private Docker network (lab only).
"""
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DUMP = ROOT / "docs" / "it-el5" / "evidence" / "recovery" / "im_lab.dump"
OUT = ROOT / "docs" / "it-el5" / "evidence" / "recovery" / "E-DR-04-replication-failover.txt"
IMAGE, NET, P, R, DB = "postgres:17-alpine", "im-repl", "im-pg-primary", "im-pg-replica", "im_lab"
PGDATA = "/var/lib/postgresql/data"
TABLES = ["profiles", "companies", "batches", "ojt_assignments", "punches", "weekly_reports",
          "report_events", "correction_requests", "notifications", "audit_logs"]
LOG = []


def sh(args, check=True, input=None):
    r = subprocess.run(args, capture_output=True, text=True, input=input)
    if check and r.returncode != 0:
        raise SystemExit(f"failed: {' '.join(args)}\n{r.stdout}\n{r.stderr}")
    return r


def sql(container, q, db=DB, check=True):
    r = sh(["docker", "exec", "-i", container, "psql", "-U", "postgres", "-d", db, "-At", "-v", "ON_ERROR_STOP=1", "-c", q], check)
    return r.stdout.strip().splitlines()[0] if r.returncode == 0 and r.stdout.strip() else (r.stdout.strip() if r.returncode == 0 else r.stderr.strip())


def log(line=""):
    print(line)
    LOG.append(line)


def wait_ready(container, timeout=60):
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout:
        if sh(["docker", "exec", container, "pg_isready", "-U", "postgres"], check=False).returncode == 0:
            # the entrypoint restarts the server once after init; wait for a real query
            if sh(["docker", "exec", container, "psql", "-U", "postgres", "-Atc", "select 1"], check=False).returncode == 0:
                return time.perf_counter() - t0
        time.sleep(0.2)
    raise SystemExit(f"{container} not ready")


def cleanup():
    sh(["docker", "rm", "-f", P, R], check=False)
    sh(["docker", "network", "rm", NET], check=False)


def counts(container):
    return {t: int(sql(container, f"select count(*) from public.{t}")) for t in TABLES}


def main():
    keep = "--keep" in sys.argv
    cleanup()
    sh(["docker", "network", "create", NET])
    log("E-DR-04: streaming replication and failover test (IT EL5 lab, Docker on the developer PC)")
    log(f"Date: {time.strftime('%Y-%m-%d %H:%M %Z')}. Image: {IMAGE}. Dump: im_lab.dump ({DUMP.stat().st_size:,} bytes).")

    # 1. primary
    sh(["docker", "run", "-d", "--name", P, "--network", NET, "-e", "POSTGRES_HOST_AUTH_METHOD=trust", IMAGE,
        "-c", "wal_level=replica", "-c", "max_wal_senders=10", "-c", "wal_keep_size=256MB", "-c", "hot_standby=on"])
    wait_ready(P)
    time.sleep(1.5)
    wait_ready(P)
    sh(["docker", "exec", P, "sh", "-c", f"echo 'host replication all all trust' >> {PGDATA}/pg_hba.conf"])
    sql(P, "select pg_reload_conf()", db="postgres")
    version = sql(P, "show server_version", db="postgres")
    sql(P, f"create database {DB}", db="postgres")
    for role in ("anon", "authenticated", "service_role"):
        sql(P, f"create role {role} nologin", db="postgres", check=False)
    sh(["docker", "cp", str(DUMP), f"{P}:/tmp/im_lab.dump"])
    t0 = time.perf_counter()
    r = sh(["docker", "exec", P, "pg_restore", "-U", "postgres", "-d", DB, "--no-owner", "/tmp/im_lab.dump"], check=False)
    t_restore = time.perf_counter() - t0
    src = counts(P)
    log(f"Primary: PostgreSQL {version}. pg_restore of the lab dump: {t_restore:.1f} s (exit {r.returncode}). "
        f"Rows in 10 tables: {sum(src.values()):,}.")

    # 2. replica (base backup + standby.signal through -R)
    t0 = time.perf_counter()
    sh(["docker", "run", "-d", "--name", R, "--network", NET, "--user", "postgres", "--entrypoint", "sh", IMAGE, "-c",
        f"pg_basebackup -h {P} -U postgres -D {PGDATA} -R -X stream --checkpoint=fast && chmod 700 {PGDATA} && "
        f"exec postgres -D {PGDATA} -c hot_standby=on"])
    wait_ready(R, timeout=180)
    t_base = time.perf_counter() - t0
    state = sql(P, "select client_addr is not null, state, sync_state from pg_stat_replication", db="postgres")
    in_recovery = sql(R, "select pg_is_in_recovery()", db="postgres")
    log(f"Replica: base backup and start in {t_base:.1f} s. pg_stat_replication on the primary: {state}. "
        f"Replica pg_is_in_recovery(): {in_recovery}.")

    # 3a. equal counts
    time.sleep(1)
    rep = counts(R)
    diff = {t: (src[t], rep[t]) for t in TABLES if src[t] != rep[t]}
    log(f"Row counts primary vs replica (10 tables, {sum(rep.values()):,} rows): {'equal' if not diff else diff}")

    # 3b. the standby refuses writes
    ro = sql(R, "insert into public.companies(name, address) values ('Replica write test', 'x')", check=False)
    log(f"Write on the replica: {ro[:110]}")

    # 3c. lag probe: commit on the primary, poll the replica
    sql(P, "create table public.repl_probe(id int primary key, t timestamptz default clock_timestamp())")
    time.sleep(1)
    lags = []
    for i in range(1, 101):
        sql(P, f"insert into public.repl_probe(id) values ({i})")
        t0 = time.perf_counter()
        while sql(R, f"select count(*) from public.repl_probe where id = {i}") != "1":
            time.sleep(0.002)
        lags.append((time.perf_counter() - t0) * 1000)
    lags.sort()
    base = []
    for _ in range(30):
        t0 = time.perf_counter(); sql(R, "select 1", db="postgres"); base.append((time.perf_counter() - t0) * 1000)
    b = statistics.median(base)
    log(f"Lag probe (100 single-row commits, time until the row is visible on the replica): median {statistics.median(lags):.0f} ms, "
        f"p95 {lags[94]:.0f} ms, max {lags[-1]:.0f} ms. One docker exec + psql call alone takes {b:.0f} ms (median of 30), "
        f"so the replication part is about {max(statistics.median(lags) - b, 0):.0f} ms or less.")

    # 3d. bulk catch-up: 50,000 punch copies in one transaction
    t0 = time.perf_counter()
    sql(P, "create table public.repl_bulk as select p.*, g as copy_no from public.punches p, generate_series(1,1) g limit 50000")
    t_bulk = time.perf_counter() - t0
    t0 = time.perf_counter()
    while sql(R, "select count(*) from public.repl_bulk", check=False) != "50000":
        time.sleep(0.01)
    t_catch = time.perf_counter() - t0
    lagb = sql(P, "select coalesce(replay_lag::text, 'null') from pg_stat_replication", db="postgres")
    log(f"Bulk write: 50,000 rows on the primary in {t_bulk*1000:.0f} ms; visible on the replica {t_catch*1000:.0f} ms later. "
        f"replay_lag after: {lagb}.")

    # 4. failover: last committed marker, crash, promote, first write
    sql(P, "insert into public.repl_probe(id) values (999)")
    t_kill = time.perf_counter()
    sh(["docker", "kill", P])
    promoted = sql(R, "select pg_promote(wait => true, wait_seconds => 30)", db="postgres")
    t_prom = time.perf_counter() - t_kill
    w = sql(R, "insert into public.repl_probe(id) values (1000) returning id")
    t_write = time.perf_counter() - t_kill
    marker = sql(R, "select count(*) from public.repl_probe where id = 999")
    rec = sql(R, "select pg_is_in_recovery()", db="postgres")
    log(f"Failover: primary killed (docker kill). pg_promote() returned {promoted} after {t_prom*1000:.0f} ms; "
        f"first write on the new primary ({w}) at {t_write*1000:.0f} ms after the crash. pg_is_in_recovery() now: {rec}.")
    log(f"Data loss check: last row committed on the old primary before the crash (id 999) on the new primary: "
        f"{'present' if marker == '1' else 'MISSING'}. Row counts after failover equal to before: {counts(R) == src}.")
    log("Limits: one PC, one Docker network, asynchronous replication, manual promotion (no automatic failover tool). "
        "The application connection string must be changed by hand after a failover. The Supabase Free plan has no replica, "
        "so this design is a lab result, not the production topology.")

    OUT.write_text("\n".join(LOG) + "\n", encoding="utf-8")
    print("wrote", OUT)
    if not keep:
        cleanup()


if __name__ == "__main__":
    main()
