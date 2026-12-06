"""IT EL5 (IM103) lab: MongoDB prototype of a "sync telemetry store" for LogBound.

It runs only on the developer PC, in Docker. It does not touch dev, prod, or the local Supabase stack.
PostgreSQL stays the source of truth. MongoDB only holds derived, write-once telemetry (one document per sync session).
  1. A temp postgres:17-alpine container restores the lab dump im_lab.dump. Punches are grouped by
     (ojt_id, device_id, Manila date): one group = one sync session. The result is exported as JSON lines.
  2. The documents are built with a fixed random seed (network type, app version, duration, pulled counts, errors).
  3. A mongo:7 container loads the documents with mongoimport (timed).
  4. Indexes, explain before/after, CRUD samples, aggregation, schema-flexibility check.
  5. Reconciliation with PostgreSQL, and SQL vs MongoDB for "sessions of one OJT in a date range".
  6. TTL index on expire_at (= started_at + 90 days), so the expiry is explicit.
  7. Result: docs/it-el5/evidence/nosql/E-NOSQL-01-mongodb-sync-telemetry.txt and sample-sync-session.json

Usage (from system/backend/im/):  python nosql_test.py         (removes the containers at the end)
                                  python nosql_test.py --keep  (keeps them for a demonstration)
No port is published. The containers use a private Docker network and no password (lab only).
"""
import json
import random
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DUMP = ROOT / "docs" / "it-el5" / "evidence" / "recovery" / "im_lab.dump"
OUTDIR = ROOT / "docs" / "it-el5" / "evidence" / "nosql"
OUT = OUTDIR / "E-NOSQL-01-mongodb-sync-telemetry.txt"
SAMPLE = OUTDIR / "sample-sync-session.json"
PG_IMAGE, MONGO_IMAGE = "postgres:17-alpine", "mongo:7"
NET, PG, MG, DB = "im-nosql", "im-nosql-pg", "im-nosql-mongo", "im_lab"
COLL = "sync_sessions"
LOG = []


def sh(args, check=True, input=None):
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", input=input)
    if check and r.returncode != 0:
        raise SystemExit(f"failed: {' '.join(args[:6])}\n{r.stdout}\n{r.stderr}")
    return r


def log(line=""):
    print(line)
    LOG.append(line)


def psql(q, check=True):
    # run one query in the Postgres container, return the raw output (unaligned, no header)
    return sh(["docker", "exec", "-i", PG, "psql", "-U", "postgres", "-d", DB, "-At", "-v", "ON_ERROR_STOP=1", "-c", q], check).stdout


def mongo(js):
    # run JavaScript in mongosh; the code must print one JSON line with print(JSON.stringify(...))
    r = sh(["docker", "exec", MG, "mongosh", "--quiet", "lab", "--eval", js])
    return json.loads(r.stdout.strip().splitlines()[-1])


def cleanup():
    sh(["docker", "rm", "-f", PG, MG], check=False)
    sh(["docker", "network", "rm", NET], check=False)


def wait(cmd, timeout=90):
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout:
        if sh(cmd, check=False).returncode == 0:
            return
        time.sleep(0.3)
    raise SystemExit(f"not ready: {cmd}")


# JavaScript helper: shows the plan stages and the numbers of an explain("executionStats") result
EXPLAIN_JS = """
function stages(p){ var s=[]; while(p){ s.push(p.stage + (p.indexName?'('+p.indexName+')':'')); p=p.inputStage; } return s.join(' > '); }
function summary(e){ var x=e.executionStats; return {plan: stages(e.queryPlanner.winningPlan), nReturned: x.nReturned,
  keysExamined: x.totalKeysExamined, docsExamined: x.totalDocsExamined, millis: x.executionTimeMillis}; }
"""


