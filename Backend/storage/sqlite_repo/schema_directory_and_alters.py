import sqlite3


def create_directory_tables_and_alters(connection):
    connection.execute("""
        CREATE TABLE IF NOT EXISTS academic_programs (
            program_id TEXT PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            duration_years INTEGER NOT NULL DEFAULT 4,
            description TEXT,
            created_at TEXT NOT NULL
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS activation_tokens (
            token_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            email TEXT NOT NULL,
            token TEXT NOT NULL UNIQUE,
            expires_at TEXT NOT NULL,
            used INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
        """)
    prog_count = connection.execute(
        "SELECT COUNT(*) FROM academic_programs"
    ).fetchone()[0]
    if prog_count == 0:
        now_str = "2024-01-01T00:00:00"
        default_programs = [
            (
                "PROG_BTECH",
                "B.Tech",
                4,
                "Bachelor of Technology (4 Years Undergraduate Program)",
                now_str,
            ),
            (
                "PROG_DEGREE",
                "Degree",
                3,
                "Undergraduate Degree Program (3 Years)",
                now_str,
            ),
            (
                "PROG_MTECH",
                "M.Tech",
                2,
                "Master of Technology (2 Years Postgraduate Program)",
                now_str,
            ),
            (
                "PROG_MBA",
                "MBA",
                2,
                "Master of Business Administration (2 Years Postgraduate Program)",
                now_str,
            ),
        ]
        connection.executemany(
            "INSERT OR IGNORE INTO academic_programs (program_id, name, duration_years, description, created_at) VALUES (?, ?, ?, ?, ?)",
            default_programs,
        )

    connection.execute("""
        CREATE TABLE IF NOT EXISTS student_profiles (
            user_id TEXT PRIMARY KEY,
            roll_number TEXT NOT NULL UNIQUE,
            department TEXT,
            program TEXT,
            year TEXT,
            section TEXT,
            hostel TEXT,
            block TEXT,
            room_number TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS staff_profiles (
            user_id TEXT PRIMARY KEY,
            employee_id TEXT NOT NULL UNIQUE,
            designation TEXT,
            department TEXT,
            assigned_locations TEXT,
            assigned_categories TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS user_activities (
            activity_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            action TEXT NOT NULL,
            performed_by TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            remarks TEXT
        )
        """)
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_student_roll ON student_profiles(roll_number)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_staff_emp ON staff_profiles(employee_id)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_user_activities ON user_activities(user_id)"
    )

    connection.execute("""
        CREATE TABLE IF NOT EXISTS campuses (
            campus_id TEXT PRIMARY KEY,
            campus_name TEXT NOT NULL,
            campus_code TEXT NOT NULL UNIQUE,
            description TEXT,
            address TEXT,
            city TEXT,
            state TEXT,
            country TEXT,
            postal_code TEXT,
            contact_email TEXT,
            contact_phone TEXT,
            status TEXT NOT NULL DEFAULT 'Active',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            created_by TEXT NOT NULL,
            is_deleted INTEGER NOT NULL DEFAULT 0,
            deleted_at TEXT,
            deleted_by TEXT
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS buildings (
            building_id TEXT PRIMARY KEY,
            campus_id TEXT NOT NULL,
            building_name TEXT NOT NULL,
            building_code TEXT NOT NULL,
            building_type TEXT NOT NULL DEFAULT 'Hostel',
            description TEXT,
            status TEXT NOT NULL DEFAULT 'Active',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            created_by TEXT NOT NULL,
            is_deleted INTEGER NOT NULL DEFAULT 0,
            deleted_at TEXT,
            deleted_by TEXT,
            FOREIGN KEY (campus_id) REFERENCES campuses(campus_id)
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS hostels (
            hostel_id TEXT PRIMARY KEY,
            building_id TEXT NOT NULL UNIQUE,
            hostel_name TEXT NOT NULL,
            gender TEXT NOT NULL DEFAULT 'Co-ed',
            capacity INTEGER NOT NULL DEFAULT 100,
            occupied_rooms INTEGER NOT NULL DEFAULT 0,
            warden_id TEXT,
            status TEXT NOT NULL DEFAULT 'Active',
            FOREIGN KEY (building_id) REFERENCES buildings(building_id)
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS blocks (
            block_id TEXT PRIMARY KEY,
            building_id TEXT NOT NULL,
            block_name TEXT NOT NULL,
            block_code TEXT NOT NULL,
            number_of_floors INTEGER NOT NULL DEFAULT 1,
            status TEXT NOT NULL DEFAULT 'Active',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (building_id) REFERENCES buildings(building_id)
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS floors (
            floor_id TEXT PRIMARY KEY,
            block_id TEXT NOT NULL,
            floor_number INTEGER NOT NULL,
            description TEXT,
            status TEXT NOT NULL DEFAULT 'Active',
            FOREIGN KEY (block_id) REFERENCES blocks(block_id)
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS rooms (
            room_id TEXT PRIMARY KEY,
            floor_id TEXT NOT NULL,
            room_number TEXT NOT NULL,
            room_type TEXT NOT NULL DEFAULT 'Hostel Room',
            capacity INTEGER NOT NULL DEFAULT 2,
            occupied INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'Active',
            FOREIGN KEY (floor_id) REFERENCES floors(floor_id)
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS complaint_categories (
            category_id TEXT PRIMARY KEY,
            department_id TEXT NOT NULL,
            category_name TEXT NOT NULL,
            category_description TEXT,
            default_priority TEXT NOT NULL DEFAULT 'Medium',
            default_sla_days INTEGER NOT NULL DEFAULT 3,
            allow_community INTEGER NOT NULL DEFAULT 1,
            status TEXT NOT NULL DEFAULT 'Active',
            FOREIGN KEY (department_id) REFERENCES departments(department_id)
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS coordinator_assignments (
            assignment_id TEXT PRIMARY KEY,
            coordinator_id TEXT NOT NULL,
            department_id TEXT NOT NULL,
            location_id TEXT NOT NULL,
            assigned_at TEXT NOT NULL,
            assigned_by TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Active'
        )
        """)

    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_buildings_campus ON buildings(campus_id)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_blocks_building ON blocks(building_id)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_floors_block ON floors(block_id)"
    )
    connection.execute("CREATE INDEX IF NOT EXISTS idx_rooms_floor ON rooms(floor_id)")
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_cat_dept ON complaint_categories(department_id)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_coord_assign ON coordinator_assignments(department_id, location_id)"
    )
    connection.execute("""
        CREATE TABLE IF NOT EXISTS employee_work_memberships (
            membership_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            department_id TEXT NOT NULL,
            location_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            created_by TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
            FOREIGN KEY (department_id) REFERENCES departments(department_id) ON DELETE CASCADE,
            FOREIGN KEY (location_id) REFERENCES locations(location_id) ON DELETE CASCADE,
            UNIQUE (user_id, department_id, location_id)
        )
    """)
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_ewm_user ON employee_work_memberships(user_id)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_ewm_dept_loc ON employee_work_memberships(department_id, location_id)"
    )

    connection.execute("""
        CREATE TABLE IF NOT EXISTS affected_students (
            complaint_id TEXT NOT NULL,
            student_id TEXT NOT NULL,
            PRIMARY KEY (complaint_id, student_id),
            FOREIGN KEY (complaint_id) REFERENCES complaints(complaint_id),
            FOREIGN KEY (student_id) REFERENCES users(user_id)
        )
        """)

    # Compatibility columns for the original directory schema.
    for table_name, col_def in [
        ("campuses", "campus_code TEXT"),
        ("campuses", "description TEXT"),
        ("campuses", "city TEXT"),
        ("campuses", "state TEXT"),
        ("campuses", "country TEXT"),
        ("campuses", "postal_code TEXT"),
        ("campuses", "contact_phone TEXT"),
        ("campuses", "updated_at TEXT"),
        ("campuses", "created_by TEXT DEFAULT 'system'"),
        ("campuses", "is_deleted INTEGER NOT NULL DEFAULT 0"),
        ("campuses", "deleted_at TEXT"),
        ("campuses", "deleted_by TEXT"),
        ("buildings", "building_type TEXT NOT NULL DEFAULT 'Hostel'"),
        ("buildings", "description TEXT"),
        ("buildings", "created_at TEXT"),
        ("buildings", "updated_at TEXT"),
        ("buildings", "created_by TEXT DEFAULT 'system'"),
        ("buildings", "is_deleted INTEGER NOT NULL DEFAULT 0"),
        ("buildings", "deleted_at TEXT"),
        ("buildings", "deleted_by TEXT"),
    ]:
        try:
            connection.execute(f"ALTER TABLE {table_name} ADD COLUMN {col_def}")
        except sqlite3.OperationalError:
            pass
    # Column migrations for departments table
    for col_def in [
        ("department_code", "TEXT"),
        ("description", "TEXT"),
        ("head_of_department", "TEXT"),
        ("contact_email", "TEXT"),
        ("status", "TEXT DEFAULT 'Active'"),
    ]:
        try:
            connection.execute(
                f"ALTER TABLE departments ADD COLUMN {col_def[0]} {col_def[1]}"
            )
        except sqlite3.OperationalError:
            pass

    # Automated Migrations for existing databases
    for col_def in [
        ("phone_number", "TEXT"),
        ("status", "TEXT DEFAULT 'Active'"),
        ("profile_photo", "TEXT"),
        ("updated_at", "TEXT"),
        ("last_login", "TEXT"),
        ("last_logout", "TEXT"),
        ("created_by", "TEXT DEFAULT 'system'"),
        ("is_deleted", "INTEGER DEFAULT 0"),
        ("deleted_at", "TEXT"),
        ("deleted_by", "TEXT"),
        ("deactivated_by_user_id", "TEXT"),
        ("deactivated_by_role", "TEXT"),
        ("deactivated_at", "TEXT"),
    ]:
        try:
            connection.execute(
                f"ALTER TABLE users ADD COLUMN {col_def[0]} {col_def[1]}"
            )
        except sqlite3.OperationalError:
            pass

    try:
        connection.execute(
            "ALTER TABLE departments ADD COLUMN active INTEGER NOT NULL DEFAULT 1"
        )
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute(
            "ALTER TABLE departments ADD COLUMN archived INTEGER NOT NULL DEFAULT 0"
        )
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute("ALTER TABLE departments ADD COLUMN location_id TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute(
            "ALTER TABLE locations ADD COLUMN active INTEGER NOT NULL DEFAULT 1"
        )
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute(
            "ALTER TABLE locations ADD COLUMN archived INTEGER NOT NULL DEFAULT 0"
        )
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute(
            "ALTER TABLE complaints ADD COLUMN archived INTEGER NOT NULL DEFAULT 0"
        )
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute(
            "ALTER TABLE complaints ADD COLUMN priority TEXT NOT NULL DEFAULT 'Medium'"
        )
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute("ALTER TABLE complaints ADD COLUMN category TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute(
            "ALTER TABLE complaints ADD COLUMN visibility_type TEXT NOT NULL DEFAULT 'Private'"
        )
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute("ALTER TABLE complaints ADD COLUMN attachment_url TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute("ALTER TABLE complaints ADD COLUMN title TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute(
            "ALTER TABLE complaints ADD COLUMN is_deleted INTEGER NOT NULL DEFAULT 0"
        )
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute("ALTER TABLE complaints ADD COLUMN deleted_at TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute("ALTER TABLE complaints ADD COLUMN deleted_by TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute("ALTER TABLE dashboard_widgets ADD COLUMN widget_name TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute(
            "ALTER TABLE dashboard_widgets ADD COLUMN configuration_json TEXT"
        )
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute("ALTER TABLE dashboard_widgets ADD COLUMN created_by TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute("ALTER TABLE configuration_history ADD COLUMN reason TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute(
            "ALTER TABLE configuration_history ADD COLUMN change_reason TEXT"
        )
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute("ALTER TABLE maintenance_windows ADD COLUMN window_id TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute(
            "ALTER TABLE maintenance_windows ADD COLUMN scheduled_start TEXT"
        )
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute(
            "ALTER TABLE maintenance_windows ADD COLUMN scheduled_end TEXT"
        )
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute(
            "ALTER TABLE maintenance_windows ADD COLUMN affected_modules TEXT DEFAULT 'All System Modules'"
        )
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute(
            "ALTER TABLE comments ADD COLUMN is_internal INTEGER NOT NULL DEFAULT 0"
        )
    except sqlite3.OperationalError:
        pass
    try:
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_complaints_team ON complaints(team_id)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_complaints_deleted ON complaints(is_deleted)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_complaints_loc_dept ON complaints(location_id, department_id)"
        )
    except sqlite3.OperationalError:
        pass
