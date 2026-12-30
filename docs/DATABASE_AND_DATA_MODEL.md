# CampusPulse database

The main tables, what they hold, and how data is kept or deleted. Checked against both SQLite and PostgreSQL 16.

---

## 1. Which database

CampusPulse runs on PostgreSQL or SQLite. One setting decides which:

- `DATABASE_URL=postgresql://...` is set: PostgreSQL. Each college gets its own schema (`campus_pulse`, `platform`, `institutes__<id>`).
- `DATABASE_URL` is not set: SQLite files. The main one is `Backend/storage/campus_pulse.db`, plus one file per college.

All queries go through `Backend/storage/db_engine.py`. On SQLite it hands back a normal connection. On PostgreSQL it hands back a connection that takes the same SQLite-style queries and converts them (for example `?` to `%s`, and `INSERT OR IGNORE` to `ON CONFLICT DO NOTHING`). So the rest of the code doesn't need to know which database is running.

The code creates about 90 tables (core, features, colleges and migrations). This page covers the main ones. About 135 unused tables from early drafts were removed.

```mermaid
erDiagram
    users ||--o{ user_sessions : "has active"
    users ||--o| student_profiles : "profile of"
    users ||--o| staff_profiles : "profile of"
    users ||--o{ complaints : "reported by"
    users ||--o{ complaints : "assigned to"
    users ||--o{ coordinator_assignments : "assigned as"
    users ||--o{ notifications : "receives"
    users ||--o{ audit_logs : "performed by"
    
    locations ||--o{ complaints : "located at"
    locations ||--o{ coordinator_assignments : "scoped to"
    locations ||--o{ staff_profiles : "managed by"
    
    departments ||--o{ complaints : "routed to"
    departments ||--o{ coordinator_assignments : "scoped to"
    
    complaints ||--o{ comments : "has discussion"
    complaints ||--o{ attachments : "has evidence"
    complaints ||--o{ affected_students : "upvoted by"
    
    announcements ||--o{ announcement_reads : "read by"
    announcements ||--o{ announcement_acknowledgements : "acknowledged by"
    announcements ||--o{ announcement_targets : "targeted to"
```

---

### SQLite settings

Every SQLite connection turns on these settings:

```sql
PRAGMA journal_mode = WAL;          -- Write-Ahead Logging for concurrent reader execution
PRAGMA foreign_keys = ON;           -- Enforces relational integrity and CASCADE constraints
PRAGMA synchronous = NORMAL;        -- Balances durability with disk write latency
PRAGMA busy_timeout = 5000;         -- 5-second retry timeout for busy lock acquisition
```

### Saving changes
- `with self._connect() as conn:` saves the changes if the block works, and undoes them if it fails. This is the same on both databases.
- On PostgreSQL, foreign keys are checked at the end of a save, so a bulk save can briefly break a link and still finish cleanly.
- Rows can be read by column name (`row["email"]`) or by position (`row[0]`) on both databases.

---

## 2. Tables

### 2.1 Table: `users`
Everyone who can log in.

| Column | Type | Nullable | Default | Constraints & Description |
| :--- | :--- | :--- | :--- | :--- |
| `user_id` | TEXT | NO | None | **PRIMARY KEY**. Formats: `USR_ADMIN`, `USR_STUDENT`, `USR_<UUID>` |
| `email` | TEXT | NO | None | **UNIQUE**. Primary login username |
| `password_hash` | TEXT | NO | None | PBKDF2-HMAC-SHA256 hex digest (100,000 iterations) |
| `salt` | TEXT | NO | None | 16-byte random cryptographic hex salt |
| `role` | TEXT | NO | None | Enum: `super_admin`, `administrator`, `app_manager`, `location_in_charge`, `coordinator`, `student` |
| `name` | TEXT | NO | None | Full display name |
| `status` | TEXT | NO | `'Active'` | Enum: `'Active'`, `'Inactive'`, `'Pending'`, `'Suspended'`, `'Archived'` |
| `active` | INTEGER | NO | `1` | Boolean flag (1=Active, 0=Deactivated) |
| `is_deleted` | INTEGER | NO | `0` | Soft-delete flag (0=Active, 1=Soft Deleted) |
| `is_temp_password` | INTEGER | NO | `0` | Requires mandatory password change if 1 |
| `institution_id` | TEXT | YES | `NULL` | Optional institution identifier (single-institution runtime) |
| `phone_number` | TEXT | YES | `NULL` | Contact phone number |
| `created_at` | TEXT | NO | `CURRENT_TIMESTAMP` | ISO 8601 creation timestamp |
| `updated_at` | TEXT | NO | `CURRENT_TIMESTAMP` | Last updated timestamp |

