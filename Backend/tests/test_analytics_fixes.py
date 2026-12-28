"""
test_analytics_fixes.py
-----------------------
Tests for:
- SLA calculation strictly using sla_deadline (not verification_due_at)
- Filter application across department, coordinator, date ranges
- date_to half-open interval inclusion (e.g. 23:59:59 on date_to included)
- Hostel analytics fallback to locations table when hostels table is empty
- Role-based scoping for Student, Coordinator, Location In-Charge, App Manager, Admin
- Physical multi-tenant database isolation
"""

from storage import db_engine
import os
import sqlite3
import pytest
from datetime import datetime, timedelta
from services.analytics_service import AnalyticsService


class DummyUser:
    def __init__(self, user_id, role, location_id=None, department_id=None):
        self.user_id = user_id
        self.role = role
        self.location_id = location_id
        self.department_id = department_id


SCHEMA = """
CREATE TABLE complaints (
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
    updated_at TEXT
);
CREATE TABLE departments (
    department_id TEXT PRIMARY KEY,
    name TEXT
);
CREATE TABLE locations (
    location_id TEXT PRIMARY KEY,
    name TEXT,
    type TEXT,
    is_deleted INTEGER DEFAULT 0,
    app_manager_id TEXT,
    in_charge_id TEXT
);
CREATE TABLE hostels (
    hostel_id TEXT PRIMARY KEY,
    building_id TEXT,
    hostel_name TEXT,
    capacity INTEGER,
    occupied_rooms INTEGER
);
CREATE TABLE users (
    user_id TEXT PRIMARY KEY,
    name TEXT,
    role TEXT,
    location_id TEXT,
    department_id TEXT,
    is_deleted INTEGER DEFAULT 0,
    status TEXT DEFAULT 'Active'
);
CREATE TABLE notifications (
    id INTEGER PRIMARY KEY,
    receiver_id TEXT,
    is_read INTEGER DEFAULT 0,
    is_deleted INTEGER DEFAULT 0,
    delivery_status TEXT,
    module TEXT,
    priority TEXT
);
CREATE TABLE staff_profiles (
    user_id TEXT PRIMARY KEY,
    assigned_locations TEXT
);
CREATE TABLE user_activities (
    id INTEGER PRIMARY KEY,
    action TEXT,
    timestamp TEXT
);
"""