def build_docs(rows):
    """Turn the Postgres session groups into sync-session documents. Fixed seed = same output on each run."""
    rnd = random.Random(20261206)
    docs = []
    for g in rows:
        v110 = rnd.random() < 0.45
        started = datetime.fromtimestamp(g["first"], tz=timezone.utc)
        pushed = g["pushed"]
        duration = int(rnd.gauss(1500 + 220 * pushed, 400))
        duration = max(duration, 300)
        d = {
            "_id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"{g['ojt_id']}/{g['device_id']}/{g['day']}")),
            "device_id": g["device_id"],
            "ojt_id": g["ojt_id"],
            "started_at": {"$date": started.isoformat().replace("+00:00", "Z")},
            "ended_at": {"$date": (started + timedelta(milliseconds=duration)).isoformat().replace("+00:00", "Z")},
            "duration_ms": duration,
            "network": rnd.choices(["wifi", "4g", "3g", "offline-retry"], [55, 35, 7, 3])[0],
            "app_version": "1.1.0" if v110 else "1.0.0",
            "pushed": {"punches": pushed},
            "pulled": {"weekly_reports": rnd.randint(0, 2), "notifications": rnd.randint(0, 4)},
            "errors": [],
            "expire_at": {"$date": (started + timedelta(days=90)).isoformat().replace("+00:00", "Z")},
        }
        if v110:
            d["battery_pct"] = rnd.randint(5, 100)           # field only in app 1.1.0
            d["pulled"]["report_events"] = rnd.randint(0, 3)  # entity only in app 1.1.0
        if rnd.random() < 0.03:                               # about 3% of sessions have 1 or 2 errors
            for _ in range(rnd.choice([1, 1, 2])):
                code, ent, msg = rnd.choice([
                    ("E_TIMEOUT", "punches", "request timed out after 15000 ms"),
                    ("E_CONFLICT", "weekly_reports", "version conflict, server row is newer"),
                    ("E_AUTH_EXPIRED", "punches", "access token expired, refresh failed"),
                    ("E_PAYLOAD", "notifications", "unexpected null in payload"),
                ])
                d["errors"].append({"code": code, "entity": ent, "message": msg})
        docs.append(d)
    return docs