---

### 2.2 Table: `student_profiles`
Extra details for students, including their hostel.

| Column | Type | Nullable | Default | Constraints & Description |
| :--- | :--- | :--- | :--- | :--- |
| `student_id` | TEXT | NO | None | **PRIMARY KEY**, **FOREIGN KEY** → `users(user_id)` ON DELETE CASCADE |
| `roll_number` | TEXT | YES | None | University roll/registration number |
| `program_id` | TEXT | YES | None | Academic program reference (e.g., `BTECH_CSE`) |
| `year_of_study` | INTEGER| YES | None | Academic year (1, 2, 3, 4) |
| `hostel_location_id`| TEXT | YES | None | **FOREIGN KEY** → `locations(location_id)`. Enforces hostel complaint restrictions |
| `room_number` | TEXT | YES | None | Room designation |
| `emergency_contact` | TEXT | YES | None | Parent/guardian phone number |

---

### 2.3 Table: `staff_profiles`
Extra details for staff: admins, managers, wardens and coordinators.

| Column | Type | Nullable | Default | Constraints & Description |
| :--- | :--- | :--- | :--- | :--- |
| `staff_id` | TEXT | NO | None | **PRIMARY KEY**, **FOREIGN KEY** → `users(user_id)` ON DELETE CASCADE |
| `department_id` | TEXT | YES | None | Primary departmental affiliation |
| `location_id` | TEXT | YES | None | Primary location affiliation (Hostel, Mess, etc.) |
| `designation` | TEXT | YES | None | Title (e.g., "Chief Warden", "Senior Coordinator") |
| `office_room` | TEXT | YES | None | Office location |

---

### 2.4 Table: `locations`
Buildings and places on campus.

| Column | Type | Nullable | Default | Constraints & Description |
| :--- | :--- | :--- | :--- | :--- |
| `location_id` | TEXT | NO | None | **PRIMARY KEY**. e.g., `LOC_HOSTEL_1`, `LOC_ACADEMIC_1` |
| `name` | TEXT | NO | None | Human-readable name (e.g., "Hostel 1") |
| `location_type` | TEXT | NO | None | Enum: `Hostel`, `Academic`, `Mess`, `SAC`, `Sports`, `Other` |
| `app_manager_id`| TEXT | YES | None | **FOREIGN KEY** → `users(user_id)`. Designated responsible App Manager |
| `warden_id` | TEXT | YES | None | **FOREIGN KEY** → `users(user_id)`. Designated Location In-Charge |
| `status` | TEXT | NO | `'Active'` | Enum: `'Active'`, `'Inactive'` |
| `created_at` | TEXT | NO | `CURRENT_TIMESTAMP` | Creation timestamp |

---

### 2.5 Table: `departments`
The teams that fix problems (electrical, plumbing and so on).

| Column | Type | Nullable | Default | Constraints & Description |
| :--- | :--- | :--- | :--- | :--- |
| `department_id` | TEXT | NO | None | **PRIMARY KEY**. e.g., `DEPT_PLUMBING`, `DEPT_ELECTRICAL` |
| `name` | TEXT | NO | None | Display name (e.g., "Electrical Works", "Hostel Affairs") |
| `code` | TEXT | YES | None | Department short code |
| `head_of_dept` | TEXT | YES | None | Name or user reference of department head |
| `status` | TEXT | NO | `'Active'` | Enum: `'Active'`, `'Inactive'` |

---

### 2.6 Table: `coordinator_assignments`
Which coordinator looks after which department at which place.