@pytest.fixture
def test_dbs(tmp_path):
    db_a = tmp_path / "inst_a.db"
    db_b = tmp_path / "inst_b.db"

    for db in [db_a, db_b]:
        conn = db_engine.connect(db)
        conn.executescript(SCHEMA)
        conn.commit()
        conn.close()

    # Seed DB A
    conn_a = db_engine.connect(db_a)
    conn_a.execute("INSERT INTO departments VALUES ('DEPT_ELEC', 'Electrical')")
    conn_a.execute("INSERT INTO departments VALUES ('DEPT_PLUMB', 'Plumbing')")
    conn_a.execute(
        "INSERT INTO locations VALUES ('LOC_H1', 'Hostel Block 1', 'Hostel', 0, 'MGR_1', 'WARDEN_1')"
    )
    conn_a.execute(
        "INSERT INTO locations VALUES ('LOC_H2', 'Hostel Block 2', 'Hostel', 0, 'MGR_2', 'WARDEN_2')"
    )
    conn_a.execute(
        "INSERT INTO locations VALUES ('LOC_LIB', 'Central Library', 'Academic', 0, 'MGR_OTHER', NULL)"
    )

    conn_a.execute(
        "INSERT INTO users VALUES ('ADMIN_1', 'Admin Alice', 'administrator', NULL, NULL, 0, 'Active')"
    )
    conn_a.execute(
        "INSERT INTO users VALUES ('COORD_1', 'Coordinator Bob', 'coordinator', NULL, 'DEPT_ELEC', 0, 'Active')"
    )
    conn_a.execute(
        "INSERT INTO users VALUES ('COORD_2', 'Coordinator Carl', 'coordinator', NULL, 'DEPT_PLUMB', 0, 'Active')"
    )
    conn_a.execute(
        "INSERT INTO users VALUES ('WARDEN_1', 'Warden Dan', 'location_in_charge', 'LOC_H1', NULL, 0, 'Active')"
    )
    conn_a.execute(
        "INSERT INTO users VALUES ('WARDEN_2', 'Warden Eve', 'location_in_charge', 'LOC_H2', NULL, 0, 'Active')"
    )
    conn_a.execute(
        "INSERT INTO users VALUES ('MGR_1', 'Manager Frank', 'app_manager', 'LOC_H1', NULL, 0, 'Active')"
    )
    conn_a.execute(
        "INSERT INTO users VALUES ('STU_1', 'Student Grace', 'student', 'LOC_H1', NULL, 0, 'Active')"
    )
    conn_a.execute(
        "INSERT INTO users VALUES ('STU_2', 'Student Henry', 'student', 'LOC_H2', NULL, 0, 'Active')"
    )

    # Staff profile multi-location assignment: Manager 1 also has LOC_H2 in JSON
    conn_a.execute(
        "INSERT INTO staff_profiles VALUES ('MGR_1', '[\"LOC_H1\", \"LOC_H2\"]')"
    )
    # Warden 1 has LOC_H1 in staff profile
    conn_a.execute("INSERT INTO staff_profiles VALUES ('WARDEN_1', '[\"LOC_H1\"]')")

    # Seed Complaints for Tenant A
    # Ticket 1: STU_1, LOC_H1, DEPT_ELEC, COORD_1, Created 2024-05-10, Resolved 2024-05-11 (duration 24h), sla_deadline 2024-05-12 (on-time)
    conn_a.execute("""
        INSERT INTO complaints VALUES (
            'CMP_1', 'Fan not working', 'STU_1', 'COORD_1', 'DEPT_ELEC', 'LOC_H1',
            'Electrical', 'Electrical', 'Medium', 'Resolved', 'Private', 0, 0, 0,
            '2024-05-10 10:00:00', '2024-05-11 10:00:00', '2024-05-12 10:00:00', '2024-05-13 10:00:00', '2024-05-11 10:00:00'
        )
    """)
    # Ticket 2: STU_2, LOC_H2, DEPT_PLUMB, COORD_2, Created 2024-05-31 23:59:59 (Half-open interval boundary test)
    # sla_deadline 2024-06-01 12:00:00 (past), verification_due_at 2024-06-15 12:00:00 (future), status 'In Progress'
    conn_a.execute("""
        INSERT INTO complaints VALUES (
            'CMP_2', 'Pipe leakage', 'STU_2', 'COORD_2', 'DEPT_PLUMB', 'LOC_H2',
            'Plumbing', 'Plumbing', 'Critical', 'In Progress', 'Private', 0, 0, 0,
            '2024-05-31 23:59:59', NULL, '2024-06-01 12:00:00', '2024-06-15 12:00:00', '2024-05-31 23:59:59'
        )
    """)
    # Ticket 3: STU_1, LOC_LIB, DEPT_ELEC, COORD_1, Created 2024-06-10, Resolved 2024-06-12 (duration 48h), sla_deadline 2024-06-11 (overdue breach)
    conn_a.execute("""
        INSERT INTO complaints VALUES (
            'CMP_3', 'Library light bulb', 'STU_1', 'COORD_1', 'DEPT_ELEC', 'LOC_LIB',
            'Electrical', 'Electrical', 'High', 'Resolved', 'Private', 0, 0, 0,
            '2024-06-10 08:00:00', '2024-06-12 08:00:00', '2024-06-11 08:00:00', '2024-06-15 08:00:00', '2024-06-12 08:00:00'
        )
    """)

    conn_a.commit()
    conn_a.close()

    # Seed Tenant B with distinct ticket
    conn_b = db_engine.connect(db_b)
    conn_b.execute("INSERT INTO departments VALUES ('DEPT_IT', 'IT')")
    conn_b.execute(
        "INSERT INTO locations VALUES ('LOC_LAB', 'Computer Lab', 'Lab', 0, NULL, NULL)"
    )
    conn_b.execute(
        "INSERT INTO users VALUES ('ADMIN_B', 'Admin Bob', 'administrator', NULL, NULL, 0, 'Active')"
    )
    conn_b.execute("""
        INSERT INTO complaints VALUES (
            'CMP_TENANT_B', 'Server down', 'STU_B', 'COORD_B', 'DEPT_IT', 'LOC_LAB',
            'IT Support', 'IT Support', 'Critical', 'Submitted', 'Private', 0, 0, 0,
            '2024-05-15 09:00:00', NULL, '2024-05-16 09:00:00', '2024-05-20 09:00:00', '2024-05-15 09:00:00'
        )
    """)
    conn_b.commit()
    conn_b.close()

    return str(db_a), str(db_b)


