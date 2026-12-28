from models.department import Department

from models.location import Location


from utils.helper import generate_id, now_string

from utils.logger import get_logger


logger = get_logger(__name__)


class AuthDirectoryMixin:
    def list_academic_programs(self):
        """Returns sorted list of distinct academic programs."""

        with self._connect() as conn:
            rows = conn.execute(
                "SELECT DISTINCT program FROM student_profiles WHERE program IS NOT NULL AND program != ''"
            ).fetchall()

            programs = [r[0] for r in rows if r[0]]

            if not programs:
                programs = ["B.Tech", "M.Tech", "MBA", "MCA", "Ph.D"]

            return sorted(list(set(programs)))

    def log_activity(self, user_id, action, performed_by, remarks=None):

        aid = generate_id("ACT")

        ts = now_string()

        with self._connect() as conn:
            conn.execute(
                """

                INSERT INTO user_activities (activity_id, user_id, action, performed_by, timestamp, remarks)

                VALUES (?, ?, ?, ?, ?, ?)

                """,
                (aid, user_id, action, performed_by, ts, remarks or ""),
            )

    def get_user_activities(self, user_id=None):

        with self._connect() as conn:
            if user_id:
                rows = conn.execute(
                    "SELECT * FROM user_activities WHERE user_id = ? ORDER BY timestamp DESC",
                    (user_id,),
                ).fetchall()

            else:
                rows = conn.execute(
                    "SELECT * FROM user_activities "
                    "WHERE user_id NOT IN (SELECT user_id FROM users WHERE role = 'super_admin') "
                    "ORDER BY timestamp DESC"
                ).fetchall()

            return [dict(r) for r in rows]

    def list_departments(self):

        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM departments ORDER BY name").fetchall()

        return [
            Department.from_dict(self.repository._row_to_department(row))
            for row in rows
        ]

    def list_locations(self):

        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM locations ORDER BY name").fetchall()

        return [
            Location.from_dict(self.repository._row_to_location(row)) for row in rows
        ]

    def list_location_types(self):

        from models.location import LocationType, LOCATION_TYPES

        stored = [
            LocationType.from_dict(item)
            for item in self.repository.load().get("location_types", [])
        ]

        stored_names = {t.name for t in stored}

        for seed_name in LOCATION_TYPES:
            if seed_name not in stored_names:
                stored.append(
                    LocationType(
                        seed_name,
                        type_id=f"LOC_TYPE_{seed_name.upper().replace(' ', '_').replace('/', '_')}",
                    )
                )

        return stored

    def get_location_type(self, type_id_or_name):

        if not type_id_or_name:
            return None

        for lt in self.list_location_types():
            if (
                lt.type_id == type_id_or_name
                or lt.name.lower() == type_id_or_name.lower()
            ):
                return lt

        return None

    def create_location_type(self, name, description=None):

        from models.location import LocationType

        existing = self.get_location_type(name)

        if existing:
            raise ValueError(f"Location type '{name}' already exists.")

        lt = LocationType(name, description=description)

        self.save_location_type(lt)

        return lt

    def save_location_type(self, location_type):

        lts = self.list_location_types()

        for idx, item in enumerate(lts):
            if item.type_id == location_type.type_id or item.name == location_type.name:
                lts[idx] = location_type

                break

        else:
            lts.append(location_type)

        self.repository.save({"location_types": [t.to_dict() for t in lts]})

        with self._connect() as conn:
            conn.execute(
                """

                INSERT INTO location_types (type_id, name, description)

                VALUES (?, ?, ?)

                ON CONFLICT(name) DO UPDATE SET

                    description=excluded.description

                """,
                (location_type.type_id, location_type.name, location_type.description),
            )

    def get_department(self, department_id):

        if not department_id:
            return None

        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM departments WHERE department_id = ? OR LOWER(name) = LOWER(?)",
                (department_id, department_id),
            ).fetchone()

            if row:
                return Department.from_dict(self.repository._row_to_department(row))

        dept_alias = {
            "DEPT_ELECTRICAL": "DEPT_HOSTEL_ELECTRICAL",
            "DEPT_PLUMBING": "DEPT_HOSTEL_PLUMBING",
            "DEPT_HOUSEKEEPING": "DEPT_HOSTEL_HOUSEKEEPING",
            "DEPT_FURNITURE": "DEPT_HOSTEL_FURNITURE",
            "DEPT_NETWORK": "DEPT_HOSTEL_NETWORK",
            "DEPT_FOOD": "DEPT_MESS_FOOD",
            "DEPT_OTHER": "DEPT_OTHER_GENERAL",
            "DEPT_HOSTEL_OTHER": "DEPT_OTHER_GENERAL",
            "OTHER": "DEPT_OTHER_GENERAL",
        }

        alias_target = dept_alias.get(str(department_id).strip().upper())

        if alias_target:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT * FROM departments WHERE department_id = ?",
                    (alias_target,),
                ).fetchone()

                if row:
                    return Department.from_dict(self.repository._row_to_department(row))

        if department_id.strip():
            return Department(department_id, 3, department_id=department_id)

        return None

    def get_location(self, location_id):

        if not location_id:
            return None

        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM locations WHERE location_id = ? OR LOWER(name) = LOWER(?)",
                (location_id, location_id),
            ).fetchone()

            if row:
                return Location.from_dict(self.repository._row_to_location(row))

        loc_alias = {
            "LOC_HOSTEL_A": "LOC_HOSTEL_1",
            "LOC_HOSTEL_B": "LOC_HOSTEL_2",
            "LOC_HOSTEL": "LOC_HOSTEL_1",
            "LOC_ACADEMIC": "LOC_ACADEMIC_1",
            "LOC_MESS": "LOC_MESS_2",
            "LOC_SAC": "LOC_SAC_1",
            "LOC_SPORTS": "LOC_SPORTS_1",
        }

        target_id = loc_alias.get(str(location_id).strip().upper())

        if target_id:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT * FROM locations WHERE location_id = ?",
                    (target_id,),
                ).fetchone()

                if row:
                    return Location.from_dict(self.repository._row_to_location(row))

        return None

    def create_location(
        self,
        name,
        location_type=None,
        public_complaint_access=None,
        complaint_submission_policy=None,
    ):

        location = Location(
            name,
            location_type=location_type,
            public_complaint_access=public_complaint_access,
            complaint_submission_policy=complaint_submission_policy,
        )

        self.save_location(location)

        return location

    def save_location(self, location):

        locs = self.list_locations()

        for idx, item in enumerate(locs):
            if item.location_id == location.location_id:
                locs[idx] = location

                break

        else:
            locs.append(location)

        # Save to storage repo and sync to sqlite locations table

        self.repository.save({"locations": [l.to_dict() for l in locs]})

        policy = (
            getattr(
                location,
                "complaint_submission_policy",
                getattr(location, "public_complaint_access", "everyone"),
            )
            or "everyone"
        )

        with self._connect() as conn:
            conn.execute(
                """

                INSERT INTO locations (location_id, name, location_type, in_charge_id, coordinator_id, app_manager_id, active, archived, parent_id, public_complaint_access, complaint_submission_policy)

                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

                ON CONFLICT(location_id) DO UPDATE SET

                    name=excluded.name,

                    location_type=excluded.location_type,

                    in_charge_id=excluded.in_charge_id,

                    coordinator_id=excluded.coordinator_id,

                    app_manager_id=excluded.app_manager_id,

                    active=excluded.active,

                    archived=excluded.archived,

                    parent_id=excluded.parent_id,

                    public_complaint_access=excluded.public_complaint_access,

                    complaint_submission_policy=excluded.complaint_submission_policy

                """,
                (
                    location.location_id,
                    location.name,
                    location.location_type,
                    location.in_charge_id,
                    location.coordinator_id,
                    getattr(location, "app_manager_id", None),
                    int(location.active),
                    int(getattr(location, "archived", False)),
                    getattr(location, "parent_id", None),
                    policy,
                    policy,
                ),
            )

    def delete_location_data(self, location_id):
        """Remove a location from both JSON storage and SQLite."""

        # Remove from JSON repository

        locs = self.list_locations()

        locs = [l for l in locs if l.location_id != location_id]

        self.repository.save({"locations": [l.to_dict() for l in locs]})

        # Remove from SQLite and cleanup assignments

        with self._connect() as conn:
            conn.execute(
                "UPDATE coordinator_assignments SET status = 'Inactive' WHERE location_id = ?",
                (location_id,),
            )

            conn.execute(
                "DELETE FROM location_departments WHERE location_id = ?", (location_id,)
            )

            conn.execute("DELETE FROM locations WHERE location_id = ?", (location_id,))

            conn.commit()

        # Clear location_id and assigned_locations from any users assigned to this location

        for user in self.list_users():
            changed = False

            if getattr(user, "location_id", None) == location_id:
                user.location_id = None

                changed = True

            if location_id in (getattr(user, "assigned_locations", None) or []):
                user.assigned_locations = [
                    l for l in user.assigned_locations if l != location_id
                ]

                changed = True

            if changed:
                self.save_user(user)

    def create_department(
        self, name, sla_days=1, complaint_types=None, location_id=None, description=None
    ):

        from models.department import Department

        dept = Department(
            name,
            sla_days=sla_days,
            complaint_types=complaint_types or [],
            location_id=location_id,
            description=description,
        )

        self.save_department(dept)

        return dept

    def save_department(self, department):

        depts = self.list_departments()

        for idx, item in enumerate(depts):
            if item.department_id == department.department_id:
                depts[idx] = department

                break

        else:
            depts.append(department)

        self.repository.save({"departments": [d.to_dict() for d in depts]})

    def delete_department_data(self, department_id):
        """Remove a department from JSON storage and clear department_id from assigned users."""

        depts = self.list_departments()

        depts = [d for d in depts if d.department_id != department_id]

        self.repository.save({"departments": [d.to_dict() for d in depts]})

        with self._connect() as conn:
            conn.execute(
                "DELETE FROM location_departments WHERE department_id = ?",
                (department_id,),
            )

            conn.commit()

        # Clear department_id from any users assigned to this department

        for user in self.list_users():
            if getattr(user, "department_id", None) == department_id:
                user.department_id = None

                self.save_user(user)
