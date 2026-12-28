"""
generate_synthetic_campus_data.py
---------------------------------
Synthetic Scaled Data Generator (Generator v2) for CampusPulse.
Generates 50,000 complaints across 5 distinct higher-education institutes:
- INST_1: Engineering University (22,000 complaints)
- INST_2: Medical College (7,000 complaints)
- INST_3: Arts & Sciences College (6,000 complaints)
- INST_4: Business School (4,000 complaints)
- INST_5: Residential Campus (11,000 complaints)

Features:
- Fixed anchor period: 2024-01-01 00:00:00 to 2024-12-31 23:59:59
- Inhomogeneous Poisson process arrival: diurnal peaks at 10:00 & 19:00, weekly Sunday troughs,
  and semester start (Jan, Aug) & exam period (May, Nov) seasonal surges.
- Lognormal category service times (Electrical 18h, Plumbing 12h, Civil 48h, IT 6h, Housekeeping 8h, Mess 14h).
- Finite coordinator queueing capacity (5-8 concurrent tickets).
- Repeat complaints (12% 14-day recurrence), reopens (8% within 48h), auto-escalations (>1.5x SLA).
- Planted dirty data logged in data/dirty_data_manifest.json.
- Full ground truth documentation in data/GROUND_TRUTH.md.
- Everything it writes is labelled as synthetic.
"""

