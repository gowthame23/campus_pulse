

def create_feature_tables(connection):
    connection.execute("""
        CREATE TABLE IF NOT EXISTS announcements (
            announcement_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            summary TEXT,
            content TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT 'General',
            priority TEXT NOT NULL DEFAULT 'Normal',
            created_by TEXT NOT NULL,
            published_by TEXT,
            status TEXT NOT NULL DEFAULT 'Draft',
            visibility TEXT NOT NULL DEFAULT 'Public',
            requires_acknowledgement INTEGER NOT NULL DEFAULT 0,
            publish_at TEXT,
            expire_at TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            is_deleted INTEGER NOT NULL DEFAULT 0,
            deleted_at TEXT,
            deleted_by TEXT
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS announcement_targets (
            target_id TEXT PRIMARY KEY,
            announcement_id TEXT NOT NULL,
            target_type TEXT NOT NULL,
            target_value TEXT NOT NULL,
            FOREIGN KEY (announcement_id) REFERENCES announcements(announcement_id)
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS announcement_attachments (
            attachment_id TEXT PRIMARY KEY,
            announcement_id TEXT NOT NULL,
            file_name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_size INTEGER NOT NULL,
            file_type TEXT NOT NULL,
            uploaded_by TEXT NOT NULL,
            uploaded_at TEXT NOT NULL,
            FOREIGN KEY (announcement_id) REFERENCES announcements(announcement_id)
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS announcement_reads (
            read_id TEXT PRIMARY KEY,
            announcement_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            read_at TEXT NOT NULL,
            device TEXT,
            ip_address TEXT,
            UNIQUE (announcement_id, user_id)
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS announcement_acknowledgements (
            ack_id TEXT PRIMARY KEY,
            announcement_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            acknowledged_at TEXT NOT NULL,
            remarks TEXT,
            UNIQUE (announcement_id, user_id)
        )
        """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS feedback_templates (
            template_id TEXT PRIMARY KEY,
            feedback_type TEXT NOT NULL,
            title TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS feedback_questions (
            question_id TEXT PRIMARY KEY,
            template_id TEXT NOT NULL,
            question TEXT NOT NULL,
            question_type TEXT NOT NULL DEFAULT 'Rating',
            required INTEGER NOT NULL DEFAULT 1,
            display_order INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (template_id) REFERENCES feedback_templates(template_id)
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            feedback_id TEXT PRIMARY KEY,
            feedback_type TEXT NOT NULL DEFAULT 'Complaint',
            reference_id TEXT NOT NULL,
            submitted_by TEXT NOT NULL,
            assigned_to TEXT,
            rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
            title TEXT,
            comments TEXT,
            anonymous INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'Pending Review',
            submitted_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            is_deleted INTEGER NOT NULL DEFAULT 0
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS feedback_answers (
            answer_id TEXT PRIMARY KEY,
            feedback_id TEXT NOT NULL,
            question_id TEXT NOT NULL,
            answer_value TEXT NOT NULL,
            FOREIGN KEY (feedback_id) REFERENCES feedback(feedback_id),
            FOREIGN KEY (question_id) REFERENCES feedback_questions(question_id)
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS feedback_responses (
            response_id TEXT PRIMARY KEY,
            feedback_id TEXT NOT NULL,
            responded_by TEXT NOT NULL,
            response TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (feedback_id) REFERENCES feedback(feedback_id)
        )
        """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS report_templates (
            template_id TEXT PRIMARY KEY,
            template_name TEXT NOT NULL,
            report_type TEXT NOT NULL,
            description TEXT,
            default_filters TEXT,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            report_id TEXT PRIMARY KEY,
            report_name TEXT NOT NULL,
            report_type TEXT NOT NULL DEFAULT 'Complaint',
            generated_by TEXT NOT NULL,
            file_name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_format TEXT NOT NULL DEFAULT 'CSV',
            status TEXT NOT NULL DEFAULT 'Completed',
            filters_json TEXT,
            generated_at TEXT NOT NULL,
            expires_at TEXT,
            download_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            is_deleted INTEGER NOT NULL DEFAULT 0
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS scheduled_reports (
            schedule_id TEXT PRIMARY KEY,
            template_id TEXT NOT NULL,
            created_by TEXT NOT NULL,
            frequency TEXT NOT NULL DEFAULT 'Weekly',
            day_of_week TEXT,
            day_of_month INTEGER,
            time TEXT DEFAULT '09:00',
            email_enabled INTEGER NOT NULL DEFAULT 0,
            email_recipients TEXT,
            next_run TEXT,
            last_run TEXT,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            FOREIGN KEY (template_id) REFERENCES report_templates(template_id)
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS report_downloads (
            download_id TEXT PRIMARY KEY,
            report_id TEXT NOT NULL,
            downloaded_by TEXT NOT NULL,
            downloaded_at TEXT NOT NULL,
            ip_address TEXT,
            device TEXT,
            FOREIGN KEY (report_id) REFERENCES reports(report_id)
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            document_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT 'Circular',
            description TEXT,
            file_name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_size INTEGER NOT NULL DEFAULT 0,
            mime_type TEXT NOT NULL DEFAULT 'application/pdf',
            uploaded_by TEXT NOT NULL,
            visibility TEXT NOT NULL DEFAULT 'Public',
            version INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            is_deleted INTEGER NOT NULL DEFAULT 0
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS document_versions (
            version_id TEXT PRIMARY KEY,
            document_id TEXT NOT NULL,
            version INTEGER NOT NULL,
            file_path TEXT NOT NULL,
            uploaded_by TEXT NOT NULL,
            uploaded_at TEXT NOT NULL,
            change_notes TEXT,
            FOREIGN KEY (document_id) REFERENCES documents(document_id)
        )
        """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS search_index (
            index_id TEXT PRIMARY KEY,
            entity_type TEXT NOT NULL,
            entity_id TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            keywords TEXT,
            location_id TEXT,
            department_id TEXT,
            owner_id TEXT,
            visibility TEXT NOT NULL DEFAULT 'Public',
            last_indexed TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE(entity_type, entity_id)
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS search_history (
            history_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            search_query TEXT NOT NULL,
            filters_json TEXT,
            result_count INTEGER NOT NULL DEFAULT 0,
            searched_at TEXT NOT NULL
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS saved_searches (
            saved_search_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            search_name TEXT NOT NULL,
            query TEXT NOT NULL,
            filters_json TEXT,
            created_at TEXT NOT NULL,
            UNIQUE(user_id, search_name)
        )
        """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS backups (
            backup_id TEXT PRIMARY KEY,
            backup_name TEXT NOT NULL UNIQUE,
            backup_type TEXT NOT NULL DEFAULT 'Full',
            status TEXT NOT NULL DEFAULT 'Completed',
            storage_location TEXT NOT NULL DEFAULT 'Local',
            file_name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_size INTEGER NOT NULL DEFAULT 0,
            checksum TEXT,
            encrypted INTEGER NOT NULL DEFAULT 0,
            compression_enabled INTEGER NOT NULL DEFAULT 1,
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL,
            completed_at TEXT,
            expires_at TEXT,
            remarks TEXT,
            is_deleted INTEGER NOT NULL DEFAULT 0
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS backup_schedules (
            schedule_id TEXT PRIMARY KEY,
            backup_type TEXT NOT NULL DEFAULT 'Full',
            frequency TEXT NOT NULL DEFAULT 'Daily',
            cron_expression TEXT,
            retention_days INTEGER NOT NULL DEFAULT 30,
            compression_enabled INTEGER NOT NULL DEFAULT 1,
            encryption_enabled INTEGER NOT NULL DEFAULT 0,
            storage_provider TEXT NOT NULL DEFAULT 'Local',
            enabled INTEGER NOT NULL DEFAULT 1,
            next_run TEXT,
            last_run TEXT,
            created_at TEXT NOT NULL
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS backup_files (
            backup_file_id TEXT PRIMARY KEY,
            backup_id TEXT NOT NULL,
            file_type TEXT NOT NULL DEFAULT 'Database',
            file_path TEXT NOT NULL,
            original_path TEXT NOT NULL,
            size INTEGER NOT NULL DEFAULT 0,
            checksum TEXT,
            FOREIGN KEY (backup_id) REFERENCES backups(backup_id)
        )
        """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS restore_history (
            restore_id TEXT PRIMARY KEY,
            backup_id TEXT NOT NULL,
            restored_by TEXT NOT NULL,
            restore_type TEXT NOT NULL DEFAULT 'Full',
            started_at TEXT NOT NULL,
            completed_at TEXT,
            status TEXT NOT NULL DEFAULT 'Completed',
            remarks TEXT,
            FOREIGN KEY (backup_id) REFERENCES backups(backup_id)
        )
        """)

    # Backups Indexes
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_bkp_type ON backups(backup_type)"
    )
    connection.execute("CREATE INDEX IF NOT EXISTS idx_bkp_status ON backups(status)")
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_rst_bkp ON restore_history(backup_id)"
    )

    # Search Index Indexes
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_src_type ON search_index(entity_type)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_src_entity ON search_index(entity_id)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_src_title ON search_index(title)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_src_vis ON search_index(visibility)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_src_hist_user ON search_history(user_id)"
    )

    # Reports Indexes
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_rpt_type ON reports(report_type)"
    )
    connection.execute("CREATE INDEX IF NOT EXISTS idx_rpt_status ON reports(status)")
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_rpt_gen ON reports(generated_by)"
    )
    connection.execute("CREATE INDEX IF NOT EXISTS idx_doc_cat ON documents(category)")
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_doc_vis ON documents(visibility)"
    )

    # Feedback Indexes
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_fb_type ON feedback(feedback_type)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_fb_ref ON feedback(reference_id)"
    )
    connection.execute("CREATE INDEX IF NOT EXISTS idx_fb_rating ON feedback(rating)")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_fb_status ON feedback(status)")
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_fb_sub ON feedback(submitted_by)"
    )

    # Announcements Indexes
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_ann_status ON announcements(status)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_ann_priority ON announcements(priority)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_ann_cat ON announcements(category)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_ann_targets ON announcement_targets(announcement_id)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_ann_reads ON announcement_reads(announcement_id, user_id)"
    )

    # Lost and Found Indexes
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_lf_type ON lost_found_items(report_type)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_lf_status ON lost_found_items(status)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_lf_cat ON lost_found_items(category)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_lf_serial ON lost_found_items(serial_number)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_lf_claims_item ON ownership_claims(item_id)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_lf_claims_user ON ownership_claims(claimed_by)"
    )

    # Add database indexes for fast query execution
    connection.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_users_role ON users(role)")
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_users_dept ON users(department_id)"
    )
    connection.execute("CREATE INDEX IF NOT EXISTS idx_users_loc ON users(location_id)")
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_complaints_created_by ON complaints(created_by)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_complaints_dept ON complaints(department_id)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_complaints_loc ON complaints(location_id)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_complaints_status ON complaints(status)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_complaints_assigned ON complaints(assigned_to)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_comments_complaint ON comments(complaint_id)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_highlights_location ON highlights(target_location)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_attachments_complaint ON attachments(complaint_id)"
    )
