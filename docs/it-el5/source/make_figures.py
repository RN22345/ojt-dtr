"""Makes the figures of the IT EL5 technical report (PNG, matplotlib only).
Run from any folder:  python docs/it-el5/source/make_figures.py
Output: docs/it-el5/figures/fig01 ... fig09 (fig04 and fig05 are screenshot placeholders in the report).
Every drawn item comes from the repository: migrations (ERD), 40-warehouse.sql (star schema), the
architecture and network documents (architecture, network, backup), and the BI PNG files (dashboard).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "docs" / "it-el5" / "figures"
BI = ROOT / "docs" / "it-el5" / "evidence" / "bi"
OUT.mkdir(parents=True, exist_ok=True)

TEAL, AMBER, GREEN, GREY = "#174F63", "#F5A623", "#2E8B6F", "#666666"
C_CLIENT, C_CLOUD, C_OPS, C_DB, C_NO = "#E3F1F5", "#EAF6EE", "#FFF4DD", "#D6E8F0", "#EEEEEE"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8})


def canvas(w, h, xmax=100, ymax=100):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax)
    ax.axis("off")
    return fig, ax


def zone(ax, x, y, w, h, label, ec=GREY, fc="none", ls="--", fs=8):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, ls=ls, lw=1.1, zorder=0))
    ax.text(x + 0.8, y + h - 0.8, label, fontsize=fs, fontweight="bold", color=ec, va="top", ha="left", zorder=1)


def box(ax, x, y, w, h, text, fc="white", ec=TEAL, fs=7.5, bold=False, ls="-", tc="#111", ha="center", lw=1.1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.8", fc=fc, ec=ec, lw=lw, ls=ls, zorder=2))
    tx = x + w / 2 if ha == "center" else x + 1
    ax.text(tx, y + h / 2, text, fontsize=fs, ha=ha, va="center", color=tc, zorder=3,
            fontweight="bold" if bold else "normal", linespacing=1.25)


def arrow(ax, p, q, text=None, color=TEAL, ls="-", fs=6.8, tpos=0.5, dy=1.0, dx=0.0, both=False, ha="center", rot=0):
    ax.annotate("", xy=q, xytext=p, zorder=4,
                arrowprops=dict(arrowstyle="<->" if both else "->", color=color, lw=1.2, ls=ls, shrinkA=0, shrinkB=0))
    if text:
        tx, ty = p[0] + (q[0] - p[0]) * tpos + dx, p[1] + (q[1] - p[1]) * tpos + dy
        ax.text(tx, ty, text, fontsize=fs, color=color, ha=ha, va="bottom", zorder=5, rotation=rot,
                bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.9))


def save(fig, name):
    fig.savefig(OUT / name, dpi=200, facecolor="white")
    plt.close(fig)
    print("wrote", OUT / name)


# ------------------------------------------------------------------ Figure 1: final architecture
def fig01():
    fig, ax = canvas(7.6, 5.9, 100, 78)
    zone(ax, 1, 40, 33, 37, "Android phone (client, not trusted)", TEAL, C_CLIENT)
    box(ax, 3, 62, 29, 9, "LogBound app\nIonic 9, Angular 22.2.3,\nCapacitor 8.5.3", "white", fs=7.2, bold=True)
    box(ax, 3, 50, 29, 10, "Local SQLite replica + outbox\n(@capacitor-community/sqlite)\nlocal write first (FR-SYNC-01)", "white", fs=7)
    box(ax, 3, 42, 29, 6.5, "Sync engine: push, pull, retry\nnetwork and app-resume events", "white", fs=7)
    zone(ax, 1, 4, 33, 31, "Admin PC browser (client, not trusted)", TEAL, C_CLIENT)
    box(ax, 3, 18, 29, 11, "Admin web app\n(same codebase, online only,\nno local database, D-13)", "white", fs=7.2, bold=True)
    box(ax, 3, 6, 29, 9, "Run by ng serve, port 8100.\nStatic web host: planned,\nnot deployed", C_NO, ec=GREY, fs=6.8, ls="--")

    zone(ax, 41, 2, 38, 75, "Supabase ojt-dtr-dev (Free, Singapore)", GREEN, C_CLOUD)
    box(ax, 43, 66, 34, 6, "API gateway, HTTPS 443 (TLS)", "white", ec=GREEN, bold=True, fs=7.6)
    box(ax, 43, 55, 16, 8, "Auth\nJWT 900 s,\nrefresh rotation", "white", ec=GREEN, fs=6.8)
    box(ax, 61, 55, 16, 8, "Data API (REST)\nRPC sync_push,\nsync_pull", "white", ec=GREEN, fs=6.8)
    box(ax, 43, 44, 16, 8, "Edge Function\nadmin-users\n(service role)", "white", ec=GREEN, fs=6.8)
    box(ax, 61, 44, 16, 8, "Storage\nprivate bucket\nattachments", "white", ec=GREEN, fs=6.8)
    box(ax, 43, 5, 34, 33, "", C_DB, ec=GREEN)
    ax.text(60, 35, "PostgreSQL 17 (managed)", fontsize=7.8, fontweight="bold", ha="center", color=TEAL, zorder=3)
    ax.text(60, 20.5, "schema public: 13 tables, RLS on all\n"
            "schema private: helper and sync functions,\n    sequence change_seq\n"
            "schema ops: heartbeat, server_meta, settings\n"
            "triggers: touch row, append-only punches,\n    read-only audit_logs, audit_change",
            fontsize=6.6, ha="center", va="center", zorder=3, linespacing=1.35)
    ax.text(60, 8.2, "Auth schema: auth.users (bcrypt hashes)", fontsize=6.6, ha="center", zorder=3, color=GREY)

    zone(ax, 85, 15, 14.5, 62, "GitHub, cron", AMBER, C_OPS)
    box(ax, 86, 61, 12.5, 9, "GitHub\nActions\nci.yml", "white", ec=AMBER, fs=6.8)
    box(ax, 86, 50, 12.5, 9, "keepalive.yml\n(source A)\ndaily", "white", ec=AMBER, fs=6.6)
    box(ax, 86, 38, 12.5, 10, "cron-job.org\n(source B)\ndaily 21:17", "white", ec=AMBER, fs=6.6)
    box(ax, 86, 18, 12.5, 14, "Weekly backup\nbackup.yml (Sun 02:17)\nAES-256 GPG,\nprivate release,\nnewest 8 kept", "white", ec=AMBER, fs=6.4)
    box(ax, 85, 3, 14.5, 9, "FCM push:\nnot built\n(D-77)", C_NO, ec=GREY, fs=6.6, ls="--")

    arrow(ax, (34, 66), (43, 69), "F1: login,\nsync, photos", dy=0.3, fs=6.2)
    arrow(ax, (34, 24), (43, 67), "F3: admin data\nand admin-users", tpos=0.62, dx=-3.5, dy=-2.5, fs=6.2)
    for x in (51, 69):
        ax.annotate("", xy=(x, 63), xytext=(x, 66), arrowprops=dict(arrowstyle="->", color=GREEN, lw=1), zorder=4)
        ax.annotate("", xy=(x, 52), xytext=(x, 55), arrowprops=dict(arrowstyle="->", color=GREEN, lw=1), zorder=4)
    ax.annotate("", xy=(60, 38), xytext=(60, 44), arrowprops=dict(arrowstyle="->", color=GREEN, lw=1), zorder=4)
    arrow(ax, (86, 55), (79, 69), "F6: heartbeat (HTTPS)", color=AMBER, dy=1, fs=6, tpos=0.45, dx=3)
    arrow(ax, (85, 25), (77, 25), "F7: dump,\nTLS 5432", color=AMBER, dy=0.4, fs=6.2, ha="center")
    ax.text(50, 0.6, "Dashed boxes: trust boundaries or parts that are not built. The anon key is public by design; "
            "RLS protects the data. The service role key stays in the Edge Function.", fontsize=6.4,
            ha="center", color=GREY)
    save(fig, "fig01-architecture.png")


# ------------------------------------------------------------------ Figure 2: ERD
def table(ax, x, y, w, name, rows, hdr=TEAL):
    """rows: list of (kind, text). kind in PK, FK, '' ; y is the top edge."""
    lh = 2.55
    h = 3.2 + lh * len(rows)
    ax.add_patch(Rectangle((x, y - h), w, h, fc="white", ec=hdr, lw=1.1, zorder=2))
    ax.add_patch(Rectangle((x, y - 3.2), w, 3.2, fc=hdr, ec=hdr, zorder=3))
    ax.text(x + w / 2, y - 1.6, name, color="white", fontsize=7.4, fontweight="bold", ha="center", va="center", zorder=4)
    for i, (k, t) in enumerate(rows):
        yy = y - 3.2 - lh * (i + 0.55)
        if k:
            ax.text(x + 0.8, yy, k, fontsize=6.2, fontweight="bold", color=AMBER if k == "PK" else GREEN, va="center", zorder=4)
        ax.text(x + 4.2, yy, t, fontsize=6.3, va="center", zorder=4, family="DejaVu Sans")
    return dict(x=x, y=y, w=w, h=h)


def anchor(t, side, f=0.5):
    x, y, w, h = t["x"], t["y"], t["w"], t["h"]
    return {"l": (x, y - h * f), "r": (x + w, y - h * f), "t": (x + w * f, y), "b": (x + w * f, y - h)}[side]


def rel(ax, a, sa, b, sb, ca, cb, fa=0.5, fb=0.5, label=None, ls="-", color=TEAL):
    p, q = anchor(a, sa, fa), anchor(b, sb, fb)
    ax.plot([p[0], q[0]], [p[1], q[1]], color=color, lw=1.0, ls=ls, zorder=1)

    def lab(pt, side, text):
        off = {"l": (-1.2, 0.9), "r": (1.2, 0.9), "t": (0.9, 1.2), "b": (0.9, -1.4)}[side]
        ax.text(pt[0] + off[0], pt[1] + off[1], text, fontsize=6.2, color=color, ha="center", va="center", zorder=5,
                fontweight="bold", bbox=dict(fc="white", ec="none", pad=0.3))
    lab(p, sa, ca)
    lab(q, sb, cb)
    if label:
        ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 1.1, label, fontsize=5.8, color=GREY, ha="center", zorder=5,
                bbox=dict(fc="white", ec="none", pad=0.2))


def poly(ax, pts, l1=None, l2=None, ls="-", color=TEAL, mid=None):
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, lw=1.0, ls=ls, zorder=1, solid_joinstyle="miter")
    for lab in (l1, l2):
        if lab:
            ax.text(lab[1], lab[2], lab[0], fontsize=6.4, color=color, ha="center", va="center", zorder=5,
                    fontweight="bold", bbox=dict(fc="white", ec="none", pad=0.3))
    if mid:
        ax.text(mid[1], mid[2], mid[0], fontsize=5.9, color=GREY, ha="center", va="center", zorder=5,
                bbox=dict(fc="white", ec="none", pad=0.2))


def fig02():
    fig, ax = canvas(7.6, 9.4, 100, 124)
    ax.set_ylim(5, 128)
    T = {}
    T["companies"] = table(ax, 2, 126, 26, "companies", [("PK", "id uuid"), ("", "name, address"), ("", "photo_required, location_required")])
    T["batches"] = table(ax, 38, 126, 28, "batches", [("PK", "id uuid"), ("", "name"), ("", "start_date, end_date (check >=)"), ("", "required_hours 1..2000")])
    T["profiles"] = table(ax, 70, 126, 29, "profiles", [("PK", "id uuid = auth.users.id"), ("", "role: ojt|facilitator|admin"), ("", "full_name, contact_no"), ("", "status: active|inactive")])
    T["assign"] = table(ax, 2, 106, 34, "ojt_assignments", [("PK", "id"), ("FK", "ojt_id > profiles"), ("FK", "facilitator_id > profiles"), ("FK", "company_id > companies"), ("FK", "batch_id > batches"), ("", "active; unique(ojt_id) if active")])
    T["reports"] = table(ax, 70, 104, 29, "weekly_reports", [("PK", "id"), ("FK", "ojt_id > profiles"), ("", "week_start (Monday)"), ("", "unique(ojt_id, week_start)"), ("", "tasks_done, skills_learned,"), ("", "problems, next_plans, status")])
    T["punches"] = table(ax, 38, 96, 28, "punches (append-only)", [("PK", "id"), ("FK", "ojt_id > profiles"), ("", "type in|out, device_time"), ("", "time_zone, device_id, lat, lng"), ("FK", "photo_id > attachments"), ("FK", "corrects_punch_id > punches"), ("FK", "correction_id > corr._requests"), ("", "doubtful_time, approved")])
    T["events"] = table(ax, 70, 78, 29, "report_events", [("PK", "id"), ("FK", "report_id > weekly_reports"), ("FK", "actor_id > profiles"), ("", "action: submit|approve|return"), ("", "device_id, remark")])
    T["attach"] = table(ax, 70, 56, 29, "attachments", [("PK", "id"), ("FK", "owner_id > profiles"), ("FK", "report_id > weekly_reports"), ("", "storage_key, size_bytes<=512000")])
    T["corr"] = table(ax, 38, 68, 28, "correction_requests", [("PK", "id"), ("FK", "ojt_id > profiles"), ("FK", "punch_id > punches"), ("", "kind add|change, punch_type"), ("", "requested_time, reason"), ("", "status pending|approved|rejected"), ("FK", "decided_by > profiles"), ("", "decided_device_id, decided_at")])
    T["devices"] = table(ax, 2, 82, 28, "devices", [("PK", "id"), ("FK", "user_id > profiles"), ("", "platform, push_token")])
    T["notif"] = table(ax, 2, 68, 28, "notifications", [("PK", "id"), ("FK", "user_id > profiles"), ("", "type, title, body, link, read")])
    T["audit"] = table(ax, 2, 54, 28, "audit_logs (read-only)", [("PK", "id"), ("", "actor_id (no FK)"), ("", "action, entity, entity_id"), ("", "before_data, after_data jsonb"), ("", "created_at")], hdr=GREY)
    T["proc"] = table(ax, 2, 34, 28, "processed_ops", [("PK", "op_id uuid"), ("", "user_id (no FK)"), ("", "result, processed_at")], hdr=GREY)
    table(ax, 38, 40, 28, "ops schema (no Data API)", [("PK", "heartbeat(id): source, time"), ("PK", "server_meta(id=1): epoch"), ("PK", "settings(key): value")], hdr=GREY)

    # companies, batches -> assignments (1 : N)
    poly(ax, [(10, 115.15), (10, 106)], ("1", 8.4, 113), ("N", 8.4, 108))
    poly(ax, [(42, 112.6), (42, 109.5), (33, 109.5), (33, 106)], ("1", 40.4, 110.8), ("N", 31.6, 107.8))
    # profiles -> assignments, two FKs (ojt_id and facilitator_id)
    poly(ax, [(70, 121), (67.8, 121), (67.8, 102), (36, 102)], ("1", 68.9, 122.8), ("N", 38, 103.6),
         mid=("ojt_id (0..1 active)\nfacilitator_id", 52, 100.3))
    # profiles -> weekly_reports
    poly(ax, [(84, 112.6), (84, 104)], ("1", 85.6, 110.6), ("N", 85.6, 106))
    # profiles -> punches
    poly(ax, [(73, 112.6), (73, 106.5), (56, 106.5), (56, 96)], ("1", 74.6, 110.6), ("N", 57.6, 98))
    # weekly_reports -> report_events and attachments
    poly(ax, [(84, 85.5), (84, 78)], ("1", 85.6, 83.5), ("N", 85.6, 80))
    poly(ax, [(99, 92), (99.8, 92), (99.8, 50), (99, 50)], ("1", 97.4, 93.6), ("0..N", 96.2, 51.8))
    # punches -> correction_requests (punch_id; correction_id back)
    poly(ax, [(52, 72.4), (52, 68)], ("1", 50.4, 71.2), ("N", 50.4, 69.2), mid=("punch_id", 60, 70.2))
    # attachments -> punches (photo_id)
    poly(ax, [(70, 46.5), (68.6, 46.5), (68.6, 88), (66, 88)], ("0..1", 72.2, 45.0), ("N", 67.4, 89.6), mid=("photo_id", 68.6, 70))
    ax.text(52, 17.5, "profiles.id is also the parent key of: correction_requests (ojt_id, decided_by), report_events (actor_id),\n"
            "attachments (owner_id), devices (user_id), notifications (user_id), punches (ojt_id), weekly_reports (ojt_id).\n"
            "These links are in the field lists (FK) and are not drawn, to keep the lines readable.\n\n"
            "Notation: 1 = one, N = many, 0..1 = optional. PK primary key, FK foreign key. 13 tables in schema public\n"
            "(12 data tables and processed_ops), 3 tables in schema ops. Grey headers: tables with no FK or with special rules.",
            fontsize=6.3, color=GREY, ha="center", va="center", linespacing=1.4)
    save(fig, "fig02-erd.png")


# ------------------------------------------------------------------ Figure 3: sequence diagrams
def seq(ax, names, xs, y0, y1, fs=7):
    for n, x in zip(names, xs):
        box(ax, x - 8, y0, 16, 6, n, TEAL, ec=TEAL, tc="white", bold=True, fs=fs)
        ax.plot([x, x], [y0, y1], color=GREY, lw=0.9, ls="--", zorder=1)


def msg(ax, x1, x2, y, text, ret=False, fs=6.7, dy=0.9):
    ax.annotate("", xy=(x2, y), xytext=(x1, y), zorder=4,
                arrowprops=dict(arrowstyle="->", color=GREEN if ret else TEAL, lw=1.2, ls="--" if ret else "-"))
    ax.text((x1 + x2) / 2, y + dy, text, fontsize=fs, ha="center", va="bottom", zorder=5,
            bbox=dict(fc="white", ec="none", pad=0.4, alpha=0.9))


def note(ax, x, y, w, h, text, fs=6.5):
    box(ax, x, y, w, h, text, C_OPS, ec=AMBER, fs=fs)


def fig03a():
    fig, ax = canvas(7.6, 6.4, 100, 86)
    ax.text(50, 84.5, "(a) OJT time-in with no network, then sync", ha="center", fontsize=8.5, fontweight="bold", color=TEAL)
    xs = [10, 32, 56, 88]
    seq(ax, ["OJT", "App and SQLite\n(local replica)", "Sync engine", "Supabase\nsync_push + PostgreSQL"], xs, 72, 3, fs=6.6)
    msg(ax, 10, 32, 68, "1. Tap Time in (airplane mode)")
    note(ax, 16, 58, 32, 7, "2. One local transaction: INSERT punch\n(sync_status pending) + INSERT outbox op", 6.2)
    msg(ax, 32, 10, 54, "3. \"Pending sync\", 1 unsynced change", ret=True)
    ax.text(50, 49, "network returns (network plugin event)", fontsize=6.8, ha="center", color=GREY, style="italic",
            bbox=dict(fc="white", ec="none", pad=0.3))
    ax.plot([2, 98], [49, 49], color=GREY, lw=0.7, ls=":", zorder=0)
    msg(ax, 56, 32, 44, "4. Read up to 50 queued ops")
    msg(ax, 56, 88, 38, "5. rpc sync_push(ops, device_now)")
    note(ax, 60, 25, 38, 10, "6. Per op, in one subtransaction:\nop_id in processed_ops? -> duplicate\nvalidate -> else INSERT punches,\nINSERT processed_ops, trigger touch_row", 6.1)
    msg(ax, 88, 56, 21.5, "7. results: applied | duplicate | rejected", ret=True)
    msg(ax, 56, 32, 16, "8. Mark record synced, delete op from outbox")
    msg(ax, 56, 88, 10, "9. rpc sync_pull(cursor, epoch)")
    msg(ax, 88, 56, 5.5, "10. changed records, new cursor", ret=True)
    save(fig, "fig03a-workflow-ojt-sync.png")


def fig03b():
    fig, ax = canvas(7.6, 6.9, 100, 92)
    ax.text(50, 90.5, "(b) OJT submits a weekly report, facilitator approves it", ha="center", fontsize=8.5, fontweight="bold", color=TEAL)
    xs = [10, 34, 62, 90]
    seq(ax, ["OJT app", "Supabase\nPostgreSQL", "Facilitator\napp", "OJT app\n(next sync)"], xs, 78, 3, fs=6.6)
    msg(ax, 10, 34, 73, "1. sync_push: report_events create (submit)")
    note(ax, 14, 62, 40, 8.5, "2. Server: row lock on weekly_reports;\nstatus draft/returned -> submitted;\nINSERT report_events; audit_logs row", 6.1)
    msg(ax, 62, 34, 56, "3. sync_pull: report visible (RLS scope)")
    note(ax, 46, 45, 30, 6, "4. Local save + outbox op (approve),\nworks offline", 6.0)
    msg(ax, 62, 34, 41, "5. sync_push: report_events create (approve)")
    note(ax, 8, 26, 50, 10.5, "6. Server (one transaction): first decision wins;\nUPDATE weekly_reports status = approved;\nUPDATE punches of the week approved = true;\nINSERT report_events (actor, device_id, time),\naudit_logs row, notifications row", 6.1)
    msg(ax, 34, 62, 22, "7. result applied (or conflict if decided before)", ret=True)
    msg(ax, 90, 34, 15, "8. sync_pull: approved status, notification")
    msg(ax, 34, 90, 9, "9. records; app shows status Approved", ret=True)
    save(fig, "fig03b-workflow-report-approval.png")


# ------------------------------------------------------------------ Figure 6: backup and recovery topology
def fig06():
    fig, ax = canvas(7.6, 5.4, 100, 71)
    # top row: backup path (left to right)
    zone(ax, 1, 40, 25, 30, "Primary (single node)", GREEN, C_CLOUD)
    box(ax, 3, 44, 21, 20, "Supabase\nojt-dtr-dev\nPostgreSQL 17\nFree plan:\nno read replica,\nno automatic backup", "white", ec=GREEN, fs=6.6)
    zone(ax, 33, 40, 34, 30, "GitHub Actions: backup.yml", AMBER, C_OPS)
    box(ax, 35, 56, 30, 9, "1. supabase db dump (roles, schema,\ndata of public, ops, auth)", "white", ec=AMBER, fs=6.4)
    box(ax, 35, 48, 30, 6, "2. tar + GPG AES-256 (passphrase secret)", "white", ec=AMBER, fs=6.2)
    box(ax, 35, 42, 30, 4.5, "3. Weekly: Sunday 02:17 Manila", "white", ec=AMBER, fs=6.2)
    zone(ax, 74, 40, 25, 30, "Backup storage", TEAL, C_CLIENT)
    box(ax, 76, 52, 21, 14, "Private release of\nRN22345/ojt-dtr,\ntag backup-ojt-dtr-\n<project>-<UTC time>,\nnewest 8 kept", "white", fs=6.2)
    box(ax, 76, 42, 21, 7, "Photos (Storage files)\nare not in the backup (D-78)", C_NO, ec=GREY, fs=5.9, ls="--")
    arrow(ax, (24, 60), (35, 60), "dump over\nTLS 5432", fs=6.2, dy=0.5)
    arrow(ax, (65, 55), (76, 59), "upload", fs=6.2, dy=0.5)
    # middle row: restore path (right to left)
    zone(ax, 1, 21, 98, 15, "Restore path (runbook 6.3, procedure B): targets resume 30 min, rebuild 2 h (QR-RE-07)", TEAL, "none")
    box(ax, 76, 23, 21, 9, "1. download newest\nbackup, gpg -d, tar -xzf", "white", fs=6.2)
    box(ax, 51, 23, 21, 9, "2. prepare-restore.py\n(drop sessions, clear\nserver_meta, settings)", "white", fs=6.0)
    box(ax, 27, 23, 20, 9, "3. psql -1\nON_ERROR_STOP\ndata-restore.sql", "white", fs=6.2)
    box(ax, 3, 23, 20, 9, "Target: new Supabase\nproject or local stack;\nnew server epoch", "white", fs=6.0)
    arrow(ax, (86, 40), (86, 32.2), None, color=GREY, ls="--")
    arrow(ax, (76, 27.5), (72, 27.5), None)
    arrow(ax, (51, 27.5), (47, 27.5), None)
    arrow(ax, (27, 27.5), (23, 27.5), None)
    # bottom row: devices
    zone(ax, 1, 1, 98, 17, "Devices hold their own data (distributed replicas, eventual consistency)", GREEN, C_CLOUD)
    box(ax, 3, 3, 18, 9, "Phone A\nSQLite + outbox", "white", ec=GREEN, fs=6.4)
    box(ax, 23, 3, 18, 9, "Phone B\nSQLite + outbox", "white", ec=GREEN, fs=6.4)
    box(ax, 44, 3, 53, 9, "New epoch: each app pulls from cursor 0 and sends its records of the last 30 days\n"
        "again (D-19). The server applies each op_id once (processed_ops), so a resend adds no duplicate.", "white", ec=GREEN, fs=6.0)
    arrow(ax, (13, 18.2), (13, 21.2), None, color=GREEN)
    ax.text(14.4, 19.6, "resend (sync_push)", fontsize=5.9, color=GREEN, va="center", bbox=dict(fc="white", ec="none", pad=0.2))
    save(fig, "fig06-backup-recovery.png")


# ------------------------------------------------------------------ Figure 7: network and deployment
def fig07():
    fig, ax = canvas(7.6, 5.6, 100, 74)
    zone(ax, 1, 52, 33, 21, "Phone in the field (Android 11+)", TEAL, C_CLIENT)
    box(ax, 3, 55, 29, 12, "LogBound APK (debug APK by\nCI, apk.yml). SQLite replica and\noutbox: works with no network", "white", fs=6.2)
    zone(ax, 1, 2, 33, 47, "Developer PC (Windows 11, local)", GREY, "#F7F7F7")
    box(ax, 3, 34, 14, 10, "Emulator\nojt_dtr_api35", "white", fs=6.1)
    box(ax, 19, 34, 13, 10, "Admin web\nng serve\n:8100", "white", fs=6.1)
    box(ax, 3, 19, 29, 12, "Docker (D drive): local Supabase\nstack, API 127.0.0.1:54321;\nL2, L3, L4 tests (D-72)", C_CLOUD, ec=GREEN, fs=6.2)
    box(ax, 3, 5, 29, 11, "IM lab: portable PostgreSQL 17.8,\n127.0.0.1:55432, databases\nim_lab and im_restore", "white", fs=6.2)

    zone(ax, 40, 2, 34, 71, "Supabase cloud (Singapore, Free plan)", GREEN, C_CLOUD)
    box(ax, 42, 58, 30, 9, "ojt-dtr-dev\nAPI gateway, HTTPS 443", "white", ec=GREEN, bold=True, fs=6.8)
    box(ax, 42, 44, 30, 10, "Auth, Data API, Edge Function,\nStorage (container services)", "white", ec=GREEN, fs=6.4)
    box(ax, 42, 32, 30, 9, "PostgreSQL 17, one node\n(no replica)", C_DB, ec=GREEN, fs=6.4)
    box(ax, 42, 19, 30, 9, "Session pooler :5432 (TLS)\nfor dump and CLI (IPv4 hosts)", "white", ec=GREEN, fs=6.2)
    box(ax, 42, 5, 30, 10, "ojt-dtr-prod: not created\n(plan: before S5, D-40)", C_NO, ec=GREY, fs=6.2, ls="--")

    zone(ax, 80, 2, 19, 71, "GitHub and cron", AMBER, C_OPS)
    box(ax, 82, 56, 15, 11, "GitHub Actions\nubuntu-latest:\nci.yml,\nkeepalive.yml", "white", ec=AMBER, fs=6.0)
    box(ax, 82, 40, 15, 11, "cron-job.org\nsource B,\ndaily 21:17", "white", ec=AMBER, fs=6.0)
    box(ax, 82, 17, 15, 12, "backup.yml\nweekly, GPG,\nprivate release", "white", ec=AMBER, fs=6.0)

    arrow(ax, (34, 63), (42, 63), "F1: HTTPS 443\nlogin, sync, photos", fs=5.9, dy=0.5)
    arrow(ax, (34, 38), (42, 49), "F3: admin data\nand admin-users", fs=5.9, dy=-0.5, tpos=0.45, dx=-2)
    arrow(ax, (34, 24), (42, 23), "F8: CLI,\nHTTPS and 5432", fs=5.9, dy=-6.5, tpos=0.5, color=GREY, ls="--")
    arrow(ax, (82, 63), (72, 63), "F6: heartbeat,\nL2 tests", color=AMBER, fs=5.9, dy=0.5)
    arrow(ax, (82, 46), (72, 59), "F6", color=AMBER, fs=5.9, dy=0.0, tpos=0.5)
    arrow(ax, (82, 23), (72, 23.5), "F7: dump,\nTLS 5432", color=AMBER, fs=5.9, dy=0.6)
    save(fig, "fig07-network-deployment.png")


# ------------------------------------------------------------------ Figure 8: star schema
def star(ax, top, fact_name, fact_rows, full):
    dimdefs = {
        "dim_date": ["date_key PK (yyyymmdd)", "full_date, week_start", "month_start, iso_dow, is_weekend"],
        "dim_ojt": ["ojt_key PK", "ojt_id (uuid, unique)", "ojt_name, status"],
        "dim_batch": ["batch_key PK", "batch_id (uuid, unique)", "batch_name, start_date, end_date,", "required_hours"],
        "dim_company": ["company_key PK", "company_id, company_name", "city, photo_required,", "location_required"],
        "dim_facilitator": ["facilitator_key PK", "facilitator_id, name"],
    }
    left, right = ["dim_date", "dim_ojt", "dim_batch"], ["dim_company", "dim_facilitator"]
    f = table(ax, 35, top - 6, 30, fact_name, fact_rows, hdr=TEAL)
    fy_mid = f["y"] - f["h"] / 2
    ys = {}
    for i, n in enumerate(left):
        rows = [("", r) for r in dimdefs[n]] if full else [("", "key columns as above")]
        ys[n] = top - 2 - i * (17 if full else 11)
        D = table(ax, 1, ys[n], 28, n, rows, hdr=GREEN)
        p, q = (29, D["y"] - D["h"] / 2), (35, f["y"] - f["h"] * (0.2 + 0.3 * i))
        ax.plot([p[0], q[0]], [p[1], q[1]], color=TEAL, lw=1, zorder=1)
        ax.text(30.4, p[1] + 0.2, "1", fontsize=6.2, color=TEAL, fontweight="bold")
        ax.text(33.2, q[1] + 0.8, "N", fontsize=6.2, color=TEAL, fontweight="bold")
    for i, n in enumerate(right):
        rows = [("", r) for r in dimdefs[n]] if full else [("", "key columns as above")]
        ys[n] = top - 2 - i * (17 if full else 11)
        D = table(ax, 71, ys[n], 28, n, rows, hdr=GREEN)
        p, q = (71, D["y"] - D["h"] / 2), (65, f["y"] - f["h"] * (0.3 + 0.4 * i))
        ax.plot([p[0], q[0]], [p[1], q[1]], color=TEAL, lw=1, zorder=1)
        ax.text(69.4, p[1] + 0.2, "1", fontsize=6.2, color=TEAL, fontweight="bold")
        ax.text(66.6, q[1] + 0.8, "N", fontsize=6.2, color=TEAL, fontweight="bold")


def fig08():
    fig, ax = canvas(7.6, 7.5, 100, 118)
    ax.set_ylim(23, 118)
    ax.text(1, 117, "(a) Fact table 1: fact_attendance_day, one row per OJT and Manila calendar day with a time-in", fontsize=7.2, fontweight="bold", color=TEAL)
    star(ax, 115, "fact_attendance_day", [("PK", "(date_key, ojt_key)"), ("FK", "date_key, ojt_key,"), ("FK", "company_key, batch_key,"), ("FK", "facilitator_key"), ("", "sessions, worked_minutes"), ("", "first_in_minute, is_late"), ("", "open_sessions, doubtful_punches,"), ("", "corrected_punches")], True)
    ax.text(1, 60, "(b) Fact table 2: fact_weekly_report, one row per OJT and full past week of the batch (a missing report is a row)", fontsize=7.2, fontweight="bold", color=TEAL)
    star(ax, 58, "fact_weekly_report", [("PK", "(week_date_key, ojt_key)"), ("FK", "week_date_key (to dim_date),"), ("FK", "ojt_key, company_key,"), ("FK", "batch_key, facilitator_key"), ("", "status, submitted_late,"), ("", "hours_to_decision, return_count")], False)
    ax.text(50, 28, "Both facts use the same five dimensions (conformed). Dimensions use SCD type 1: the ETL overwrites changed attributes.\n"
            "Control tables: dw.etl_runs (watermark, rows, rejected rows, status) and dw.etl_rejects (source id, reason).\n"
            "1 = one dimension row, N = many fact rows. PK primary key, FK foreign key (surrogate keys).",
            fontsize=6.4, ha="center", va="center", color=GREY, linespacing=1.4)
    save(fig, "fig08-star-schema.png")


# ------------------------------------------------------------------ Figure 9: dashboard composite
def fig09():
    fig = plt.figure(figsize=(7.6, 6.9))
    fig.text(0.5, 0.968, "LogBound BI dashboard (filter: All batches; source: schema dw; cut-off 2026-12-04; synthetic lab data)",
             ha="center", fontsize=8.5, fontweight="bold", color=TEAL)
    kpis = [("450", "OJTs with attendance"), ("243,562 h", "hours logged"), ("13.4 %", "OJT-days with late time-in"),
            ("80.8 %", "expected reports approved")]
    for i, (v, t) in enumerate(kpis):
        x0 = 0.02 + i * 0.245
        fig.patches.append(Rectangle((x0, 0.905), 0.225, 0.052, transform=fig.transFigure, fc=C_CLIENT, ec=TEAL, lw=1))
        fig.text(x0 + 0.1125, 0.94, v, ha="center", va="center", fontsize=11, fontweight="bold", color=TEAL)
        fig.text(x0 + 0.1125, 0.915, t, ha="center", va="center", fontsize=6.8, color="#333")
    items = [("BI-V01 Weekly hours per OJT, by batch", "BI-V01-weekly-hours-all.png"),
             ("BI-V02 OJTs behind schedule, by host company (top 10)", "BI-V02-behind-by-company-all.png"),
             ("BI-V03 Review time of weekly reports, by facilitator", "BI-V03-review-time-all.png"),
             ("BI-V04 Late arrivals, by weekday", "BI-V04-late-by-weekday-all.png")]
    pos = [(0.01, 0.46, 0.98, 0.43), (0.01, 0.01, 0.48, 0.43), (0.51, 0.01, 0.48, 0.43)]
    # layout: V01 full width, V02 and V03 and V04 below in a row of three would be small; use 2 rows of 2 instead
    pos = [(0.01, 0.55, 0.48, 0.30), (0.51, 0.55, 0.48, 0.30), (0.01, 0.12, 0.48, 0.36), (0.51, 0.12, 0.48, 0.36)]
    for (title, f), (x, y, w, h) in zip(items, pos):
        a = fig.add_axes([x, y, w, h])
        a.imshow(mpimg.imread(BI / f))
        a.axis("off")
        a.set_title(title, fontsize=7.2, fontweight="bold", color=TEAL, loc="left")
    fig.text(0.5, 0.05, "Other filters: 2026 Summer A, 2026 Midyear B, 2026 First Sem C (files BI-V01 to BI-V04, suffix -a, -b, -c). "
             "Units: hours, percent, hours per OJT.", ha="center", fontsize=6.4, color=GREY)
    for i, (txt, y) in enumerate([("Decision: which batch needs a schedule follow-up this week.", 0.595),
                                  ("Decision: which host company the coordinator visits first.", 0.595)]):
        pass
    fig.add_artist(Rectangle((0, 0), 0, 0))
    fig.savefig(OUT / "fig09-dashboard.png", dpi=200, facecolor="white")
    plt.close(fig)
    print("wrote", OUT / "fig09-dashboard.png")


if __name__ == "__main__":
    fig01(); fig02(); fig03a(); fig03b(); fig06(); fig07(); fig08(); fig09()