| Column | Type | Nullable | Default | Constraints & Description |
| :--- | :--- | :--- | :--- | :--- |
| `assignment_id` | TEXT | NO | None | **PRIMARY KEY** |
| `coordinator_id`| TEXT | NO | None | **FOREIGN KEY** → `users(user_id)` ON DELETE CASCADE |
| `location_id` | TEXT | NO | None | **FOREIGN KEY** → `locations(location_id)` ON DELETE CASCADE |
| `department_id` | TEXT | NO | None | **FOREIGN KEY** → `departments(department_id)` ON DELETE CASCADE |
| `is_primary` | INTEGER| NO | `1` | 1 if primary responder, 0 if backup |
| `created_at` | TEXT | NO | `CURRENT_TIMESTAMP` | Assignment timestamp |

---

### 2.7 Table: `complaints`
The complaints themselves, from raised to closed.

| Column | Type | Nullable | Default | Constraints & Description |
| :--- | :--- | :--- | :--- | :--- |
| `complaint_id` | TEXT | NO | None | **PRIMARY KEY**. e.g., `CMP-<UUID>` |
| `title` | TEXT | NO | None | Complaint summary title |
| `description` | TEXT | NO | None | Detailed grievance description |
| `category` | TEXT | YES | None | Categorization tag |
| `location_id` | TEXT | NO | None | **FOREIGN KEY** → `locations(location_id)` |
| `department_id` | TEXT | NO | None | **FOREIGN KEY** → `departments(department_id)` |
| `created_by` | TEXT | NO | None | **FOREIGN KEY** → `users(user_id)`. Author student |
| `assigned_to` | TEXT | YES | None | **FOREIGN KEY** → `users(user_id)`. Responsible staff member |
| `status` | TEXT | NO | `'Submitted'`| Enum: `'Submitted'`, `'Assigned'`, `'In Progress'`, `'Resolved'`, `'Waiting for Verification'`, `'Closed'`, `'Closed (Auto Closed)'`, `'Reopened'`, `'Rejected'` |
| `priority` | TEXT | NO | `'Normal'` | Enum: `'Low'`, `'Normal'`, `'High'`, `'Critical'` |
| `sla_deadline` | TEXT | YES | None | ISO 8601 SLA resolution deadline |
| `is_escalated` | INTEGER| NO | `0` | 1 if SLA deadline breached |
| `reopen_count` | INTEGER| NO | `0` | Number of times reopened by student (max 3) |
| `reopen_notes` | TEXT| YES | None | Notes/reason provided when reopening |
| `resolution_notes`| TEXT| YES | None | Remarks entered by resolving coordinator |
| `resolution_proof_url`| TEXT| YES | None | URL / filepath of proof photo |
| `warden_verified_at`| TEXT| YES | None | Timestamp when warden verified High/Critical or spot check |
| `warden_verified_by`| TEXT| YES | None | **FOREIGN KEY** → `users(user_id)`. Verifying warden |
| `warden_decision`| TEXT| YES | None | `'approved'` or `'rejected'` |
| `student_confirmed_at`| TEXT| YES | None | Timestamp when student confirmed resolution |
| `is_spot_check` | INTEGER| NO | `0` | 1 if selected for random spot check (10% of Normal/Low) |
| `resolved_at` | TEXT | YES | None | Timestamp when marked resolved |
| `closed_at` | TEXT | YES | None | Timestamp when student verified or auto-closed |
| `created_at` | TEXT | NO | `CURRENT_TIMESTAMP` | Creation timestamp |
| `updated_at` | TEXT | NO | `CURRENT_TIMESTAMP` | Last updated timestamp |

---

### 2.8 Table: `user_sessions`
Logged-in sessions. Only a hash of each token is stored.

| Column | Type | Nullable | Default | Constraints & Description |
| :--- | :--- | :--- | :--- | :--- |
| `session_token` | TEXT | NO | None | **PRIMARY KEY**. SHA-256 hash of random bearer token |
| `user_id` | TEXT | NO | None | **FOREIGN KEY** → `users(user_id)` ON DELETE CASCADE |
| `created_at` | REAL | NO | None | Epoch timestamp of creation |
| `expires_at` | REAL | NO | None | Epoch timestamp of expiration (sliding or 24-hour) |
| `last_seen` | REAL | NO | None | Epoch timestamp of latest authenticated request |

---

### 2.9 Table: `notifications`
Notifications shown inside the app.