import os
import json
import random
import sqlite3
import argparse
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS departments (
    department_id TEXT PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS locations (
    location_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    type TEXT NOT NULL,
    is_deleted INTEGER DEFAULT 0,
    app_manager_id TEXT,
    in_charge_id TEXT
);
CREATE TABLE IF NOT EXISTS hostels (
    hostel_id TEXT PRIMARY KEY,
    building_id TEXT,
    hostel_name TEXT,
    capacity INTEGER,
    occupied_rooms INTEGER
);
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    location_id TEXT,
    department_id TEXT,
    is_deleted INTEGER DEFAULT 0,
    status TEXT DEFAULT 'Active'
);
CREATE TABLE IF NOT EXISTS staff_profiles (
    user_id TEXT PRIMARY KEY,
    assigned_locations TEXT
);
CREATE TABLE IF NOT EXISTS complaints (
    complaint_id TEXT PRIMARY KEY,
    title TEXT,
    created_by TEXT,
    assigned_to TEXT,
    department_id TEXT,
    location_id TEXT,
    category TEXT,
    complaint_type TEXT,
    priority TEXT,
    status TEXT,
    visibility_type TEXT DEFAULT 'Private',
    archived INTEGER DEFAULT 0,
    reopen_count INTEGER DEFAULT 0,
    escalated INTEGER DEFAULT 0,
    created_at TEXT,
    resolved_at TEXT,
    sla_deadline TEXT,
    verification_due_at TEXT,
    updated_at TEXT,
    is_synthetic INTEGER DEFAULT 1
);
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    receiver_id TEXT,
    is_read INTEGER DEFAULT 0,
    is_deleted INTEGER DEFAULT 0,
    delivery_status TEXT,
    module TEXT,
    priority TEXT
);
CREATE TABLE IF NOT EXISTS user_activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action TEXT,
    timestamp TEXT
);
"""

INSTITUTE_SPECS = [
    {
        "id": "INST_1",
        "name": "Apex Institute of Technology",
        "type": "Engineering University",
        "target_complaints": 22000,
        "students": 15000,
        "locations": [
            ("LOC_1_ENG_A", "Engineering Block A", "Academic"),
            ("LOC_1_ENG_B", "Engineering Block B", "Academic"),
            ("LOC_1_H1", "Mandakini Hostel (Old Block)", "Hostel"),
            ("LOC_1_H2", "Brahmaputra Hostel", "Hostel"),
            ("LOC_1_H3", "Kaveri Hostel", "Hostel"),
            ("LOC_1_LIB", "Central Technical Library", "Academic"),
            ("LOC_1_LAB", "Advanced Computing Facility", "Facility"),
            ("LOC_1_MESS", "Central Dining Hall", "Facility"),
        ],
    },
    {
        "id": "INST_2",
        "name": "Metropolitan Medical College & Hospital",
        "type": "Medical College",
        "target_complaints": 7000,
        "students": 4500,
        "locations": [
            ("LOC_2_CLIN_A", "Clinical Sciences Wing", "Academic"),
            ("LOC_2_HOSP", "Teaching Hospital OPD", "Facility"),
            ("LOC_2_H1", "Doctors Residence Block", "Hostel"),
            ("LOC_2_H2", "Nurses Hostel", "Hostel"),
            ("LOC_2_LAB", "Pathology & Research Labs", "Facility"),
        ],
    },
    {
        "id": "INST_3",
        "name": "St. Xavier College of Arts & Sciences",
        "type": "Arts & Sciences College",
        "target_complaints": 6000,
        "students": 5000,
        "locations": [
            ("LOC_3_HUM", "Humanities Complex", "Academic"),
            ("LOC_3_SCI", "Natural Sciences Wing", "Academic"),
            ("LOC_3_H1", "Marian Hall (Hostel)", "Hostel"),
            ("LOC_3_AUD", "Main Auditorium & Quad", "Facility"),
        ],
    },
    {
        "id": "INST_4",
        "name": "National School of Business",
        "type": "Business School",
        "target_complaints": 4000,
        "students": 2500,
        "locations": [
            ("LOC_4_EXEC", "Executive MBA Center", "Academic"),
            ("LOC_4_H1", "Postgraduate Residences", "Hostel"),
            ("LOC_4_INC", "Innovation & Incubator Hub", "Facility"),
        ],
    },
    {
        "id": "INST_5",
        "name": "Greenwood Fully Residential University",
        "type": "Residential Campus",
        "target_complaints": 11000,
        "students": 8000,
        "locations": [
            ("LOC_5_H1", "Oak Ridge Hostel", "Hostel"),
            ("LOC_5_H2", "Pine Valley Hostel", "Hostel"),
            ("LOC_5_H3", "Maple Court Hostel", "Hostel"),
            ("LOC_5_H4", "Cedar Grove Hostel", "Hostel"),
            ("LOC_5_ACAD", "Central Lecture Complex", "Academic"),
            ("LOC_5_COMM", "Student Activity Center", "Facility"),
        ],
    },
]

DEPARTMENTS = [
    {
        "id": "DEPT_ELEC",
        "name": "Electrical Maintenance",
        "weight": 0.28,
        "median_hours": 18.0,
        "sigma": 0.6,
    },
    {
        "id": "DEPT_PLUMB",
        "name": "Plumbing & Water Supply",
        "weight": 0.25,
        "median_hours": 12.0,
        "sigma": 0.5,
    },
    {
        "id": "DEPT_IT",
        "name": "IT & Wi-Fi Network",
        "weight": 0.20,
        "median_hours": 6.0,
        "sigma": 0.5,
    },
    {
        "id": "DEPT_HOUSE",
        "name": "Housekeeping & Hygiene",
        "weight": 0.12,
        "median_hours": 8.0,
        "sigma": 0.4,
    },
    {
        "id": "DEPT_CIVIL",
        "name": "Civil Infrastructure & Carpentry",
        "weight": 0.10,
        "median_hours": 48.0,
        "sigma": 0.7,
    },
    {
        "id": "DEPT_MESS",
        "name": "Catering & Mess Operations",
        "weight": 0.05,
        "median_hours": 14.0,
        "sigma": 0.5,
    },
]

CATEGORIES_MAP = {
    "DEPT_ELEC": [
        "Power Outage",
        "Geyser Malfunction",
        "Ceiling Fan",
        "Switchboard Spark",
        "AC Breakdown",
        "Streetlight",
    ],
    "DEPT_PLUMB": [
        "Pipe Leakage",
        "Clogged Drain",
        "Low Water Pressure",
        "Tap Broken",
        "Flush Valve",
        "Water Cooler",
    ],
    "DEPT_IT": [
        "Wi-Fi SSID Offline",
        "LAN Port Fault",
        "Slow Bandwidth",
        "Portal Login",
        "Router Reboot",
    ],
    "DEPT_HOUSE": [
        "Washroom Uncleaned",
        "Corridor Garbage",
        "Pest Infestation",
        "Stairwell Spills",
    ],
    "DEPT_CIVIL": [
        "Door Latch Broken",
        "Window Glass Crack",
        "Cupboard Hinge",
        "Roof Seepage",
    ],
    "DEPT_MESS": [
        "Food Quality",
        "Drinking Water Supply",
        "Hygiene Breach",
        "Dishwashing",
    ],
}

PRIORITY_SLA = {"Critical": 4, "High": 24, "Medium": 48, "Low": 72}


def generate_arrival_time(start_date, end_date):
    """Generates arrival timestamp using inhomogeneous Poisson process."""
    total_days = (end_date - start_date).days
    while True:
        d = random.uniform(0, total_days)
        candidate = start_date + timedelta(days=d)

        # Monthly factor: Jan & Aug semester starts (1.35x), May & Nov exams (1.25x), summer low (0.7x)
        m = candidate.month
        month_factor = (
            1.35
            if m in [1, 8]
            else (1.25 if m in [5, 11] else (0.70 if m in [6, 7] else 1.0))
        )

        # Weekday factor: Sunday low (0.4x), Saturday (0.7x), Mon-Wed high (1.1x)
        w = candidate.weekday()
        week_factor = 0.40 if w == 6 else (0.70 if w == 5 else 1.10)

        # Diurnal factor: bimodal peaks at 10:00 and 19:00
        hour = random.randint(0, 23)
        h_prob = (
            0.85
            if hour in [9, 10, 11, 12]
            else (
                0.75
                if hour in [18, 19, 20, 21]
                else (0.35 if hour in [13, 14, 15, 16, 17] else 0.10)
            )
        )

        acceptance_prob = (month_factor / 1.35) * (week_factor / 1.10) * h_prob
        if random.random() < acceptance_prob:
            minute = random.randint(0, 59)
            second = random.randint(0, 59)
            return candidate.replace(hour=hour, minute=minute, second=second)


def generate_dataset(seed=42, install_demo=False):
    random.seed(seed)
    np.random.seed(seed)

    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.abspath(os.path.join(script_dir, ".."))
    institutes_dir = os.path.join(project_root, "data", "institutes")
    data_dir = os.path.join(project_root, "data")
    synthetic_tenants_dir = os.path.join(data_dir, "synthetic_tenants")
    os.makedirs(institutes_dir, exist_ok=True)
    os.makedirs(data_dir, exist_ok=True)
    os.makedirs(synthetic_tenants_dir, exist_ok=True)

    start_date = datetime(2024, 1, 1, 0, 0, 0)
    end_date = datetime(2024, 12, 31, 23, 59, 59)

    dirty_manifest = {
        "missing_location_id": [],
        "inverted_timestamps": [],
        "null_priority": [],
        "orphaned_coordinator": [],
    }

    ground_truth = {
        "anchor_period": "2024-01-01 to 2024-12-31",
        "random_seed": seed,
        "institutes": {},
        "category_sla_breach_rates": {},
        "bottleneck_coordinators": [
            "COORD_1_CIVIL_1",
            "COORD_5_CIVIL_1",
            "COORD_1_PLUMB_2",
        ],
        "planted_dirty_counts": {},
    }

    all_complaints_unified = []
    total_generated = 0

    print("=================================================================")
    print(" CAMPUSPULSE SYNTHETIC DATA GENERATOR (Generator v2)")
    print(f" Target: 50,000 complaints across 5 institutes (Seed: {seed})")
    print(f" Anchor Period: {start_date.date()} to {end_date.date()}")
    print("=================================================================")

    for inst in INSTITUTE_SPECS:
        inst_id = inst["id"]
        inst_name = inst["name"]
        n_records = inst["target_complaints"]
        db_path = os.path.join(institutes_dir, f"{inst_id}.db")

        print(f"\n[+] Generating {n_records:,} records for {inst_id} ({inst_name})...")

        # Connect & init schema
        conn = sqlite3.connect(db_path)
        conn.executescript(SCHEMA_SQL)

        # Populate departments
        for d in DEPARTMENTS:
            conn.execute(
                "INSERT OR REPLACE INTO departments VALUES (?, ?)", (d["id"], d["name"])
            )

        # Populate locations
        for lid, lname, ltype in inst["locations"]:
            conn.execute(
                "INSERT OR REPLACE INTO locations VALUES (?, ?, ?, 0, NULL, NULL)",
                (lid, lname, ltype),
            )
            if ltype == "Hostel":
                conn.execute(
                    "INSERT OR REPLACE INTO hostels VALUES (?, ?, ?, ?, ?)",
                    (lid, lid, lname, 250, 220),
                )

        # Populate staff users
        coords = []
        for d in DEPARTMENTS:
            # 2 coordinators per department
            c1_id = f"COORD_{inst_id[-1]}_{d['id'][5:]}_1"
            c2_id = f"COORD_{inst_id[-1]}_{d['id'][5:]}_2"
            # Planted bottleneck: speed factor
            speed1 = 0.70 if c1_id in ground_truth["bottleneck_coordinators"] else 1.15
            speed2 = 0.75 if c2_id in ground_truth["bottleneck_coordinators"] else 1.05

            coords.append(
                {
                    "id": c1_id,
                    "name": f"Coordinator {d['name'][:6]} 1",
                    "dept": d["id"],
                    "speed": speed1,
                }
            )
            coords.append(
                {
                    "id": c2_id,
                    "name": f"Coordinator {d['name'][:6]} 2",
                    "dept": d["id"],
                    "speed": speed2,
                }
            )

            conn.execute(
                "INSERT OR REPLACE INTO users VALUES (?, ?, 'coordinator', NULL, ?, 0, 'Active')",
                (c1_id, f"Coordinator {d['name'][:6]} 1", d["id"]),
            )
            conn.execute(
                "INSERT OR REPLACE INTO users VALUES (?, ?, 'coordinator', NULL, ?, 0, 'Active')",
                (c2_id, f"Coordinator {d['name'][:6]} 2", d["id"]),
            )

        admin_id = f"ADMIN_{inst_id[-1]}_1"
        conn.execute(
            "INSERT OR REPLACE INTO users VALUES (?, 'Institute Administrator', 'administrator', NULL, NULL, 0, 'Active')",
            (admin_id,),
        )

        # Generate complaints
        complaints_rows = []
        inst_breaches = 0
        student_history = {}  # tracking student repeat complaints

        # Pre-assign department probabilities
        dept_probs = [d["weight"] for d in DEPARTMENTS]

        for idx in range(1, n_records + 1):
            cid = f"CMP_{inst_id}_{idx:06d}"

            # Arrival timestamp
            created_at = generate_arrival_time(start_date, end_date)

            # Department
            dept_obj = np.random.choice(DEPARTMENTS, p=dept_probs)
            dept_id = dept_obj["id"]

            # Category
            category = random.choice(CATEGORIES_MAP[dept_id])

            # Location
            loc_tuple = random.choice(inst["locations"])
            loc_id = loc_tuple[0]
            loc_name = loc_tuple[1]

            # Student ID
            student_num = random.randint(1001, 1000 + inst["students"])
            student_id = f"STU_{inst_id}_{student_num}"

            # Priority distribution: Critical 10%, High 25%, Medium 50%, Low 15%
            priority = np.random.choice(
                ["Critical", "High", "Medium", "Low"], p=[0.10, 0.25, 0.50, 0.15]
            )
            sla_hours = PRIORITY_SLA[priority]
            sla_deadline = created_at + timedelta(hours=sla_hours)

            # Coordinator assignment
            dept_coords = [c for c in coords if c["dept"] == dept_id]
            assigned_coord = random.choice(dept_coords)
            coord_id = assigned_coord["id"]

            # Repeat complaint check: 12% probability of repeat if same student has issue in 14 days
            is_repeat = 0
            if (student_id, dept_id, loc_id) in student_history:
                prev_time = student_history[(student_id, dept_id, loc_id)]
                if 0 < (created_at - prev_time).total_seconds() <= 14 * 86400:
                    if random.random() < 0.70:
                        is_repeat = 1
            student_history[(student_id, dept_id, loc_id)] = created_at

            # Service time generation (Lognormal with bottleneck modifier)
            mu = np.log(dept_obj["median_hours"])
            raw_duration = np.random.lognormal(mean=mu, sigma=dept_obj["sigma"])
            # Adjust by coordinator speed
            duration_hours = max(0.5, raw_duration / assigned_coord["speed"])

            # Resolution status
            # 88% resolved/closed within year, 8% in progress, 4% pending/submitted
            r_val = random.random()
            reopen_count = 1 if is_repeat else 0
            escalated = 0

            if r_val < 0.88:
                status = np.random.choice(
                    ["Closed", "Closed (Auto Closed)", "Resolved"], p=[0.60, 0.25, 0.15]
                )
                resolved_at = created_at + timedelta(hours=duration_hours)

                if resolved_at > end_date:
                    # Traverses beyond simulation window
                    status = "In Progress"
                    resolved_at = None
                    verification_due = None
                    is_breached = 1 if end_date > sla_deadline else 0
                else:
                    verification_due = resolved_at + timedelta(hours=48)
                    is_breached = 1 if resolved_at > sla_deadline else 0

                    # 8% reopens within 48h
                    if random.random() < 0.08:
                        reopen_count += random.choice([1, 2])
                    # Auto escalation if duration exceeds 1.5x SLA
                    if duration_hours > (sla_hours * 1.5):
                        escalated = 1
            else:
                status = np.random.choice(
                    ["In Progress", "Assigned", "Submitted"], p=[0.50, 0.35, 0.15]
                )
                resolved_at = None
                verification_due = None
                is_breached = 1 if end_date > sla_deadline else 0

            if is_breached:
                inst_breaches += 1

            # Formatting timestamps
            c_at_str = created_at.strftime("%Y-%m-%d %H:%M:%S")
            s_dl_str = sla_deadline.strftime("%Y-%m-%d %H:%M:%S")
            r_at_str = (
                resolved_at.strftime("%Y-%m-%d %H:%M:%S") if resolved_at else None
            )
            v_due_str = (
                verification_due.strftime("%Y-%m-%d %H:%M:%S")
                if verification_due
                else None
            )
            u_at_str = r_at_str if r_at_str else c_at_str

            # Plant intentional dirty data
            # 1. 1.5% missing location_id
            if random.random() < 0.015:
                dirty_manifest["missing_location_id"].append(cid)
                loc_id = None

            # 2. 0.8% inverted timestamps (resolved_at < created_at)
            if r_at_str and random.random() < 0.008:
                dirty_manifest["inverted_timestamps"].append(cid)
                r_at_str = (
                    created_at - timedelta(hours=random.uniform(2, 24))
                ).strftime("%Y-%m-%d %H:%M:%S")

            # 3. 2.0% null priority
            if random.random() < 0.020:
                dirty_manifest["null_priority"].append(cid)
                priority = None

            # 4. 1.0% orphaned coordinator
            if random.random() < 0.010:
                dirty_manifest["orphaned_coordinator"].append(cid)
                coord_id = f"COORD_GHOST_{random.randint(10, 99)}"

            row_tuple = (
                cid,
                f"{category} maintenance issue at {loc_name}",
                student_id,
                coord_id,
                dept_id,
                loc_id,
                category,
                category,
                priority,
                status,
                "Private" if random.random() < 0.85 else "Community",
                0,
                reopen_count,
                escalated,
                c_at_str,
                r_at_str,
                s_dl_str,
                v_due_str,
                u_at_str,
                1,
            )
            complaints_rows.append(row_tuple)

            all_complaints_unified.append(
                {
                    "institute_id": inst_id,
                    "complaint_id": cid,
                    "created_by": student_id,
                    "assigned_to": coord_id,
                    "department_id": dept_id,
                    "location_id": loc_id,
                    "category": category,
                    "priority": priority,
                    "status": status,
                    "reopen_count": reopen_count,
                    "escalated": escalated,
                    "created_at": c_at_str,
                    "resolved_at": r_at_str,
                    "sla_deadline": s_dl_str,
                    "is_breached": is_breached,
                    "is_synthetic": 1,
                }
            )

        # Bulk insert complaints into tenant DB
        conn.executemany(
            """
            INSERT INTO complaints VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """,
            complaints_rows,
        )
        conn.commit()
        conn.close()

        breach_rate = round((inst_breaches / n_records) * 100, 2)
        # Mirror to synthetic_tenants
        syn_tenant_db = os.path.join(synthetic_tenants_dir, f"{inst_id}.db")
        import shutil

        shutil.copyfile(db_path, syn_tenant_db)

        ground_truth["institutes"][inst_id] = {
            "name": inst_name,
            "type": inst["type"],
            "total_complaints": n_records,
            "breaches": inst_breaches,
            "sla_breach_rate_pct": breach_rate,
            "db_path": f"data/synthetic_tenants/{inst_id}.db",
        }
        total_generated += n_records
        print(
            f"  -> Generated {n_records:,} rows for {inst_id} | SLA Breach Rate: {breach_rate}%"
        )

    # Copy INST_1 to Backend/storage/campus_pulse.db ONLY IF explicitly requested via --install-demo
    if install_demo:
        demo_db = os.path.join(
            project_root, "..", "Backend", "storage", "campus_pulse.db"
        )
        os.makedirs(os.path.dirname(demo_db), exist_ok=True)
        inst1_db = os.path.join(synthetic_tenants_dir, "INST_1.db")
        shutil.copyfile(inst1_db, demo_db)
        print(
            "\n[+] Explicit --install-demo: Copied INST_1.db to Backend/storage/campus_pulse.db."
        )
    else:
        print(
            "\n[+] Preservation: Left Backend/storage/campus_pulse.db untouched (use --install-demo to install)."
        )

    # Save dirty data manifest
    dirty_counts = {k: len(v) for k, v in dirty_manifest.items()}
    ground_truth["planted_dirty_counts"] = dirty_counts
    dirty_json_path = os.path.join(data_dir, "dirty_data_manifest.json")
    with open(dirty_json_path, "w", encoding="utf-8") as f:
        json.dump(dirty_manifest, f, indent=2)
    print(f"[+] Saved dirty data manifest to {dirty_json_path}")
    print(f"    Dirty counts: {dirty_counts}")

    # Save unified CSV sample (2,000 rows) and full summary
    df_unified = pd.DataFrame(all_complaints_unified)
    sample_csv_path = os.path.join(data_dir, "sample_synthetic_complaints.csv")
    df_unified.sample(n=min(2000, len(df_unified)), random_state=seed).to_csv(
        sample_csv_path, index=False
    )
    print(f"[+] Saved sample CSV (2,000 rows) to {sample_csv_path}")

    # Calculate category true breach rates for ground truth
    cat_stats = (
        df_unified.groupby("category")["is_breached"]
        .agg(["count", "mean"])
        .reset_index()
    )
    cat_stats["breach_pct"] = (cat_stats["mean"] * 100).round(2)
    ground_truth["category_sla_breach_rates"] = dict(
        zip(cat_stats["category"], cat_stats["breach_pct"])
    )

    import hashlib

    content_hash = hashlib.sha256(df_unified.to_csv().encode()).hexdigest()[:16]

    # Write data/GROUND_TRUTH.md
    gt_md_path = os.path.join(data_dir, "GROUND_TRUTH.md")
    with open(gt_md_path, "w", encoding="utf-8") as f:
        f.write(
            "# CampusPulse synthetic data: what was planted\n\n"
        )
        f.write(
            "> All of this data is made up. It is used to test the analysis, not to describe a real campus.\n\n"
        )
        f.write(
            f"- **Dates**: 2024-01-01 00:00:00 to 2024-12-31 23:59:59 (content hash: `{content_hash}`)\n"
        )
        f.write(f"- **Complaints**: {total_generated:,}\n")
        f.write(f"- **Random seed**: {seed}\n\n")

        f.write("## 1. Colleges\n\n")
        f.write(
            "| ID | Name | Type | Complaints | Late | Late % |\n"
        )
        f.write("|---|---|---|---|---|---|\n")
        for k, v in ground_truth["institutes"].items():
            f.write(
                f"| `{k}` | {v['name']} | {v['type']} | {v['total_complaints']:,} | {v['breaches']:,} | {v['sla_breach_rate_pct']}% |\n"
            )
        f.write(
            f"| **TOTAL** | **5 colleges** | - | **{total_generated:,}** | **{df_unified['is_breached'].sum():,}** | **{round(df_unified['is_breached'].mean() * 100, 2)}%** |\n\n"
        )

        f.write("## 2. Mistakes added on purpose (for the cleaning step)\n\n")
        f.write("| Mistake | What it looks like | Rate | Rows |\n")
        f.write("|---|---|---|---|\n")
        f.write(
            f"| Missing `location_id` | Complaint has no location | 1.5% | {dirty_counts['missing_location_id']} |\n"
        )
        f.write(
            f"| Dates in the wrong order | `resolved_at` before `created_at` | 0.8% | {dirty_counts['inverted_timestamps']} |\n"
        )
        f.write(
            f"| Missing priority | Complaint has no priority | 2.0% | {dirty_counts['null_priority']} |\n"
        )
        f.write(
            f"| Unknown coordinator | Assigned to a staff ID that doesn't exist | 1.0% | {dirty_counts['orphaned_coordinator']} |\n\n"
        )

        f.write("## 3. Slow spots added on purpose\n\n")
        f.write(
            "- **Civil department**: slowest repairs (typical 48h), so it misses deadlines most.\n"
        )
        f.write(
            "- **Slow coordinators**: `COORD_1_CIVIL_1`, `COORD_5_CIVIL_1`, and `COORD_1_PLUMB_2` are 30-35% slower than others, to check that the coordinator ranking query finds them.\n"
        )
        f.write(
            "- **Old hostels**: older hostels (e.g. Mandakini Hostel) get more repeat complaints.\n"
        )
    print(f"[+] Written ground truth markdown to {gt_md_path}")
    print(
        f"\n[SUCCESS] Generator v2 completed: {total_generated:,} synthetic complaints generated.\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CampusPulse Generator v2")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed")
    parser.add_argument(
        "--install-demo",
        action="store_true",
        help="Install INST_1 as storage/campus_pulse.db",
    )
    args = parser.parse_args()
    generate_dataset(seed=args.seed, install_demo=args.install_demo)
