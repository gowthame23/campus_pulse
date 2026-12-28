import os


from utils.logger import get_logger


logger = get_logger(__name__)


def sync_seed_sqlite(conn, data, demo_mode):
    # In demo mode the demo emails win over any *_EMAIL env vars.
    env_email = (lambda name: None) if demo_mode else os.environ.get
    admin_email = env_email("ADMIN_EMAIL")
    if admin_email:
        conn.execute(
            "UPDATE users SET email = ? WHERE user_id = 'USR_ADMIN'",
            (admin_email,),
        )

    mgr_email = env_email("MANAGER_EMAIL")
    if mgr_email:
        conn.execute(
            "UPDATE users SET email = ? WHERE user_id = 'USR_MANAGER'",
            (mgr_email,),
        )

    student_email = env_email("STUDENT_EMAIL")
    if student_email:
        conn.execute(
            "UPDATE users SET email = ?, name = 'Student 1' WHERE user_id = 'USR_STUDENT'",
            (student_email,),
        )

    warden_email = env_email("WARDEN_EMAIL")
    if warden_email:
        conn.execute(
            "UPDATE users SET email = ? WHERE user_id = 'USR_WARDEN'",
            (warden_email,),
        )

    # Sync locations table in SQLite

    for l in data.get("locations", []):
        conn.execute(
            """

            INSERT INTO locations (location_id, name, location_type, in_charge_id, coordinator_id, app_manager_id, active, archived)

            VALUES (?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(location_id) DO UPDATE SET

                name=excluded.name,

                location_type=excluded.location_type,

                in_charge_id=COALESCE(locations.in_charge_id, excluded.in_charge_id),

                app_manager_id=COALESCE(locations.app_manager_id, excluded.app_manager_id),

                active=excluded.active,

                archived=excluded.archived

        """,
            (
                l["location_id"],
                l["name"],
                l.get("location_type"),
                l.get("in_charge_id"),
                l.get("coordinator_id"),
                l.get("app_manager_id"),
                int(l.get("active", True)),
                int(l.get("archived", False)),
            ),
        )

    # Sync department_issues table with seed departments

    conn.execute("""

        CREATE TABLE IF NOT EXISTS department_issues (

            issue_id TEXT PRIMARY KEY,

            department_id TEXT NOT NULL,

            issue_name TEXT NOT NULL,

            description TEXT,

            active INTEGER DEFAULT 1,

            created_at TEXT

        )

    """)

    for dept in data.get("departments", []):
        dept_id = dept["department_id"]

        for issue in dept.get("complaint_types", []):
            normalized_issue = (
                issue.replace(" ", "_").replace("/", "_").replace("&", "_")
            )

            issue_id = f"ISS_{dept_id}_{normalized_issue}"

            conn.execute(
                """

                INSERT OR IGNORE INTO department_issues (issue_id, department_id, issue_name, description, active, created_at)

                VALUES (?, ?, ?, ?, 1, ?)

            """,
                (
                    issue_id[:50],
                    dept_id,
                    issue,
                    f"Predefined issue for {dept['name']}",
                    "2026-08-13 00:00:00",
                ),
            )

    # Profiles

    conn.execute("""

        INSERT OR IGNORE INTO student_profiles (user_id, roll_number, department, program, year, section, hostel, block, room_number)

        SELECT 'USR_STUDENT', 'S2023001', 'CSE', 'B.Tech', '3rd', 'A', 'Hostel 1', 'Block 1', '101'

        WHERE EXISTS (SELECT 1 FROM users WHERE user_id = 'USR_STUDENT')
        """)

    conn.execute("""

        INSERT OR IGNORE INTO student_profiles (user_id, roll_number, department, program, year, section, hostel, block, room_number)

        SELECT 'USR_STUDENT_2', 'S2023002', 'ECE', 'B.Tech', '2nd', 'B', 'Hostel 2', 'Block 2', '202'

        WHERE EXISTS (SELECT 1 FROM users WHERE user_id = 'USR_STUDENT_2')
        """)

    conn.execute(
        "UPDATE users SET location_id = 'LOC_HOSTEL_1' WHERE user_id = 'USR_STUDENT' AND (location_id IS NULL OR location_id = '')"
    )

    conn.execute(
        "UPDATE users SET location_id = 'LOC_HOSTEL_2' WHERE user_id = 'USR_STUDENT_2' AND (location_id IS NULL OR location_id = '')"
    )

    # Staff profiles for the coordinators (clean setup)

    conn.execute(
        "DELETE FROM users WHERE role = 'employee' OR user_id LIKE 'USR_EMP_%'"
    )

    conn.execute("DELETE FROM staff_profiles WHERE user_id LIKE 'USR_EMP_%'")

    coordinator_profiles = [
        ("USR_COORD_1", "EMP_COORD_1", "Coordinator", None, "[]"),
        ("USR_COORD_2", "EMP_COORD_2", "Coordinator", None, "[]"),
    ]

    for uid, empid, desig, dept, locs in coordinator_profiles:
        conn.execute(
            """

            INSERT INTO staff_profiles (user_id, employee_id, designation, department, assigned_locations)

            SELECT ?, ?, ?, ?, ?

            WHERE EXISTS (SELECT 1 FROM users WHERE user_id = ?)

            ON CONFLICT(user_id) DO UPDATE SET

                designation=excluded.designation,

                department=excluded.department,

                assigned_locations=excluded.assigned_locations

        """,
            (uid, empid, desig, dept, locs, uid),
        )

    conn.execute("""

        INSERT INTO staff_profiles (user_id, employee_id, designation, department, assigned_locations)

        SELECT 'USR_MANAGER', 'EMP002', 'Operations Manager 1', 'Administration', '["LOC_HOSTEL_1", "LOC_ACADEMIC_1", "LOC_MESS_1", "LOC_SAC_1", "LOC_SPORTS_1"]'

        WHERE EXISTS (SELECT 1 FROM users WHERE user_id = 'USR_MANAGER')
        ON CONFLICT(user_id) DO UPDATE SET

            assigned_locations=excluded.assigned_locations

        """)

    conn.execute("""

        INSERT INTO staff_profiles (user_id, employee_id, designation, department, assigned_locations)

        SELECT 'USR_MANAGER_2', 'EMP004', 'Operations Manager 2', 'Administration', '["LOC_HOSTEL_2", "LOC_ACADEMIC_2", "LOC_MESS_2", "LOC_SAC_2", "LOC_SPORTS_2"]'

        WHERE EXISTS (SELECT 1 FROM users WHERE user_id = 'USR_MANAGER_2')
        ON CONFLICT(user_id) DO UPDATE SET

            assigned_locations=excluded.assigned_locations

        """)

    conn.execute("""

        INSERT INTO staff_profiles (user_id, employee_id, designation, department, assigned_locations)

        SELECT 'USR_WARDEN', 'EMP003', 'Hostel Warden 1', 'Hostel Administration', '["LOC_HOSTEL_1", "LOC_ACADEMIC_1", "LOC_MESS_1", "LOC_SAC_1", "LOC_SPORTS_1"]'

        WHERE EXISTS (SELECT 1 FROM users WHERE user_id = 'USR_WARDEN')
        ON CONFLICT(user_id) DO UPDATE SET

            assigned_locations=excluded.assigned_locations

        """)

    conn.execute("""

        INSERT INTO staff_profiles (user_id, employee_id, designation, department, assigned_locations)

        SELECT 'USR_WARDEN_2', 'EMP005', 'Hostel Warden 2', 'Hostel Administration', '["LOC_HOSTEL_2", "LOC_ACADEMIC_2", "LOC_MESS_2", "LOC_SAC_2", "LOC_SPORTS_2"]'

        WHERE EXISTS (SELECT 1 FROM users WHERE user_id = 'USR_WARDEN_2')
        ON CONFLICT(user_id) DO UPDATE SET

            assigned_locations=excluded.assigned_locations

        """)

    conn.execute("""

        INSERT OR IGNORE INTO staff_profiles (user_id, employee_id, designation, department)

        SELECT 'USR_ADMIN', 'EMP000', 'Chief Administrator', 'IT'

        WHERE EXISTS (SELECT 1 FROM users WHERE user_id = 'USR_ADMIN')
        """)

    # Coordinator initial department-based assignments

    init_coord_assignments = [
        (
            "ASGN_COORD_1_ELEC",
            "USR_COORD_1",
            "DEPT_HOSTEL_ELECTRICAL",
            "LOC_HOSTEL_1",
        ),
        (
            "ASGN_COORD_2_ELEC",
            "USR_COORD_2",
            "DEPT_HOSTEL_ELECTRICAL",
            "LOC_HOSTEL_1",
        ),
        (
            "ASGN_COORD_1_PLUMB",
            "USR_COORD_1",
            "DEPT_HOSTEL_PLUMBING",
            "LOC_HOSTEL_2",
        ),
        (
            "ASGN_COORD_2_PLUMB",
            "USR_COORD_2",
            "DEPT_HOSTEL_PLUMBING",
            "LOC_HOSTEL_2",
        ),
    ]

    for asgn_id, cid, did, lid in init_coord_assignments:
        conn.execute(
            """

            INSERT OR IGNORE INTO coordinator_assignments

            (assignment_id, coordinator_id, department_id, location_id, assigned_at, assigned_by, status)

            VALUES (?, ?, ?, ?, '2026-10-16 00:00:00', 'USR_ADMIN', 'Active')

        """,
            (asgn_id, cid, did, lid),
        )

    conn.commit()