| Column | Type | Nullable | Default | Constraints & Description |
| :--- | :--- | :--- | :--- | :--- |
| `notification_id`| TEXT | NO | None | **PRIMARY KEY** |
| `user_id` | TEXT | NO | None | **FOREIGN KEY** → `users(user_id)` ON DELETE CASCADE |
| `title` | TEXT | NO | None | Notification title |
| `message` | TEXT | NO | None | Detailed message text |
| `reference_type`| TEXT | YES | None | Associated entity type (`Complaint`, `Announcement`) |
| `reference_id` | TEXT | YES | None | Entity primary key (`complaint_id`, etc.) |
| `is_read` | INTEGER| NO | `0` | Read flag (0=Unread, 1=Read) |
| `created_at` | TEXT | NO | `CURRENT_TIMESTAMP` | ISO 8601 timestamp |

---

### 2.10 Table: `announcements`
Notices and emergency messages for the campus.

| Column | Type | Nullable | Default | Constraints & Description |
| :--- | :--- | :--- | :--- | :--- |
| `announcement_id`| TEXT | NO | None | **PRIMARY KEY** |
| `title` | TEXT | NO | None | Broadcast title |
| `content` | TEXT | NO | None | Full circular body text |
| `summary` | TEXT | YES | None | 1-line summary |
| `category` | TEXT | NO | `'General'` | Enum: `Academic`, `Examination`, `Hostel`, `Maintenance`, `Emergency`, `General` |
| `priority` | TEXT | NO | `'Normal'` | Enum: `Normal`, `High`, `Critical` |
| `is_pinned` | INTEGER| NO | `0` | Pinned announcement flag |
| `requires_ack` | INTEGER| NO | `0` | 1 if student must submit mandatory acknowledgement |
| `status` | TEXT | NO | `'Published'`| Enum: `Draft`, `Scheduled`, `Published`, `Archived`, `Cancelled` |
| `created_by` | TEXT | NO | None | **FOREIGN KEY** → `users(user_id)` (Admin, Manager, or Warden) |
| `published_at` | TEXT | YES | None | ISO 8601 publish timestamp |
| `expires_at` | TEXT | YES | None | ISO 8601 expiration timestamp |
| `created_at` | TEXT | NO | `CURRENT_TIMESTAMP` | Creation timestamp |

---

### 2.11 Table: `audit_logs`
A record of important actions. Rows can be added but never changed or deleted.

| Column | Type | Nullable | Default | Constraints & Description |
| :--- | :--- | :--- | :--- | :--- |
| `log_id` | INTEGER| NO | None | **PRIMARY KEY AUTOINCREMENT** |
| `action` | TEXT | NO | None | Audit action (e.g., `USER_DEACTIVATED`, `ROLE_ASSIGNED`) |
| `entity_type` | TEXT | NO | None | Target entity (e.g., `User`, `Location`, `Complaint`) |
| `entity_id` | TEXT | YES | None | Target entity identifier |
| `actor_id` | TEXT | NO | None | Performer user ID (`users.user_id`) |
| `details` | TEXT | YES | None | JSON string of state diff or parameters |
| `ip_address` | TEXT | YES | None | Client IP address |
| `created_at` | TEXT | NO | `CURRENT_TIMESTAMP` | Immutable timestamp |

---

### 2.12 Table: `coordinator_departments`
Lets one coordinator cover more than one department.

| Column | Type | Nullable | Default | Constraints & Description |
| :--- | :--- | :--- | :--- | :--- |
| `coordinator_id` | TEXT | NO | None | **FOREIGN KEY** → `users(user_id)` ON DELETE CASCADE |
| `department_id` | TEXT | NO | None | **FOREIGN KEY** → `departments(department_id)` ON DELETE CASCADE |
| `created_at` | TEXT | NO | `CURRENT_TIMESTAMP` | Assignment timestamp |

*Primary Key:* `(coordinator_id, department_id)`

---

### 2.13 Table: `coordinator_locations`
Lets one coordinator cover more than one place.

| Column | Type | Nullable | Default | Constraints & Description |
| :--- | :--- | :--- | :--- | :--- |
| `coordinator_id` | TEXT | NO | None | **FOREIGN KEY** → `users(user_id)` ON DELETE CASCADE |
| `location_id` | TEXT | NO | None | **FOREIGN KEY** → `locations(location_id)` ON DELETE CASCADE |
| `created_at` | TEXT | NO | `CURRENT_TIMESTAMP` | Assignment timestamp |

