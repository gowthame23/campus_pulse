import json


import re


from models.administrator import Administrator

from models.app_manager import AppManager

from models.coordinator import Coordinator


from models.location_in_charge import LocationInCharge

from models.student import Student

from models.user import User


from utils.helper import generate_id, now_string

from utils.logger import get_logger

from utils.passwords import (
    generate_temp_password,
    hash_password,
    validate_password_complexity,
)


logger = get_logger(__name__)


class AuthUserCrudMixin:
    @staticmethod
    def normalize_phone(phone):

        if not phone:
            return None

        cleaned = re.sub(r"[\s\-\(\)\.]", "", str(phone).strip())

        if cleaned.startswith("+91") and len(cleaned) == 13:
            cleaned = cleaned[3:]

        elif cleaned.startswith("91") and len(cleaned) == 12:
            cleaned = cleaned[2:]

        elif cleaned.startswith("+"):
            cleaned = cleaned[1:]

        return cleaned if cleaned else None

    def validate_user_fields(
        self,
        email,
        phone,
        name,
        roll_number=None,
        employee_id=None,
        role=None,
        current_user_id=None,
        is_admin=False,
    ):

        # 1. Full Name Validation

        if not name or not name.strip():
            raise ValueError("Full Name is required.")

        if len(name.strip()) > 100:
            raise ValueError("Full Name cannot exceed 100 characters.")

        # 2. Email Validation

        if not email or not str(email).strip():
            if (role or "").lower() == "employee":
                clean_email = None

            else:
                raise ValueError("Email is required.")

        else:
            clean_email = str(email).strip().lower()

            if not re.match(self.EMAIL_REGEX, clean_email):
                raise ValueError("Invalid email format.")

            existing_email_user = self.get_user_by_email(clean_email)

            if existing_email_user and existing_email_user.user_id != current_user_id:
                raise ValueError("A user with this email address already exists.")

        # 3. Phone Validation

        if phone:
            clean_phone = self.normalize_phone(phone)

            if (
                not clean_phone
                or not clean_phone.isdigit()
                or not (10 <= len(clean_phone) <= 15)
            ):
                raise ValueError(
                    "Phone number must be numeric and between 10 to 15 digits."
                )

            existing_phone_user = self.get_user_by_phone(clean_phone)

            if existing_phone_user and existing_phone_user.user_id != current_user_id:
                raise ValueError("A user with this phone number already exists.")

        elif (role or "").lower() in (
            "employee",
            "coordinator",
            "location_in_charge",
        ) and not email:
            raise ValueError("Phone number is required when email is not provided.")

        # 4. Roll Number Validation (Student)

        if role == Student.ROLE or roll_number:
            if not roll_number or not roll_number.strip():
                raise ValueError("Roll Number is required for students.")

            clean_roll = roll_number.strip()

            existing_roll_user = self.get_user_by_roll_number(clean_roll)

            if existing_roll_user and existing_roll_user.user_id != current_user_id:
                raise ValueError(
                    "Roll Number must be unique. A student with this Roll Number already exists."
                )

            if current_user_id and not is_admin:
                existing_user = self.get_user(current_user_id)

                if (
                    existing_user
                    and existing_user.roll_number
                    and existing_user.roll_number != clean_roll
                ):
                    raise ValueError(
                        "Roll Number is immutable and can only be modified by an Admin."
                    )

        # 5. Employee ID Validation (Staff)

        if (
            role
            in (
                Coordinator.ROLE,
                LocationInCharge.ROLE,
                AppManager.ROLE,
                Administrator.ROLE,
            )
            or employee_id
        ):
            if not employee_id or not employee_id.strip():
                raise ValueError("Employee ID is required for staff members.")

            clean_emp = employee_id.strip()

            existing_emp_user = self.get_user_by_employee_id(clean_emp)

            if existing_emp_user and existing_emp_user.user_id != current_user_id:
                raise ValueError(
                    "Employee ID must be unique. A staff member with this Employee ID already exists."
                )

            if current_user_id and not is_admin:
                existing_user = self.get_user(current_user_id)

                if (
                    existing_user
                    and existing_user.employee_id
                    and existing_user.employee_id != clean_emp
                ):
                    raise ValueError(
                        "Employee ID is immutable and can only be modified by an Admin."
                    )

    def save_user(self, user):

        user_dict = user.to_dict()

        user_id = user.user_id

        conn = self._connect()

        try:
            with conn:
                conn.execute(
                    """

                    INSERT INTO users (

                        user_id, name, email, password, role, phone_number, status, profile_photo,

                        first_login, active, department_id, location_id, created_at, updated_at,

                        last_login, last_logout, created_by, is_deleted, deleted_at, deleted_by,

                        deactivated_by_user_id, deactivated_by_role, deactivated_at,

                        photo_skip_streak, force_next_warden_check, language, safety_blocked_until

                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

                    ON CONFLICT(user_id) DO UPDATE SET

                        name=excluded.name,

                        email=excluded.email,

                        password=excluded.password,

                        role=excluded.role,

                        phone_number=excluded.phone_number,

                        status=excluded.status,

                        profile_photo=excluded.profile_photo,

                        first_login=excluded.first_login,

                        active=excluded.active,

                        department_id=excluded.department_id,

                        location_id=excluded.location_id,

                        updated_at=excluded.updated_at,

                        last_login=excluded.last_login,

                        last_logout=excluded.last_logout,

                        is_deleted=excluded.is_deleted,

                        deleted_at=excluded.deleted_at,

                        deleted_by=excluded.deleted_by,

                        deactivated_by_user_id=excluded.deactivated_by_user_id,

                        deactivated_by_role=excluded.deactivated_by_role,

                        deactivated_at=excluded.deactivated_at,

                        photo_skip_streak=excluded.photo_skip_streak,

                        force_next_warden_check=excluded.force_next_warden_check,

                        language=excluded.language,

                        safety_blocked_until=excluded.safety_blocked_until

                    """,
                    (
                        user_id,
                        user_dict["name"],
                        user_dict["email"],
                        user_dict["password"],
                        user_dict["role"],
                        user_dict.get("phone_number"),
                        user_dict.get("status", "Active"),
                        user_dict.get("profile_photo"),
                        int(user_dict.get("first_login", True)),
                        int(
                            user_dict.get("active", True)
                            and user_dict.get("status") == "Active"
                        ),
                        user_dict.get("department_id"),
                        user_dict.get("location_id"),
                        user_dict.get("created_at") or now_string(),
                        user_dict.get("updated_at") or now_string(),
                        user_dict.get("last_login"),
                        user_dict.get("last_logout"),
                        user_dict.get("created_by", "system"),
                        int(user_dict.get("is_deleted", False)),
                        user_dict.get("deleted_at"),
                        user_dict.get("deleted_by"),
                        user_dict.get("deactivated_by_user_id"),
                        user_dict.get("deactivated_by_role"),
                        user_dict.get("deactivated_at"),
                        int(user_dict.get("photo_skip_streak", 0) or 0),
                        int(user_dict.get("force_next_warden_check", 0) or 0),
                        user_dict.get("language") or "en",
                        user_dict.get("safety_blocked_until"),
                    ),
                )

                if user.role == Student.ROLE or user.roll_number:
                    conn.execute(
                        """

                        INSERT INTO student_profiles (user_id, roll_number, department, program, year, section, hostel, block, room_number)

                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)

                        ON CONFLICT(user_id) DO UPDATE SET

                            roll_number=excluded.roll_number,

                            department=excluded.department,

                            program=excluded.program,

                            year=excluded.year,

                            section=excluded.section,

                            hostel=excluded.hostel,

                            block=excluded.block,

                            room_number=excluded.room_number

                        """,
                        (
                            user_id,
                            user_dict.get("roll_number") or f"ROLL_{user_id}",
                            user_dict.get("department")
                            or user_dict.get("department_id"),
                            user_dict.get("program"),
                            user_dict.get("year"),
                            user_dict.get("section"),
                            user_dict.get("hostel"),
                            user_dict.get("block"),
                            user_dict.get("room_number"),
                        ),
                    )

                if (
                    user.role
                    in (
                        Coordinator.ROLE,
                        LocationInCharge.ROLE,
                        AppManager.ROLE,
                        Administrator.ROLE,
                    )
                    or user.employee_id
                ):
                    conn.execute(
                        """

                        INSERT INTO staff_profiles (user_id, employee_id, designation, department, assigned_locations, assigned_categories)

                        VALUES (?, ?, ?, ?, ?, ?)

                        ON CONFLICT(user_id) DO UPDATE SET

                            employee_id=excluded.employee_id,

                            designation=excluded.designation,

                            department=excluded.department,

                            assigned_locations=excluded.assigned_locations,

                            assigned_categories=excluded.assigned_categories

                        """,
                        (
                            user_id,
                            user_dict.get("employee_id") or f"EMP_{user_id}",
                            user_dict.get("designation"),
                            user_dict.get("staff_department")
                            or user_dict.get("department_id"),
                            json.dumps(user_dict.get("assigned_locations", [])),
                            json.dumps(user_dict.get("assigned_categories", [])),
                        ),
                    )

                conn.commit()

        finally:
            conn.close()

    def create_user(
        self,
        name,
        email,
        password,
        role,
        department_id=None,
        location_id=None,
        creator=None,
        # Student details
        roll_number=None,
        program=None,
        year=None,
        section=None,
        hostel=None,
        block=None,
        room_number=None,
        # Staff details
        employee_id=None,
        designation=None,
        phone_number=None,
    ):

        # 1. Creator Permission Hierarchy Rules

        creator_role = (creator.role if creator else "administrator").lower()

        target_role = (role or "").lower()

        if creator_role not in ("administrator", "app_manager"):
            raise PermissionError(
                "Your role is not authorized to create user accounts."
            )

        # The system must always have exactly one active Administrator.

        # Since one already exists, creating another is always rejected here

        # regardless of creator role.

        if target_role == "administrator":
            raise PermissionError(
                "Cannot create another Admin account. The system "
                "must always have exactly one active Admin."
            )

        # App Managers cannot create other App Manager accounts.

        if creator_role == "app_manager" and target_role == "app_manager":
            raise PermissionError(
                "App Managers cannot create other App Manager accounts."
            )

        if target_role not in (
            "app_manager",
            "coordinator",
            "location_in_charge",
            "student",
            "employee",
        ):
            raise PermissionError(f"Cannot create a user with role '{role}'.")

        # Department & Location Active Checks

        if department_id:
            with self._connect() as conn:
                dept_row = conn.execute(
                    "SELECT active, status FROM departments WHERE department_id = ? OR LOWER(name) = ?",
                    (department_id, department_id.lower()),
                ).fetchone()

                if dept_row and (
                    dict(dept_row).get("active") == 0
                    or dict(dept_row).get("status") == "Inactive"
                ):
                    raise ValueError("Selected department is inactive.")

        if location_id:
            with self._connect() as conn:
                loc_row = conn.execute(
                    "SELECT active FROM locations WHERE location_id = ? OR LOWER(name) = ?",
                    (location_id, location_id.lower()),
                ).fetchone()

                if loc_row and dict(loc_row).get("active") == 0:
                    raise ValueError("Selected location is inactive.")

        # Role-specific assignments checks (Location/department assignment is performed separately after creation)

        pass

        # For workers without email, auto-generate placeholder email and worker temp password

        is_worker_without_email = (role or "").lower() == "employee" and (
            not email
            or not str(email).strip()
            or str(email).strip().endswith("@worker.campuspulse")
        )

        if is_worker_without_email:
            if not phone_number:
                raise ValueError(
                    "Phone number is required for employees without email."
                )

            clean_p = self.normalize_phone(phone_number)

            email = f"{clean_p}@worker.campuspulse"

            if not password or not str(password).strip():
                import secrets

                temp_password = f"CP-{secrets.randbelow(9000) + 1000}"

            else:
                temp_password = str(password).strip()

        else:
            # Temporary password generation & complexity validation

            if password and str(password).strip():
                temp_password = str(password).strip()

                if not validate_password_complexity(temp_password):
                    raise ValueError("Password does not meet complexity requirements.")

            else:
                temp_password = generate_temp_password()

        # Auto-generate employee_id or roll_number if not provided for staff/student roles

        if (
            role
            in (
                Coordinator.ROLE,
                LocationInCharge.ROLE,
                AppManager.ROLE,
                Administrator.ROLE,
            )
            and not employee_id
        ):
            import secrets, string

            for _ in range(50):
                cand = f"EMP{''.join(secrets.choice(string.digits) for _ in range(6))}"

                if not self.get_user_by_employee_id(cand):
                    employee_id = cand

                    break

            if not employee_id:
                employee_id = f"EMP{secrets.token_hex(4).upper()}"

        elif role == Student.ROLE and not roll_number:
            import secrets, string

            roll_number = f"S{''.join(secrets.choice(string.digits) for _ in range(7))}"

        self.validate_user_fields(
            email=email,
            phone=phone_number,
            name=name,
            roll_number=roll_number,
            employee_id=employee_id,
            role=role,
            is_admin=(creator_role == "administrator"),
        )

        user_id = generate_id("USR")

        hashed_pwd = hash_password(temp_password)

        role_classes = {
            Student.ROLE: Student,
            Coordinator.ROLE: Coordinator,
            Administrator.ROLE: Administrator,
            AppManager.ROLE: AppManager,
            LocationInCharge.ROLE: LocationInCharge,
            "employee": Coordinator,
        }

        user_cls = role_classes.get(role, User)

        clean_phone_val = self.normalize_phone(phone_number) if phone_number else None

        user = user_cls(
            user_id=user_id,
            name=name.strip(),
            email=email.strip().lower(),
            password=hashed_pwd,
            role=role,
            phone_number=clean_phone_val,
            status=User.STATUS_ACTIVE,
            first_login=True,
            active=True,
            department_id=department_id,
            location_id=location_id,
            created_at=now_string(),
            created_by=creator.user_id if creator else "system",
            roll_number=roll_number.strip() if roll_number else None,
            student_department=department_id,
            program=program,
            year=year,
            section=section,
            hostel=hostel,
            block=block,
            room_number=room_number,
            employee_id=employee_id.strip() if employee_id else None,
            designation=designation,
            staff_department=department_id,
        )

        user.temporary_password = temp_password

        self.save_user(user)

        self.log_activity(
            user_id,
            "User Created",
            creator.user_id if creator else "system",
            f"Role: {role}",
        )

        return user
