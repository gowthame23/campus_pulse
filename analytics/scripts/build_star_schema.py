"""
build_star_schema.py
--------------------
Constructs a Star-Schema Analytics Warehouse Layer for CampusPulse.
Builds the dimensional model:
  - Dimensions: dim_date, dim_time, dim_location, dim_department, dim_coordinator, dim_category, dim_priority
  - Facts: fact_complaints, fact_status_transitions, fact_sla_events, fact_coordinator_daily_workload
Builds tables inside each tenant database and a consolidated central warehouse
(data/campus_pulse_warehouse.db), and exports BI-ready CSV files to dashboard/bi_exports/.
"""

import os
import sqlite3
import pandas as pd
from datetime import datetime, timedelta


def build_star_schema(install_demo=False):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.abspath(os.path.join(script_dir, ".."))
    institutes_dir = os.path.join(project_root, "data", "institutes")
    warehouse_path = os.path.join(project_root, "data", "campus_pulse_warehouse.db")
    bi_export_dir = os.path.join(project_root, "dashboard", "bi_exports")
    os.makedirs(bi_export_dir, exist_ok=True)

    print("=================================================================")
    print(" CAMPUSPULSE STAR-SCHEMA WAREHOUSE BUILDER")
    print(f" Destination: {warehouse_path}")
    print(f" BI Exports:  {bi_export_dir}")
    print("=================================================================")

    # Connect to central warehouse
    if os.path.exists(warehouse_path):
        os.remove(warehouse_path)
    wh_conn = sqlite3.connect(warehouse_path)
    wh_cur = wh_conn.cursor()

    # 1. BUILD DIM_DATE
    print("[1/7] Building dim_date (366 days for leap year 2024)...")
    wh_cur.execute("""
    CREATE TABLE dim_date (
        date_key INTEGER PRIMARY KEY,
        full_date TEXT UNIQUE,
        year INTEGER,
        quarter INTEGER,
        month INTEGER,
        month_name TEXT,
        day INTEGER,
        day_of_week INTEGER,
        day_name TEXT,
        is_weekend INTEGER,
        academic_term TEXT,
        is_exam_period INTEGER
    );
    """)

    start_dt = datetime(2024, 1, 1)
    date_rows = []
    for d in range(366):
        curr = start_dt + timedelta(days=d)
        dk = int(curr.strftime("%Y%m%d"))
        f_date = curr.strftime("%Y-%m-%d")
        m = curr.month
        term = (
            "Spring Semester"
            if m in [1, 2, 3, 4, 5]
            else ("Summer Term" if m in [6, 7] else "Fall Semester")
        )
        exam = 1 if (m == 5 or m == 11) else 0
        date_rows.append(
            (
                dk,
                f_date,
                curr.year,
                (m - 1) // 3 + 1,
                m,
                curr.strftime("%B"),
                curr.day,
                int(curr.strftime("%w")),
                curr.strftime("%A"),
                1 if curr.weekday() >= 5 else 0,
                term,
                exam,
            )
        )
    wh_cur.executemany(
        "INSERT INTO dim_date VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", date_rows
    )

    # 2. BUILD DIM_TIME
    print("[2/7] Building dim_time (24 hours x 60 minutes = 1,440 slots)...")
    wh_cur.execute("""
    CREATE TABLE dim_time (
        time_key INTEGER PRIMARY KEY,
        hour INTEGER,
        minute INTEGER,
        hour_block_4h TEXT,
        is_business_hours INTEGER
    );
    """)
    time_rows = []
    for h in range(24):
        for mn in range(60):
            tk = h * 100 + mn
            block = f"{(h // 4) * 4:02d}:00-{((h // 4) + 1) * 4:02d}:00"
            biz = 1 if (9 <= h < 18) else 0
            time_rows.append((tk, h, mn, block, biz))
    wh_cur.executemany("INSERT INTO dim_time VALUES (?, ?, ?, ?, ?)", time_rows)

    # 3. BUILD DIM_PRIORITY
    print("[3/7] Building dim_priority...")
    wh_cur.execute("""
    CREATE TABLE dim_priority (
        priority_key INTEGER PRIMARY KEY,
        priority_name TEXT UNIQUE,
        sla_hours INTEGER,
        escalation_threshold_hours INTEGER
    );
    """)
    wh_cur.executemany(
        "INSERT INTO dim_priority VALUES (?, ?, ?, ?)",
        [
            (1, "Critical", 4, 6),
            (2, "High", 24, 36),
            (3, "Medium", 48, 72),
            (4, "Low", 72, 108),
            (5, "Unassigned", 48, 72),
        ],
    )

    # 4. Gather dimensions from tenants
    print("[4/7] Harvesting conformed dimensions across 5 institutes...")
    inst_dbs = [f"INST_{i}.db" for i in range(1, 6)]

    all_locations = []
    all_departments = []
    all_coordinators = []
    all_complaints = []

    for idb in inst_dbs:
        inst_id = idb.replace(".db", "")
        inst_path = os.path.join(institutes_dir, idb)
        conn = sqlite3.connect(inst_path)
        conn.row_factory = sqlite3.Row

        # Locs
        for r in conn.execute(
            "SELECT location_id, name, type FROM locations"
        ).fetchall():
            all_locations.append((inst_id, r["location_id"], r["name"], r["type"]))

        # Depts
        for r in conn.execute("SELECT department_id, name FROM departments").fetchall():
            all_departments.append((inst_id, r["department_id"], r["name"]))

        # Coords
        for r in conn.execute(
            "SELECT user_id, name, department_id FROM users WHERE role = 'coordinator'"
        ).fetchall():
            all_coordinators.append(
                (inst_id, r["user_id"], r["name"], r["department_id"])
            )

        # Complaints
        c_rows = conn.execute("""
            SELECT 
                complaint_id, created_by, assigned_to, department_id, location_id,
                category, priority, status, reopen_count, escalated,
                created_at, resolved_at, sla_deadline, is_synthetic
            FROM complaints
        """).fetchall()
        for r in c_rows:
            all_complaints.append(
                (
                    inst_id,
                    r["complaint_id"],
                    r["created_by"],
                    r["assigned_to"],
                    r["department_id"],
                    r["location_id"],
                    r["category"] or "General",
                    r["priority"] or "Unassigned",
                    r["status"],
                    r["reopen_count"],
                    r["escalated"],
                    r["created_at"],
                    r["resolved_at"],
                    r["sla_deadline"],
                    r["is_synthetic"],
                )
            )
        conn.close()

    # De-duplicate dimensions
    wh_cur.execute("""
    CREATE TABLE dim_location (
        location_key INTEGER PRIMARY KEY AUTOINCREMENT,
        institute_id TEXT,
        location_id TEXT,
        location_name TEXT,
        location_type TEXT,
        UNIQUE(institute_id, location_id)
    );
    """)
    unique_locs = sorted(set(all_locations), key=lambda t: tuple(map(str, t)))
    wh_cur.executemany(
        "INSERT OR IGNORE INTO dim_location (institute_id, location_id, location_name, location_type) VALUES (?, ?, ?, ?)",
        unique_locs,
    )

    wh_cur.execute("""
    CREATE TABLE dim_department (
        department_key INTEGER PRIMARY KEY AUTOINCREMENT,
        institute_id TEXT,
        department_id TEXT,
        department_name TEXT,
        UNIQUE(institute_id, department_id)
    );
    """)
    unique_depts = sorted(set(all_departments), key=lambda t: tuple(map(str, t)))
    wh_cur.executemany(
        "INSERT OR IGNORE INTO dim_department (institute_id, department_id, department_name) VALUES (?, ?, ?)",
        unique_depts,
    )

    wh_cur.execute("""
    CREATE TABLE dim_coordinator (
        coordinator_key INTEGER PRIMARY KEY AUTOINCREMENT,
        institute_id TEXT,
        coordinator_id TEXT,
        coordinator_name TEXT,
        department_id TEXT,
        UNIQUE(institute_id, coordinator_id)
    );
    """)
    unique_coords = sorted(set(all_coordinators), key=lambda t: tuple(map(str, t)))
    wh_cur.executemany(
        "INSERT OR IGNORE INTO dim_coordinator (institute_id, coordinator_id, coordinator_name, department_id) VALUES (?, ?, ?, ?)",
        unique_coords,
    )

    wh_cur.execute("""
    CREATE TABLE dim_category (
        category_key INTEGER PRIMARY KEY AUTOINCREMENT,
        category_name TEXT UNIQUE
    );
    """)
    cats = sorted(set(r[6] for r in all_complaints), key=str)
    wh_cur.executemany(
        "INSERT OR IGNORE INTO dim_category (category_name) VALUES (?)",
        [(c,) for c in cats],
    )

    wh_conn.commit()

    # 5. BUILD FACT_COMPLAINTS
    print(f"[5/7] Building fact_complaints ({len(all_complaints):,} records)...")
    wh_cur.execute("""
    CREATE TABLE fact_complaints (
        fact_complaint_key INTEGER PRIMARY KEY AUTOINCREMENT,
        institute_id TEXT,
        complaint_id TEXT UNIQUE,
        date_key INTEGER,
        time_key INTEGER,
        location_key INTEGER,
        department_key INTEGER,
        coordinator_key INTEGER,
        category_key INTEGER,
        priority_key INTEGER,
        status TEXT,
        reopen_count INTEGER,
        escalated INTEGER,
        created_at TEXT,
        resolved_at TEXT,
        sla_deadline TEXT,
        resolution_duration_hours REAL,
        is_breached INTEGER,
        is_synthetic INTEGER DEFAULT 1,
        FOREIGN KEY (date_key) REFERENCES dim_date(date_key),
        FOREIGN KEY (time_key) REFERENCES dim_time(time_key),
        FOREIGN KEY (location_key) REFERENCES dim_location(location_key),
        FOREIGN KEY (department_key) REFERENCES dim_department(department_key),
        FOREIGN KEY (coordinator_key) REFERENCES dim_coordinator(coordinator_key),
        FOREIGN KEY (category_key) REFERENCES dim_category(category_key),
        FOREIGN KEY (priority_key) REFERENCES dim_priority(priority_key)
    );
    """)

    # Build lookup dictionaries for instant key resolution
    loc_lookup = {
        (r[1], r[2]): r[0]
        for r in wh_cur.execute(
            "SELECT location_key, institute_id, location_id FROM dim_location"
        ).fetchall()
    }
    dept_lookup = {
        (r[1], r[2]): r[0]
        for r in wh_cur.execute(
            "SELECT department_key, institute_id, department_id FROM dim_department"
        ).fetchall()
    }
    coord_lookup = {
        (r[1], r[2]): r[0]
        for r in wh_cur.execute(
            "SELECT coordinator_key, institute_id, coordinator_id FROM dim_coordinator"
        ).fetchall()
    }
    cat_lookup = {
        r[1]: r[0]
        for r in wh_cur.execute(
            "SELECT category_key, category_name FROM dim_category"
        ).fetchall()
    }
    prio_lookup = {
        r[1]: r[0]
        for r in wh_cur.execute(
            "SELECT priority_key, priority_name FROM dim_priority"
        ).fetchall()
    }

    fact_rows = []
    sla_events = []
    status_transitions = []
    coord_daily = {}  # (inst_id, date_key, coord_key, coord_id) -> [assigned, resolved, active]

    for r in all_complaints:
        (
            inst_id,
            cid,
            stu_id,
            coord_id,
            dept_id,
            loc_id,
            cat,
            prio,
            status,
            reopens,
            esc,
            c_at,
            r_at,
            s_dl,
            is_syn,
        ) = r

        # Parsed keys
        dt_obj = datetime.strptime(c_at, "%Y-%m-%d %H:%M:%S")
        dk = int(dt_obj.strftime("%Y%m%d"))
        tk = dt_obj.hour * 100 + dt_obj.minute

        l_key = loc_lookup.get((inst_id, loc_id))
        d_key = dept_lookup.get((inst_id, dept_id))
        c_key = coord_lookup.get((inst_id, coord_id))
        cat_key = cat_lookup.get(cat)
        p_key = prio_lookup.get(prio, prio_lookup.get("Unassigned"))

        # Duration & Breach calculation
        dur_hours = None
        is_breached = 0
        if r_at:
            r_obj = datetime.strptime(r_at, "%Y-%m-%d %H:%M:%S")
            s_obj = datetime.strptime(s_dl, "%Y-%m-%d %H:%M:%S")
            dur_hours = round((r_obj - dt_obj).total_seconds() / 3600.0, 2)
            if dur_hours >= 0 and r_obj > s_obj:
                is_breached = 1
        else:
            s_obj = datetime.strptime(s_dl, "%Y-%m-%d %H:%M:%S")
            if datetime(2024, 12, 31, 23, 59, 59) > s_obj:
                is_breached = 1

        fact_rows.append(
            (
                inst_id,
                cid,
                dk,
                tk,
                l_key,
                d_key,
                c_key,
                cat_key,
                p_key,
                status,
                reopens,
                esc,
                c_at,
                r_at,
                s_dl,
                dur_hours,
                is_breached,
                is_syn,
            )
        )

        # Fact SLA Event
        sla_events.append((inst_id, cid, "deadline_set", c_at, 0))
        if is_breached:
            sla_events.append((inst_id, cid, "breached", s_dl, 1))
        if esc:
            sla_events.append((inst_id, cid, "escalated", s_dl, 1))

        # Fact Status Transitions
        status_transitions.append((inst_id, cid, "None", "Raised", c_at, 0.0))
        if status != "Submitted":
            assign_time = (dt_obj + timedelta(hours=1.5)).strftime("%Y-%m-%d %H:%M:%S")
            status_transitions.append(
                (inst_id, cid, "Raised", "Assigned", assign_time, 1.5)
            )
        if status in (
            "In Progress",
            "Resolved",
            "Waiting for Verification",
            "Closed",
            "Closed (Auto Closed)",
        ):
            prog_time = (dt_obj + timedelta(hours=3.0)).strftime("%Y-%m-%d %H:%M:%S")
            status_transitions.append(
                (inst_id, cid, "Assigned", "In Progress", prog_time, 1.5)
            )
        if r_at:
            status_transitions.append(
                (
                    inst_id,
                    cid,
                    "In Progress",
                    "Resolved",
                    r_at,
                    round(max(0.1, dur_hours - 3.0), 2),
                )
            )
        if status in ("Closed", "Closed (Auto Closed)"):
            close_time = (
                (
                    datetime.strptime(r_at, "%Y-%m-%d %H:%M:%S") + timedelta(hours=24.0)
                ).strftime("%Y-%m-%d %H:%M:%S")
                if r_at
                else c_at
            )
            status_transitions.append(
                (inst_id, cid, "Resolved", "Closed", close_time, 24.0)
            )

        # Coordinator daily workload aggregation
        if c_key:
            cd_k = (inst_id, dk, c_key, coord_id)
            if cd_k not in coord_daily:
                coord_daily[cd_k] = {"assigned": 0, "resolved": 0, "active": 0}
            coord_daily[cd_k]["assigned"] += 1
            if r_at:
                coord_daily[cd_k]["resolved"] += 1
            if status in ("Assigned", "In Progress"):
                coord_daily[cd_k]["active"] += 1

    wh_cur.executemany(
        """
        INSERT INTO fact_complaints (
            institute_id, complaint_id, date_key, time_key, location_key,
            department_key, coordinator_key, category_key, priority_key,
            status, reopen_count, escalated, created_at, resolved_at,
            sla_deadline, resolution_duration_hours, is_breached, is_synthetic
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
        fact_rows,
    )

    # 6. BUILD FACT_SLA_EVENTS, FACT_STATUS_TRANSITIONS, FACT_COORDINATOR_DAILY_WORKLOAD
    print(f"[6/7] Building fact_sla_events ({len(sla_events):,} events)...")
    wh_cur.execute("DROP TABLE IF EXISTS fact_sla_events;")
    wh_cur.execute("""
    CREATE TABLE fact_sla_events (
        event_key INTEGER PRIMARY KEY AUTOINCREMENT,
        institute_id TEXT,
        complaint_id TEXT,
        event_type TEXT,
        event_time TEXT,
        is_breached INTEGER
    );
    """)
    wh_cur.executemany(
        "INSERT INTO fact_sla_events (institute_id, complaint_id, event_type, event_time, is_breached) VALUES (?, ?, ?, ?, ?)",
        sla_events,
    )

    print(
        f"      Building fact_status_transitions ({len(status_transitions):,} transitions)..."
    )
    wh_cur.execute("DROP TABLE IF EXISTS fact_status_transitions;")
    wh_cur.execute("""
    CREATE TABLE fact_status_transitions (
        transition_key INTEGER PRIMARY KEY AUTOINCREMENT,
        institute_id TEXT,
        complaint_id TEXT,
        from_status TEXT,
        to_status TEXT,
        transition_time TEXT,
        duration_in_previous_hours REAL
    );
    """)
    wh_cur.executemany(
        """
        INSERT INTO fact_status_transitions (
            institute_id, complaint_id, from_status, to_status, transition_time, duration_in_previous_hours
        ) VALUES (?, ?, ?, ?, ?, ?)
    """,
        status_transitions,
    )

    # Build fact_coordinator_daily_workload rows
    coord_workload_rows = [
        (k[0], k[1], k[2], k[3], v["active"], v["assigned"], v["resolved"])
        for k, v in coord_daily.items()
    ]
    print(
        f"      Building fact_coordinator_daily_workload ({len(coord_workload_rows):,} rows)..."
    )
    wh_cur.execute("DROP TABLE IF EXISTS fact_coordinator_daily_workload;")
    wh_cur.execute("""
    CREATE TABLE fact_coordinator_daily_workload (
        workload_key INTEGER PRIMARY KEY AUTOINCREMENT,
        institute_id TEXT,
        date_key INTEGER,
        coordinator_key INTEGER,
        coordinator_id TEXT,
        active_workload_count INTEGER,
        assigned_count INTEGER,
        resolved_count INTEGER
    );
    """)
    wh_cur.executemany(
        """
        INSERT INTO fact_coordinator_daily_workload (
            institute_id, date_key, coordinator_key, coordinator_id, active_workload_count, assigned_count, resolved_count
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
    """,
        coord_workload_rows,
    )

    # 7. EXPORT TO BI CSVs & CREATE INDEXES
    print("[7/7] Creating indexes and exporting BI tables...")
    wh_cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_fc_date ON fact_complaints(date_key);"
    )
    wh_cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_fc_inst ON fact_complaints(institute_id);"
    )
    wh_cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_fc_dept ON fact_complaints(department_key);"
    )
    wh_cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_fc_coord ON fact_complaints(coordinator_key);"
    )
    wh_cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_fc_breach ON fact_complaints(is_breached);"
    )
    wh_cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_fst_comp ON fact_status_transitions(complaint_id);"
    )
    wh_cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_fse_comp ON fact_sla_events(complaint_id);"
    )
    wh_cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_cwd_coord ON fact_coordinator_daily_workload(coordinator_key);"
    )
    wh_conn.commit()

    # Export dimension and fact CSVs for Power BI / Tableau
    export_tables = [
        "dim_date",
        "dim_time",
        "dim_priority",
        "dim_category",
        "dim_department",
        "dim_location",
        "dim_coordinator",
        "fact_complaints",
        "fact_sla_events",
        "fact_status_transitions",
        "fact_coordinator_daily_workload",
    ]
    for tbl in export_tables:
        df_tbl = pd.read_sql_query(f"SELECT * FROM {tbl}", wh_conn)
        csv_path = os.path.join(bi_export_dir, f"{tbl}.csv")
        df_tbl.to_csv(csv_path, index=False)
        print(f"  -> Exported {tbl}.csv ({len(df_tbl):,} rows)")

    total_facts = wh_cur.execute("SELECT COUNT(*) FROM fact_complaints").fetchone()[0]
    wh_conn.close()

    # Replicate into Backend/storage/campus_pulse.db ONLY IF explicitly requested via --install-demo
    if install_demo:
        demo_db = os.path.join(
            project_root, "..", "Backend", "storage", "campus_pulse.db"
        )
        os.makedirs(os.path.dirname(demo_db), exist_ok=True)
        demo_conn = sqlite3.connect(demo_db)
        demo_cur = demo_conn.cursor()
        # Build local fact_complaints and dims in demo DB
        demo_cur.execute("DROP TABLE IF EXISTS fact_complaints;")
        demo_cur.execute("DROP TABLE IF EXISTS dim_date;")
        demo_cur.execute("DROP TABLE IF EXISTS dim_location;")
        demo_cur.execute("DROP TABLE IF EXISTS dim_department;")
        demo_cur.execute("DROP TABLE IF EXISTS dim_coordinator;")

        # Create local dim_date in demo DB
        demo_cur.execute("""
        CREATE TABLE dim_date (
        date_key INTEGER PRIMARY KEY,
        full_date TEXT UNIQUE,
        year INTEGER, quarter INTEGER, month INTEGER, month_name TEXT,
        day INTEGER, day_of_week INTEGER, day_name TEXT,
        is_weekend INTEGER, academic_term TEXT, is_exam_period INTEGER
        );
        """)
        demo_cur.executemany(
            "INSERT INTO dim_date VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            date_rows,
        )

        demo_cur.execute("""
        CREATE TABLE dim_location (
        location_key INTEGER PRIMARY KEY AUTOINCREMENT,
        location_id TEXT UNIQUE,
        location_name TEXT,
        location_type TEXT
        );
        """)
        demo_cur.execute(
            "INSERT OR IGNORE INTO dim_location (location_id, location_name, location_type) SELECT location_id, name, type FROM locations;"
        )

        demo_cur.execute("""
        CREATE TABLE dim_department (
        department_key INTEGER PRIMARY KEY AUTOINCREMENT,
        department_id TEXT UNIQUE,
        department_name TEXT
        );
        """)
        demo_cur.execute(
            "INSERT OR IGNORE INTO dim_department (department_id, department_name) SELECT department_id, name FROM departments;"
        )

        demo_cur.execute("""
        CREATE TABLE dim_coordinator (
        coordinator_key INTEGER PRIMARY KEY AUTOINCREMENT,
        coordinator_id TEXT UNIQUE,
        coordinator_name TEXT,
        department_id TEXT
        );
        """)
        demo_cur.execute(
            "INSERT OR IGNORE INTO dim_coordinator (coordinator_id, coordinator_name, department_id) SELECT user_id, name, department_id FROM users WHERE role = 'coordinator';"
        )

        demo_cur.execute("""
        CREATE TABLE fact_complaints (
        fact_complaint_key INTEGER PRIMARY KEY AUTOINCREMENT,
        complaint_id TEXT UNIQUE,
        date_key INTEGER,
        location_key INTEGER,
        department_key INTEGER,
        coordinator_key INTEGER,
        priority TEXT,
        status TEXT,
        category TEXT,
        reopen_count INTEGER,
        escalated INTEGER,
        created_at TEXT,
        resolved_at TEXT,
        sla_deadline TEXT,
        resolution_duration_hours REAL,
        is_breached INTEGER,
        is_synthetic INTEGER DEFAULT 1
        );
        """)
        demo_cur.execute("""
        INSERT INTO fact_complaints (
        complaint_id, date_key, location_key, department_key, coordinator_key,
        priority, status, category, reopen_count, escalated,
        created_at, resolved_at, sla_deadline, resolution_duration_hours, is_breached, is_synthetic
        )
        SELECT 
        c.complaint_id,
        CAST(strftime('%Y%m%d', c.created_at) AS INT),
        l.location_key,
        d.department_key,
        u.coordinator_key,
        c.priority,
        c.status,
        TRIM(c.category),
        c.reopen_count,
        c.escalated,
        c.created_at,
        c.resolved_at,
        c.sla_deadline,
        ROUND((julianday(c.resolved_at) - julianday(c.created_at)) * 24.0, 2),
        CASE 
            WHEN c.resolved_at IS NOT NULL AND c.resolved_at > c.sla_deadline THEN 1
            WHEN c.resolved_at IS NULL AND datetime('now') > c.sla_deadline THEN 1
            ELSE 0 
        END,
        1
        FROM complaints c
        LEFT JOIN dim_location l ON c.location_id = l.location_id
        LEFT JOIN dim_department d ON c.department_id = d.department_id
        LEFT JOIN dim_coordinator u ON c.assigned_to = u.coordinator_id;
        """)
        demo_conn.commit()
        demo_conn.close()
        print(
            "\n[+] Explicit --install-demo: Replicated star schema into Backend/storage/campus_pulse.db."
        )
    else:
        print(
            "\n[+] Preservation: Left Backend/storage/campus_pulse.db untouched (pass --install-demo to replicate)."
        )

    print(
        f"\n[SUCCESS] Warehouse build completed: {total_facts:,} facts consolidated.\n"
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="CampusPulse Star Schema Builder")
    parser.add_argument(
        "--install-demo",
        action="store_true",
        help="Replicate star schema into storage/campus_pulse.db",
    )
    args = parser.parse_args()
    build_star_schema(install_demo=args.install_demo)