*Primary Key:* `(coordinator_id, location_id)`

---

### 2.14 Table: `push_subscriptions`
Browser push notification sign-ups.

| Column | Type | Nullable | Default | Constraints & Description |
| :--- | :--- | :--- | :--- | :--- |
| `subscription_id` | TEXT | NO | None | **PRIMARY KEY** (`sub_<UUID>`) |
| `user_id` | TEXT | NO | None | **FOREIGN KEY** → `users(user_id)` ON DELETE CASCADE |
| `endpoint` | TEXT | NO | None | Browser push service subscription URL |
| `p256dh` | TEXT | NO | None | Client public key (Base64url) |
| `auth` | TEXT | NO | None | Client auth secret (Base64url) |
| `user_agent` | TEXT | YES | `NULL` | Browser client user-agent string |
| `created_at` | TEXT | NO | `CURRENT_TIMESTAMP` | Registration timestamp |

---

### 2.15 Table: `scheduler_lock`
Makes sure only one server runs the scheduled jobs at a time.

| Column | Type | Nullable | Default | Constraints & Description |
| :--- | :--- | :--- | :--- | :--- |
| `lock_name` | TEXT | NO | None | **PRIMARY KEY** (e.g. `scheduler_lease`) |
| `locked_by` | TEXT | NO | None | Identifier of process/worker holding lease |
| `locked_at` | TEXT | NO | None | ISO 8601 acquisition timestamp |
| `expires_at`| TEXT | NO | None | ISO 8601 lease expiration timestamp |

---

### 2.16 Table: `safety_reports` & `safety_report_identity`
Safety reports from students. The reporter's name is stored separately and shown only when allowed.

**`safety_reports`:**
| Column | Type | Nullable | Default | Constraints & Description |
| :--- | :--- | :--- | :--- | :--- |
| `report_id` | TEXT | NO | None | **PRIMARY KEY** (`SR_<UUID>`) |
| `case_code` | TEXT | NO | None | **UNIQUE** Confidential tracking code (`SAFE-XXXX`) |
| `title` | TEXT | NO | None | Case subject |
| `description`| TEXT | NO | None | Confidential case narrative |
| `status` | TEXT | NO | `'open'` | Enum: `open`, `in_review`, `closed` |
| `outcome` | TEXT | YES | `NULL` | Enum: `action_taken`, `could_not_confirm`, `not_a_safety_issue`, `false_misuse` |
| `created_at` | TEXT | NO | `CURRENT_TIMESTAMP` | ISO 8601 submission timestamp |

**`safety_report_identity`:**
| Column | Type | Nullable | Default | Constraints & Description |
| :--- | :--- | :--- | :--- | :--- |
| `report_id` | TEXT | NO | None | **PRIMARY KEY**, **FOREIGN KEY** → `safety_reports(report_id)` ON DELETE CASCADE |
| `reporter_user_id`| TEXT| NO | None | **FOREIGN KEY** → `users(user_id)` |
| `revealed` | INTEGER| NO | `0` | 1 if unsealed by Administrator |
| `revealed_at` | TEXT | YES | `NULL` | Timestamp of disclosure |
| `revealed_by` | TEXT | YES | `NULL` | Admin user ID who unsealed record |
| `reveal_reason`| TEXT | YES | `NULL` | Mandatory written justification for abuse investigation |
| `created_at` | TEXT | NO | `CURRENT_TIMESTAMP` | Sealed mapping creation timestamp |


---

## 3. Keeping and deleting data

1. **What gets deleted:**
   - **Users** are only marked as deleted (`is_deleted = 1`, `active = 0`). Users who have complaints, comments or audit history are never really removed.
   - **Complaints** end as `Closed` or `Rejected`, and are kept for reports.
   - **Sessions** are deleted at logout, or by a scheduled job when they expire.
   - **Notifications** are marked read or cleared by each user.
2. **Linked data:**
   - Deleting a user also deletes their profile and sessions.
   - A place or department that still has complaints can't be deleted.
3. **Backups:**
   - A backup is always a single SQLite file in `Backend/storage/backups/`, even when the app runs on PostgreSQL.
   - Backups are taken while the app keeps running.