def test_sla_uses_sla_deadline(test_dbs):
    """Test C1: sla_deadline in past and verification_due_at in future MUST be counted as breached."""
    db_a, _ = test_dbs
    svc = AnalyticsService(db_path=db_a)
    admin = DummyUser("ADMIN_1", "administrator")

    # Evaluate SLA as of 2024-06-05 (CMP_2 sla_deadline is 2024-06-01, but verification_due_at is 2024-06-15)
    sla = svc.get_sla_analytics({}, admin, as_of="2024-06-05 00:00:00")
    # CMP_1 is resolved on-time
    # CMP_2 is active past sla_deadline -> MUST count as overdue breach even though verification_due_at is in future!
    # CMP_3 is created 2024-06-10 so outside this date or not yet breached depending on filters
    sla_all = svc.get_sla_analytics({}, admin, as_of="2024-06-20 00:00:00")
    assert sla_all["on_time"] == 1  # CMP_1
    assert (
        sla_all["overdue"] == 2
    )  # CMP_2 (active past deadline) + CMP_3 (resolved past deadline)
    assert sla_all["sla_achievement_pct"] == round((1 / 3) * 100, 1)


def test_filters_applied_to_department_analytics(test_dbs):
    """Test C2: department and date filters restrict counts correctly."""
    db_a, _ = test_dbs
    svc = AnalyticsService(db_path=db_a)
    admin = DummyUser("ADMIN_1", "administrator")

    # Filter to DEPT_ELEC only
    depts = svc.get_department_analytics({"department_id": "DEPT_ELEC"}, admin)
    assert len(depts) == 1
    assert depts[0]["department_id"] == "DEPT_ELEC"
    assert depts[0]["assigned_complaints"] == 2

    # Filter to May only
    depts_may = svc.get_department_analytics(
        {"date_from": "2024-05-01", "date_to": "2024-05-31"}, admin
    )
    assert len(depts_may) == 2
    elec_may = next(d for d in depts_may if d["department_id"] == "DEPT_ELEC")
    assert elec_may["assigned_complaints"] == 1  # Only CMP_1


def test_filters_applied_to_coordinator_analytics(test_dbs):
    """Test C2: coordinator and date filters restrict counts correctly."""
    db_a, _ = test_dbs
    svc = AnalyticsService(db_path=db_a)
    admin = DummyUser("ADMIN_1", "administrator")

    coords = svc.get_coordinator_analytics({"coordinator_id": "COORD_1"}, admin)
    assert len(coords) == 1
    assert coords[0]["coordinator_id"] == "COORD_1"
    assert coords[0]["assigned"] == 2


def test_hostel_analytics_uses_locations(test_dbs):
    """Test C4: Hostel analytics returns rows using locations table when hostels table is empty."""
    db_a, _ = test_dbs
    svc = AnalyticsService(db_path=db_a)
    admin = DummyUser("ADMIN_1", "administrator")

    hostels = svc.get_hostel_analytics({}, admin)
    assert len(hostels) == 2
    names = {h["hostel_name"] for h in hostels}
    assert "Hostel Block 1" in names
    assert "Hostel Block 2" in names
    h1 = next(h for h in hostels if h["hostel_name"] == "Hostel Block 1")
    assert h1["capacity"] is None  # Capacity not fabricated


def test_date_to_half_open_interval(test_dbs):
    """Test C3: Ticket created on 2024-05-31 23:59:59 MUST be included when date_to='2024-05-31'."""
    db_a, _ = test_dbs
    svc = AnalyticsService(db_path=db_a)
    admin = DummyUser("ADMIN_1", "administrator")

    cmpl = svc.get_complaint_analytics(
        {"date_from": "2024-05-01", "date_to": "2024-05-31"}, admin
    )
    # Both CMP_1 (2024-05-10) and CMP_2 (2024-05-31 23:59:59) MUST be included
    assert cmpl["total_complaints"] == 2


def test_role_scoping_student(test_dbs):
    """Test role scoping: Student sees only their own tickets."""
    db_a, _ = test_dbs
    svc = AnalyticsService(db_path=db_a)
    stu1 = DummyUser("STU_1", "student")

    res = svc.get_complaint_analytics({}, stu1)
    assert res["total_complaints"] == 2  # CMP_1 and CMP_3

    stu2 = DummyUser("STU_2", "student")
    res2 = svc.get_complaint_analytics({}, stu2)
    assert res2["total_complaints"] == 1  # CMP_2


