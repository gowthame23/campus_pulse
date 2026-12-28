import sqlite3


def create_core_tables(connection):
    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            first_login INTEGER NOT NULL,
            active INTEGER NOT NULL,
            department_id TEXT,
            location_id TEXT,
            created_at TEXT NOT NULL
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS departments (
            department_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            sla_days INTEGER NOT NULL,
            complaint_types TEXT NOT NULL,
            coordinator_id TEXT,
            coordinator_2_id TEXT,
            active INTEGER NOT NULL DEFAULT 1,
            archived INTEGER NOT NULL DEFAULT 0,
            location_id TEXT
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS location_types (
            type_id TEXT PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            description TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS locations (
            location_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            location_type TEXT,
            in_charge_id TEXT,
            coordinator_id TEXT,
            app_manager_id TEXT,
            active INTEGER NOT NULL DEFAULT 1,
            archived INTEGER NOT NULL DEFAULT 0
        )
        """)
    try:
        connection.execute("ALTER TABLE locations ADD COLUMN location_type TEXT")
    except Exception:
        pass
    try:
        connection.execute("ALTER TABLE locations ADD COLUMN coordinator_id TEXT")
    except Exception:
        pass
    try:
        connection.execute("ALTER TABLE locations ADD COLUMN app_manager_id TEXT")
    except Exception:
        pass
    try:
        connection.execute("ALTER TABLE departments ADD COLUMN coordinator_2_id TEXT")
    except Exception:
        pass

    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_locations_app_mgr ON locations(app_manager_id)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_locations_in_charge ON locations(in_charge_id)"
    )
    connection.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            complaint_id TEXT PRIMARY KEY,
            created_by TEXT NOT NULL,
            creator_role TEXT NOT NULL,
            location_id TEXT NOT NULL,
            department_id TEXT NOT NULL,
            complaint_type TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT NOT NULL,
            assigned_to TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            resolved_at TEXT,
            verification_due_at TEXT,
            reopen_count INTEGER NOT NULL,
            auto_closed INTEGER NOT NULL,
            escalated INTEGER NOT NULL,
            admin_notified INTEGER NOT NULL,
            resolution_notes TEXT NOT NULL,
            verification_reports TEXT NOT NULL,
            history TEXT NOT NULL,
            archived INTEGER NOT NULL DEFAULT 0
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            audit_id TEXT PRIMARY KEY,
            module TEXT NOT NULL DEFAULT 'Complaint',
            entity_type TEXT NOT NULL DEFAULT 'Complaint',
            entity_id TEXT NOT NULL,
            action TEXT NOT NULL,
            performed_by TEXT,
            performed_role TEXT DEFAULT 'System',
            target_user TEXT,
            old_value TEXT,
            new_value TEXT,
            description TEXT,
            ip_address TEXT,
            user_agent TEXT,
            request_method TEXT,
            request_url TEXT,
            request_id TEXT,
            status TEXT NOT NULL DEFAULT 'SUCCESS',
            failure_reason TEXT,
            created_at TEXT NOT NULL,
            log_id TEXT,
            user_id TEXT,
            target_id TEXT,
            details TEXT
        )
        """)
    # Column migrations for existing audit_logs table
    for col_def in [
        ("module", "TEXT DEFAULT 'Complaint'"),
        ("entity_type", "TEXT DEFAULT 'Complaint'"),
        ("entity_id", "TEXT"),
        ("performed_by", "TEXT"),
        ("performed_role", "TEXT DEFAULT 'System'"),
        ("target_user", "TEXT"),
        ("old_value", "TEXT"),
        ("new_value", "TEXT"),
        ("description", "TEXT"),
        ("ip_address", "TEXT"),
        ("user_agent", "TEXT"),
        ("request_method", "TEXT"),
        ("request_url", "TEXT"),
        ("request_id", "TEXT"),
        ("status", "TEXT DEFAULT 'SUCCESS'"),
        ("failure_reason", "TEXT"),
    ]:
        try:
            connection.execute(
                f"ALTER TABLE audit_logs ADD COLUMN {col_def[0]} {col_def[1]}"
            )
        except sqlite3.OperationalError:
            pass
    connection.execute("""
        CREATE TABLE IF NOT EXISTS comments (
            comment_id TEXT PRIMARY KEY,
            complaint_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL,
            is_internal INTEGER NOT NULL DEFAULT 0
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS highlights (
            highlight_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            target_location TEXT,
            priority TEXT NOT NULL,
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL,
            expiry_date TEXT
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS system_settings (
            setting_id TEXT PRIMARY KEY,
            setting_key TEXT UNIQUE NOT NULL,
            setting_value TEXT NOT NULL,
            setting_type TEXT NOT NULL DEFAULT 'String',
            category TEXT NOT NULL DEFAULT 'General',
            description TEXT,
            is_editable INTEGER NOT NULL DEFAULT 1,
            requires_restart INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            updated_by TEXT NOT NULL DEFAULT 'system'
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS setting_audit_logs (
            audit_id TEXT PRIMARY KEY,
            setting_key TEXT NOT NULL,
            old_value TEXT,
            new_value TEXT,
            changed_by TEXT NOT NULL,
            changed_at TEXT NOT NULL,
            ip_address TEXT,
            reason TEXT
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS master_references (
            ref_id TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            code TEXT NOT NULL,
            display_label TEXT NOT NULL,
            sort_order INTEGER DEFAULT 0,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS institutions (
            institution_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            code TEXT NOT NULL UNIQUE,
            status TEXT NOT NULL DEFAULT 'Active',
            admin_name TEXT NOT NULL,
            admin_email TEXT NOT NULL,
            contact_info TEXT,
            application_version TEXT NOT NULL DEFAULT '1.0.0',
            deployment_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            last_health_check TEXT
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS support_tickets (
            issue_id TEXT PRIMARY KEY,
            institution_id TEXT NOT NULL,
            module TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            error_reference TEXT,
            priority TEXT NOT NULL DEFAULT 'Medium',
            status TEXT NOT NULL DEFAULT 'Open',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            resolved_at TEXT,
            resolution_notes TEXT
        )
        """)
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_master_ref_cat ON master_references(category)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_setting_key ON system_settings(setting_key)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_setting_cat ON system_settings(category)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_setting_audit_key ON setting_audit_logs(setting_key)"
    )

    # Column migrations for existing databases
    for col_def in [
        ("setting_key", "TEXT UNIQUE"),
        ("setting_value", "TEXT"),
        ("setting_type", "TEXT DEFAULT 'String'"),
        ("category", "TEXT DEFAULT 'General'"),
        ("description", "TEXT"),
        ("is_editable", "INTEGER DEFAULT 1"),
        ("requires_restart", "INTEGER DEFAULT 0"),
        ("created_at", "TEXT"),
        ("updated_at", "TEXT"),
        ("updated_by", "TEXT DEFAULT 'system'"),
    ]:
        try:
            connection.execute(
                f"ALTER TABLE system_settings ADD COLUMN {col_def[0]} {col_def[1]}"
            )
        except sqlite3.OperationalError:
            pass

    connection.execute("""
        CREATE TABLE IF NOT EXISTS attachments (
            attachment_id TEXT PRIMARY KEY,
            complaint_id TEXT NOT NULL,
            uploaded_by TEXT NOT NULL,
            uploader_role TEXT NOT NULL,
            category TEXT NOT NULL,
            original_filename TEXT NOT NULL,
            stored_filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_size INTEGER NOT NULL,
            uploaded_at TEXT NOT NULL
        )
        """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS lost_found_items (
            item_id TEXT PRIMARY KEY,
            report_type TEXT NOT NULL,
            reported_by TEXT NOT NULL,
            assigned_to TEXT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT 'Other',
            brand TEXT,
            color TEXT,
            serial_number TEXT,
            unique_identifiers TEXT,
            estimated_value REAL DEFAULT 0.0,
            date_lost_found TEXT NOT NULL,
            time_lost_found TEXT,
            campus_id TEXT,
            building_id TEXT,
            block_id TEXT,
            floor_id TEXT,
            room_id TEXT,
            exact_location TEXT,
            current_storage_location TEXT,
            status TEXT NOT NULL DEFAULT 'Reported',
            visibility TEXT NOT NULL DEFAULT 'Public',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            is_deleted INTEGER NOT NULL DEFAULT 0,
            deleted_at TEXT,
            deleted_by TEXT
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS lost_found_images (
            image_id TEXT PRIMARY KEY,
            item_id TEXT NOT NULL,
            uploaded_by TEXT NOT NULL,
            image_type TEXT NOT NULL DEFAULT 'Overview',
            image_url TEXT NOT NULL,
            uploaded_at TEXT NOT NULL,
            FOREIGN KEY (item_id) REFERENCES lost_found_items(item_id)
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS ownership_claims (
            claim_id TEXT PRIMARY KEY,
            item_id TEXT NOT NULL,
            claimed_by TEXT NOT NULL,
            claim_reason TEXT NOT NULL,
            proof_description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending',
            reviewed_by TEXT,
            reviewed_at TEXT,
            decision_notes TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (item_id) REFERENCES lost_found_items(item_id)
        )
        """)