def main():
    keep = "--keep" in sys.argv
    OUTDIR.mkdir(parents=True, exist_ok=True)
    cleanup()
    sh(["docker", "network", "create", NET])
    log("E-NOSQL-01: MongoDB prototype, sync telemetry store (IT EL5 lab, Docker on the developer PC)")
    log(f"Date: {time.strftime('%Y-%m-%d %H:%M %Z')}. Images: {PG_IMAGE}, {MONGO_IMAGE}. Source of truth: PostgreSQL. MongoDB: derived telemetry only.")

    # 1. PostgreSQL: restore the lab dump, export the session groups
    sh(["docker", "run", "-d", "--name", PG, "--network", NET, "-e", "POSTGRES_HOST_AUTH_METHOD=trust", PG_IMAGE])
    wait(["docker", "exec", PG, "psql", "-U", "postgres", "-Atc", "select 1"])
    time.sleep(1.5)
    wait(["docker", "exec", PG, "psql", "-U", "postgres", "-Atc", "select 1"])
    sh(["docker", "exec", PG, "psql", "-U", "postgres", "-c", f"create database {DB}"])
    for role in ("anon", "authenticated", "service_role"):
        sh(["docker", "exec", PG, "psql", "-U", "postgres", "-c", f"create role {role} nologin"], check=False)
    sh(["docker", "cp", str(DUMP), f"{PG}:/tmp/im_lab.dump"])
    sh(["docker", "exec", PG, "pg_restore", "-U", "postgres", "-d", DB, "--no-owner", "/tmp/im_lab.dump"], check=False)
    n_punches = int(psql("select count(*) from public.punches").strip())
    ver_pg = psql("show server_version").strip()
    group_sql = ("select json_build_object('ojt_id', ojt_id, 'device_id', device_id, "
                 "'day', (server_received_at at time zone 'Asia/Manila')::date, 'pushed', count(*), "
                 "'first', extract(epoch from min(server_received_at))) "
                 "from public.punches group by ojt_id, device_id, (server_received_at at time zone 'Asia/Manila')::date")
    rows = [json.loads(x) for x in psql(group_sql).splitlines() if x.strip()]
    docs = build_docs(rows)
    log(f"PostgreSQL {ver_pg}: public.punches has {n_punches:,} rows. Grouped by (ojt_id, device_id, Manila date): {len(docs):,} sync sessions.")
    log("Rule: one document = one sync session. pushed.punches comes from PostgreSQL. network, app_version, duration_ms, "
        "pulled.*, battery_pct and errors are synthetic (fixed seed 20261206).")

    # 2. MongoDB: start (TTL monitor every 5 s, so the TTL test is short), load with mongoimport
    sh(["docker", "run", "-d", "--name", MG, "--network", NET, MONGO_IMAGE, "--setParameter", "ttlMonitorSleepSecs=5"])
    wait(["docker", "exec", MG, "mongosh", "--quiet", "--eval", "db.runCommand({ping:1}).ok"])
    version = mongo("print(JSON.stringify(db.version()))")
    log(f"MongoDB server version (db.version()): {version}. Collection: lab.{COLL}.")

    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "sessions.ndjson"
        f.write_text("\n".join(json.dumps(d) for d in docs) + "\n", encoding="utf-8")
        sh(["docker", "cp", str(f), f"{MG}:/tmp/sessions.ndjson"])
    t0 = time.perf_counter()
    r = sh(["docker", "exec", MG, "mongoimport", "--db", "lab", "--collection", COLL, "--file", "/tmp/sessions.ndjson"])
    t_load = time.perf_counter() - t0
    n_docs = mongo(f"print(JSON.stringify(db.{COLL}.countDocuments({{}})))")
    log(f"Load: mongoimport of {len(docs):,} documents in {t_load:.2f} s ({len(docs) / t_load:,.0f} docs/s, includes the docker exec start). "
        f"countDocuments: {n_docs:,}. No secondary index yet.")
    sample = mongo(f"print(JSON.stringify(db.{COLL}.findOne({{'errors.0': {{$exists: true}}, battery_pct: {{$exists: true}}}})))")
    SAMPLE.write_text(json.dumps(sample, indent=2) + "\n", encoding="utf-8")
    log("")
    log("Sample document (one session with errors, app 1.1.0):")
    log(json.dumps(sample, indent=2))

    # 3. explain before and after the compound index
    top = mongo(f"print(JSON.stringify(db.{COLL}.aggregate([{{$group:{{_id:'$ojt_id', n:{{$sum:1}}, lo:{{$min:'$started_at'}}, hi:{{$max:'$started_at'}}}}}},"
                "{$sort:{n:-1}},{$limit:1}]).toArray()[0]))")
    ojt = top["_id"]
    lo = datetime.fromisoformat(top["lo"].replace("Z", "+00:00"))
    hi = datetime.fromisoformat(top["hi"].replace("Z", "+00:00"))
    mid = lo + (hi - lo) / 2
    a, b = (mid - timedelta(days=15)).isoformat().replace("+00:00", "Z"), (mid + timedelta(days=15)).isoformat().replace("+00:00", "Z")
    q = f"{{ojt_id: '{ojt}', started_at: {{$gte: new Date('{a}'), $lt: new Date('{b}')}}}}"
    log("")
    log(f"Query: find sessions of one OJT ({ojt}, the OJT with the most sessions: {top['n']}) with started_at in [{a}, {b}).")
    before = mongo(EXPLAIN_JS + f"print(JSON.stringify(summary(db.{COLL}.find({q}).explain('executionStats'))))")
    log(f"explain BEFORE index: {json.dumps(before)}")
    t0 = time.perf_counter()
    idx_name = mongo(f"print(JSON.stringify(db.{COLL}.createIndex({{ojt_id: 1, started_at: -1}})))")
    log(f"createIndex {{ojt_id:1, started_at:-1}} -> {idx_name} ({(time.perf_counter() - t0) * 1000:.0f} ms incl. docker exec).")
    after = mongo(EXPLAIN_JS + f"print(JSON.stringify(summary(db.{COLL}.find({q}).explain('executionStats'))))")
    log(f"explain AFTER index:  {json.dumps(after)}")
    # also an index on device_id for the "read by device" case
    mongo(f"print(JSON.stringify(db.{COLL}.createIndex({{device_id: 1, started_at: -1}})))")
    indexes = mongo(f"print(JSON.stringify(db.{COLL}.getIndexes().map(i => ({{name: i.name, key: i.key}}))))")
    log("Indexes: " + json.dumps(indexes))

    # 4. reconciliation with PostgreSQL (before any CRUD change)
    mongo_sum = mongo(f"print(JSON.stringify(db.{COLL}.aggregate([{{$group:{{_id:null, s:{{$sum:'$pushed.punches'}}}}}}]).toArray()[0].s))")
    log("")
    log("Reconciliation (rule: PostgreSQL is the source of truth; telemetry is derived and append-only; a lost telemetry document is tolerated):")
    log(f"  sum of pushed.punches over all Mongo documents = {mongo_sum:,}; rows in PostgreSQL public.punches = {n_punches:,}; "
        f"documents {n_docs:,} = sessions from SQL GROUP BY {len(docs):,}. Result: {'MATCH' if mongo_sum == n_punches and n_docs == len(docs) else 'MISMATCH'}.")
    if mongo_sum != n_punches or n_docs != len(docs):
        raise SystemExit("reconciliation failed")

    # 5. CRUD samples
    log("")
    log("CRUD samples:")
    c0 = mongo(f"print(JSON.stringify(db.{COLL}.countDocuments({{}})))")
    new_id = "lab-insert-0001"
    ins = mongo(f"print(JSON.stringify(db.{COLL}.insertOne({{_id:'{new_id}', device_id:'lab-device-1', ojt_id:'{ojt}', started_at:new Date(), ended_at:new Date(), "
                "duration_ms:1800, network:'wifi', app_version:'1.1.0', battery_pct:64, pushed:{punches:2}, pulled:{weekly_reports:0, notifications:1, report_events:0}, "
                "errors:[], expire_at:new Date(Date.now()+90*86400000)})))")
    log(f"  insertOne (new app 1.1.0 document with battery_pct): acknowledged={ins['acknowledged']}, insertedId={ins['insertedId']}.")
    for i in range(3):  # three more documents for one test device, deleted later
        mongo(f"print(JSON.stringify(db.{COLL}.insertOne({{_id:'lab-del-{i}', device_id:'lab-test-device', ojt_id:'{ojt}', started_at:new Date(), duration_ms:900, "
              "app_version:'1.0.0', pushed:{punches:1}, errors:[], expire_at:new Date(Date.now()+90*86400000)})))")
    n_find = mongo(f"print(JSON.stringify(db.{COLL}.find({q}).toArray().length))")
    log(f"  find by OJT + date range: {n_find} documents (same query as the explain above).")
    upd = mongo(f"print(JSON.stringify(db.{COLL}.updateOne({{_id:'{new_id}'}}, {{$push: {{errors: {{code:'E_TIMEOUT', entity:'punches', message:'lab: pushed error'}}}}}})))")
    errs = mongo(f"print(JSON.stringify(db.{COLL}.findOne({{_id:'{new_id}'}}).errors))")
    log(f"  updateOne ($push into errors): matched={upd['matchedCount']}, modified={upd['modifiedCount']}; errors now: {json.dumps(errs)}")
    c1 = mongo(f"print(JSON.stringify(db.{COLL}.countDocuments({{}})))")
    dele = mongo(f"print(JSON.stringify(db.{COLL}.deleteMany({{device_id:'lab-test-device'}})))")
    c2 = mongo(f"print(JSON.stringify(db.{COLL}.countDocuments({{}})))")
    log(f"  deleteMany (device_id 'lab-test-device'): deletedCount={dele['deletedCount']}. countDocuments before CRUD {c0:,}; after the 4 inserts {c1:,}; after deleteMany {c2:,}.")
    mongo(f"print(JSON.stringify(db.{COLL}.deleteOne({{_id:'{new_id}'}})))")  # back to the loaded state
    n_with = mongo(f"print(JSON.stringify(db.{COLL}.countDocuments({{battery_pct: {{$exists: true}}}})))")
    n_without = mongo(f"print(JSON.stringify(db.{COLL}.countDocuments({{battery_pct: {{$exists: false}}}})))")
    ver_counts = mongo(f"print(JSON.stringify(db.{COLL}.aggregate([{{$group:{{_id:'$app_version', n:{{$sum:1}}}}}},{{$sort:{{_id:1}}}}]).toArray()))")
    log(f"  schema flexibility: documents with battery_pct (app 1.1.0): {n_with:,}; without: {n_without:,}; by app version: {json.dumps(ver_counts)}. "
        "No schema change was needed for the new field.")

    # 6. aggregation
    per_day = mongo(f"print(JSON.stringify(db.{COLL}.aggregate([{{$group:{{_id:{{$dateToString:{{format:'%Y-%m-%d', date:'$started_at', timezone:'Asia/Manila'}}}}, "
                    "sessions:{$sum:1}, with_errors:{$sum:{$cond:[{$gt:[{$size:'$errors'},0]},1,0]}}, avg_duration_ms:{$avg:'$duration_ms'}}},"
                    "{$sort:{sessions:-1,_id:1}},{$limit:5},{$project:{_id:1,sessions:1,with_errors:1,avg_duration_ms:{$round:['$avg_duration_ms',0]}}}]).toArray()))")
    by_code = mongo(f"print(JSON.stringify(db.{COLL}.aggregate([{{$unwind:'$errors'}},{{$group:{{_id:'$errors.code', n:{{$sum:1}}}}}},{{$sort:{{n:-1,_id:1}}}}]).toArray()))")
    tot = mongo(f"print(JSON.stringify(db.{COLL}.aggregate([{{$group:{{_id:null, sessions:{{$sum:1}}, with_errors:{{$sum:{{$cond:[{{$gt:[{{$size:'$errors'}},0]}},1,0]}}}}, "
                "avg:{$avg:'$duration_ms'}}}]).toArray()[0]))")
    log("")
    log("Aggregation, per Manila day (top 5 days by sessions): " + json.dumps(per_day))
    log("Aggregation, errors by code: " + json.dumps(by_code))
    log(f"Overall: {tot['sessions']:,} sessions, {tot['with_errors']:,} with errors ({100 * tot['with_errors'] / tot['sessions']:.1f}%), "
        f"average duration {tot['avg']:.0f} ms.")

    # 7. SQL vs MongoDB: sessions of one OJT in a date range
    sql_q = ("select device_id, (server_received_at at time zone 'Asia/Manila')::date as day, count(*) as pushed, min(server_received_at) as started_at "
             f"from public.punches where ojt_id = '{ojt}' "
             f"group by 1, 2 having min(server_received_at) >= '{a}' and min(server_received_at) < '{b}' order by 4")
    sql_idx = psql(f"select indexdef from pg_indexes where tablename='punches' and indexdef ilike '%ojt_id%'").strip().splitlines()
    times, plan = [], ""
    for _ in range(5):
        out = psql("explain (analyze, buffers off) " + sql_q)
        times.append(float(out.split("Execution Time:")[1].split("ms")[0]))
        plan = out
    scan = [l.strip() for l in plan.splitlines() if "Scan" in l][:1]
    sql_rows = len(psql(sql_q).splitlines())
    n_loop = 200
    loop = mongo(f"var t=Date.now(); for (var i=0;i<{n_loop};i++) db.{COLL}.find({q}).toArray(); print(JSON.stringify((Date.now()-t)/{n_loop}))")
    log("")
    log(f"SQL vs MongoDB: sessions of one OJT in a 30-day range. SQL GROUP BY on public.punches returns {sql_rows} rows; MongoDB indexed find returns {n_find} documents "
        f"({'same result size' if sql_rows == n_find else 'DIFFERENT result size'}).")
    log(f"  PostgreSQL EXPLAIN ANALYZE Execution Time, 5 runs (ms): {times}; best {min(times):.3f} ms. Plan: {scan}. Indexes mentioning ojt_id: {len(sql_idx)}.")
    log(f"  MongoDB: explain executionTimeMillis {after['millis']} ms; average of {n_loop} find().toArray() calls inside mongosh: {loop:.2f} ms.")
    log("  Reading: both answer the question in a few milliseconds at this size. The SQL query also builds the session on the fly from punches, "
        "so it needs no extra store. MongoDB gives no speed gain here. The reason for a document store is the flexible shape, write-once logging and TTL, not speed.")

    # 8. TTL on expire_at (= started_at + 90 days). The data is from 2026, so many documents are already expired.
    now_expired = mongo(f"print(JSON.stringify(db.{COLL}.countDocuments({{expire_at: {{$lte: new Date()}}}})))")
    c_before = mongo(f"print(JSON.stringify(db.{COLL}.countDocuments({{}})))")
    mongo(f"print(JSON.stringify(db.{COLL}.createIndex({{expire_at: 1}}, {{expireAfterSeconds: 0, name: 'ttl_expire_at'}})))")
    t0 = time.perf_counter()
    c_after = c_before
    while time.perf_counter() - t0 < 90:
        c_after = mongo(f"print(JSON.stringify(db.{COLL}.countDocuments({{}})))")
        if c_after == c_before - now_expired:
            break
        time.sleep(2)
    t_ttl = time.perf_counter() - t0
    log("")
    log(f"TTL: index on expire_at (expireAfterSeconds 0, expire_at = started_at + 90 days). Today is {time.strftime('%Y-%m-%d')}: {now_expired:,} of {c_before:,} documents were already past expire_at. "
        f"The background TTL monitor (set to every 5 s in this lab; default every 60 s) removed them: count {c_before:,} -> {c_after:,} after {t_ttl:.0f} s "
        f"({'as expected' if c_after == c_before - now_expired else 'NOT yet equal to the expected value'}).")
    log("  TTL deletes are not exact to the second: they run in the background, so a document can live a little longer than expire_at.")

    log("")
    log("Limits: one PC, one single-node MongoDB (no replica set (so no failover and no multi-document transactions), no authentication in the lab). Telemetry is synthetic except pushed.punches. "
        "Timings include docker exec start (about 100 to 300 ms) except where stated. The data set (about 90k rows) is small, so index gains are small in milliseconds. "
        "MongoDB is not on the Supabase Free plan: a real deployment would need an external service (for example a free Atlas M0 cluster), which adds a second system to run and secure. "
        "The mobile app would write telemetry only when online, and telemetry loss is tolerated (rule above).")

    OUT.write_text("\n".join(LOG) + "\n", encoding="utf-8")
    print("wrote", OUT)
    if not keep:
        cleanup()


if __name__ == "__main__":
    main()