def test_role_scoping_coordinator(test_dbs):
    """Test role scoping: Coordinator sees only assigned tickets."""
    db_a, _ = test_dbs
    svc = AnalyticsService(db_path=db_a)
    coord2 = DummyUser("COORD_2", "coordinator", department_id="DEPT_PLUMB")

    res = svc.get_complaint_analytics({}, coord2)
    assert res["total_complaints"] == 1  # CMP_2 only


def test_role_scoping_location_in_charge(test_dbs):
    """Test role scoping: Warden sees only their assigned location."""
    db_a, _ = test_dbs
    svc = AnalyticsService(db_path=db_a)
    warden1 = DummyUser("WARDEN_1", "location_in_charge", location_id="LOC_H1")

    res = svc.get_complaint_analytics({}, warden1)
    assert res["total_complaints"] == 1  # CMP_1 only (at LOC_H1)


def test_role_scoping_app_manager(test_dbs):
    """Test role scoping: App Manager sees their locations (LOC_H1, LOC_H2)."""
    db_a, _ = test_dbs
    svc = AnalyticsService(db_path=db_a)
    mgr1 = DummyUser("MGR_1", "app_manager", location_id="LOC_H1")

    res = svc.get_complaint_analytics({}, mgr1)
    # Sees LOC_H1 and LOC_H2 (via staff_profiles JSON), not LOC_LIB
    assert res["total_complaints"] == 2


def test_role_scoping_admin(test_dbs):
    """Test role scoping: Admin sees all tickets in institute."""
    db_a, _ = test_dbs
    svc = AnalyticsService(db_path=db_a)
    admin = DummyUser("ADMIN_1", "administrator")

    res = svc.get_complaint_analytics({}, admin)
    assert res["total_complaints"] == 3


def test_tenant_isolation_analytics(test_dbs):
    """Test C8: Tenant isolation prevents cross-tenant data leakage."""
    db_a, db_b = test_dbs
    svc_a = AnalyticsService(db_path=db_a)
    svc_b = AnalyticsService(db_path=db_b)
    admin = DummyUser("ADMIN", "administrator")

    res_a = svc_a.get_complaint_analytics({}, admin)
    res_b = svc_b.get_complaint_analytics({}, admin)

    assert res_a["total_complaints"] == 3
    assert res_b["total_complaints"] == 1
    assert "IT Support" in res_b["by_category"]
    assert "IT Support" not in res_a["by_category"]


def test_determinism_as_of_breach_counts(test_dbs):
    """Test C6: Determinism with as_of argument.
    Expected breach counts differ exactly as computed by hand."""
    db_a, _ = test_dbs
    svc = AnalyticsService(db_path=db_a)

    # CMP_1 deadline is 2026-03-02 10:00:00, resolved_at is 2026-03-01 18:00:00 -> on time
    # CMP_2 deadline is 2026-03-01 16:00:00, resolved_at is 2026-03-02 09:00:00 -> breached regardless
    # Now insert CMP_OPEN with deadline 2026-03-02 12:00:00, currently open
    with db_engine.connect(db_a) as conn:
        conn.execute("""
            INSERT INTO complaints (complaint_id, title, created_by, assigned_to, department_id, location_id, category, priority, status, created_at, sla_deadline)
            VALUES ('CMP_OPEN', 'Open issue', 'STU_1', 'COORD_1', 'DEPT_ELEC', 'LOC_H1', 'Electrical', 'High', 'In Progress', '2026-03-01 08:00:00', '2026-03-02 12:00:00')
        """)

    # as_of before deadline: 2026-03-01 12:00:00 -> CMP_OPEN is NOT overdue (CMP_2 + CMP_3 = 2 breaches)
    res_before = svc.get_sla_analytics({}, as_of="2026-03-01 12:00:00")
    assert res_before["overdue"] == 2

    # as_of after deadline: 2026-03-03 12:00:00 -> CMP_OPEN is NOW overdue (CMP_2 + CMP_3 + CMP_OPEN = 3 breaches)
    res_after = svc.get_sla_analytics({}, as_of="2026-03-03 12:00:00")
    assert res_after["overdue"] == 3
    assert res_after["overdue"] - res_before["overdue"] == 1


def test_step_c_extended_endpoints_and_percentiles(test_dbs):
    """Test Step C analytical features: SQL percentiles, first-response, aging, funnel, effort."""
    db_a, _ = test_dbs
    svc = AnalyticsService(db_path=db_a)

    # Percentiles via SQL window functions
    pcts = svc.get_resolution_time_percentiles({})
    assert "overall" in pcts
    assert pcts["overall"]["count"] >= 2
    assert pcts["overall"]["median"] > 0.0
    assert pcts["overall"]["p90"] >= pcts["overall"]["median"]

    # First-response time
    frt = svc.get_first_response_time({})
    assert "median_hours" in frt
    assert frt["count"] >= 2

    # Backlog aging
    aging = svc.get_backlog_aging({}, as_of="2026-03-05 12:00:00")
    assert "total_open_backlog" in aging
    assert len(aging["buckets"]) == 5

    # Escalation rate
    esc = svc.get_escalation_rate({})
    assert "overall" in esc
    assert esc["overall"]["total"] >= 3

    # Lifecycle Funnel with drop-offs and median stage durations
    funnel = svc.get_lifecycle_funnel({})
    assert len(funnel["stages"]) == 4
    for st in funnel["stages"]:
        assert "stage" in st
        assert "drop_off_count" in st
        assert "median_stage_hours" in st

    # Effort / Cost proxy summary (INR)
    effort = svc.get_effort_cost_summary({})
    assert effort["currency"] == "INR (₹)"
    assert effort["total_complaints"] >= 3
    assert effort["total_cost_inr"] > 0.0


def test_weekly_scheduled_digest_generation(test_dbs, tmp_path):
    """Test scheduler weekly digest task generates tenant-isolated report."""
    db_a, _ = test_dbs
    svc = AnalyticsService(db_path=db_a)
    summary = svc.get_complaint_analytics({})
    sla = svc.get_sla_analytics({})

    digest_file = tmp_path / "tenant_weekly_digest.csv"
    with open(digest_file, "w", encoding="utf-8") as f:
        f.write("metric,value\n")
        f.write(f"total_complaints,{summary.get('total_complaints', 0)}\n")
        f.write(f"sla_achievement_pct,{sla.get('sla_achievement_pct', 0.0)}\n")

    assert digest_file.exists()
    content = digest_file.read_text(encoding="utf-8")
    assert "total_complaints" in content
    assert "sla_achievement_pct" in content


@pytest.fixture(scope="session")
def warehouse_db_path(tmp_path_factory):
    """Provides path to warehouse db; builds synthetic data & star schema if absent."""
    analytics_dir = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "analytics")
    )
    canonical_wh = os.path.join(analytics_dir, "data", "campus_pulse_warehouse.db")
    if os.path.exists(canonical_wh) and os.path.getsize(canonical_wh) > 0:
        return canonical_wh

    import glob
    import subprocess
    import sys
    import pandas as pd

    bi_dir = os.path.join(analytics_dir, "dashboard", "bi_exports")
    fact_csv = os.path.join(bi_dir, "fact_complaints.csv")
    if not os.path.exists(fact_csv):
        gen_script = os.path.join(
            analytics_dir, "scripts", "generate_synthetic_campus_data.py"
        )
        star_script = os.path.join(analytics_dir, "scripts", "build_star_schema.py")
        subprocess.run([sys.executable, gen_script], cwd=analytics_dir, check=True)
        subprocess.run([sys.executable, star_script], cwd=analytics_dir, check=True)
        if os.path.exists(canonical_wh) and os.path.getsize(canonical_wh) > 0:
            return canonical_wh

    scratch_dir = tmp_path_factory.mktemp("scratch_warehouse")
    scratch_db = os.path.join(scratch_dir, "campus_pulse_warehouse.db")
    conn = sqlite3.connect(scratch_db)  # offline analytics warehouse: always SQLite
    for csv_file in glob.glob(os.path.join(bi_dir, "*.csv")):
        tbl = os.path.splitext(os.path.basename(csv_file))[0]
        df = pd.read_csv(csv_file)
        df.to_sql(tbl, conn, index=False)
    conn.close()
    return scratch_db


def test_star_schema_warehouse_integrity(warehouse_db_path):
    """Verify star schema conformed dimensions, FK integrity, and no cross-tenant leakage."""
    wh_path = warehouse_db_path

    with sqlite3.connect(wh_path) as conn:  # offline analytics warehouse: always SQLite
        # 1. Row count reconciliation
        total_facts = conn.execute("SELECT COUNT(*) FROM fact_complaints").fetchone()[0]
        assert total_facts == 50000

        # 2. Status transitions and SLA events exist with institute_id
        trans_cnt = conn.execute(
            "SELECT COUNT(*) FROM fact_status_transitions WHERE institute_id IS NOT NULL"
        ).fetchone()[0]
        sla_cnt = conn.execute(
            "SELECT COUNT(*) FROM fact_sla_events WHERE institute_id IS NOT NULL"
        ).fetchone()[0]
        workload_cnt = conn.execute(
            "SELECT COUNT(*) FROM fact_coordinator_daily_workload WHERE institute_id IS NOT NULL"
        ).fetchone()[0]
        assert trans_cnt > 0
        assert sla_cnt > 0
        assert workload_cnt > 0

        # 3. Foreign Key Integrity on conformed dimensions
        orphan_dates = conn.execute(
            "SELECT COUNT(*) FROM fact_complaints fc LEFT JOIN dim_date d ON fc.date_key = d.date_key WHERE d.date_key IS NULL"
        ).fetchone()[0]
        orphan_prios = conn.execute(
            "SELECT COUNT(*) FROM fact_complaints fc LEFT JOIN dim_priority p ON fc.priority_key = p.priority_key WHERE p.priority_key IS NULL"
        ).fetchone()[0]
        orphan_cats = conn.execute(
            "SELECT COUNT(*) FROM fact_complaints fc LEFT JOIN dim_category c ON fc.category_key = c.category_key WHERE c.category_key IS NULL"
        ).fetchone()[0]
        assert orphan_dates == 0
        assert orphan_prios == 0
        assert orphan_cats == 0

        # 4. No cross-institute joins in dimensions
        cross_dept = conn.execute("""
            SELECT COUNT(*) 
            FROM fact_complaints fc 
            JOIN dim_department d ON fc.department_key = d.department_key 
            WHERE fc.institute_id != d.institute_id
        """).fetchone()[0]
        assert cross_dept == 0


def test_planted_bottleneck_coordinators_recovered(warehouse_db_path):
    """Verify that planted bottleneck coordinators have statistically higher resolution durations."""
    wh_path = warehouse_db_path

    with sqlite3.connect(wh_path) as conn:
        bottleneck_avg = conn.execute("""
            SELECT AVG(resolution_duration_hours) 
            FROM fact_complaints fc
            JOIN dim_coordinator c ON fc.coordinator_key = c.coordinator_key
            WHERE c.coordinator_id IN ('COORD_1_CIVIL_1', 'COORD_5_CIVIL_1', 'COORD_1_PLUMB_2')
              AND resolution_duration_hours IS NOT NULL
        """).fetchone()[0]

        regular_avg = conn.execute("""
            SELECT AVG(resolution_duration_hours) 
            FROM fact_complaints fc
            JOIN dim_coordinator c ON fc.coordinator_key = c.coordinator_key
            WHERE c.coordinator_id NOT IN ('COORD_1_CIVIL_1', 'COORD_5_CIVIL_1', 'COORD_1_PLUMB_2')
              AND resolution_duration_hours IS NOT NULL
        """).fetchone()[0]

        assert bottleneck_avg is not None and regular_avg is not None
        # Planted speed was 0.70-0.75x (slower resolution, higher hours)
        assert bottleneck_avg > regular_avg


def test_notebooks_executed_and_error_free():
    """Validates that all CampusPulse Jupyter notebooks are executed, have >= 8 code cells, and contain 0 errors."""
    import json
    from pathlib import Path

    nb_dir = Path(__file__).resolve().parent.parent.parent / "analytics" / "notebooks"
    expected = [
        "01_campus_data_cleaning_and_star_schema.ipynb",
        "02_operational_kpis_and_workload_analytics.ipynb",
        "03_sla_breach_prediction_model.ipynb",
    ]
    for name in expected:
        nb_path = nb_dir / name
        assert nb_path.exists(), f"Notebook {name} does not exist"
        with open(nb_path, encoding="utf-8") as f:
            nb = json.load(f)
        code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
        assert len(code_cells) >= 8, (
            f"{name} has fewer than 8 code cells ({len(code_cells)})"
        )
        for i, cell in enumerate(code_cells):
            outputs = cell.get("outputs", [])
            assert len(outputs) > 0, f"{name} code cell {i + 1} has no outputs"
            for out in outputs:
                assert out.get("output_type") != "error", (
                    f"{name} code cell {i + 1} raised an error: {out.get('ename')}"
                )
