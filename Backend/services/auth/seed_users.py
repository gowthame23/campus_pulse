import os


from models.administrator import Administrator

from models.app_manager import AppManager

from models.coordinator import Coordinator


from models.location_in_charge import LocationInCharge

from models.student import Student

from models.user import User


from utils.logger import get_logger

from utils.passwords import (
    generate_temp_password,
    hash_password,
    verify_password,
)


from services.auth.constants import DEMO_ACCOUNTS, is_demo_mode

logger = get_logger(__name__)


def _is_other_college_db(db_path):
    """True for a college added later (storage/institutes/INST_XYZ.db).
    Those colleges get their own admin at onboarding and nothing else."""
    from pathlib import Path

    p = Path(str(db_path))
    stem = p.stem.upper()
    return (
        p.parent.name == "institutes"
        and stem.startswith("INST_")
        and stem != "INST_ABC"
    )


def _lock_copied_demo_users(data):
    """Older versions copied the public demo logins into every new college.
    Any copy still on its public password gets a random one instead."""
    changed = False
    demo_by_id = {d["user_id"]: d for d in DEMO_ACCOUNTS}
    demo_by_id["USR_SUPER_ADMIN"] = {"password": _OLD_PUBLIC_SUPER_ADMIN_PASSWORD}
    for u in data.get("users") or []:
        demo = demo_by_id.get(u.get("user_id"))
        if demo and verify_password(demo["password"], u.get("password") or ""):
            u["password"] = hash_password(generate_temp_password())
            changed = True
    return changed


def seed_default_users(auth_service, data, changed=False):
    if _is_other_college_db(getattr(auth_service, "db_path", "")):
        if "users" not in data or data["users"] is None:
            data["users"] = []
        if _lock_copied_demo_users(data):
            auth_service.repository.save(data)
            for u_dict in data["users"]:
                try:
                    auth_service.save_user(auth_service._user_from_dict(u_dict))
                except Exception:
                    pass
            return True
        if changed:
            auth_service.repository.save(data)
        return changed

    seed_users_spec = [
        {
            "id": "USR_SUPER_ADMIN",
            "class": User,
            "name": "Platform Super Admin",
            "email": os.environ.get("SUPER_ADMIN_EMAIL", "superadmin@campuspulse.edu"),
            "password_env": "SUPER_ADMIN_PASSWORD",
            "default_password": "Superadmin@123",
            "first_login": False,
            "kwargs": {"role": "super_admin"},
        },
        {
            "id": "USR_ADMIN",
            "class": Administrator,
            "name": "Platform Administrator",
            "email": os.environ.get("ADMIN_EMAIL"),
            "password_env": "ADMIN_PASSWORD",
            "default_password": None,
            "first_login": False,
            "kwargs": {},
        },
        {
            "id": "USR_MANAGER",
            "class": AppManager,
            "name": "App Manager 1",
            "email": os.environ.get("MANAGER_EMAIL"),
            "password_env": "MANAGER_PASSWORD",
            "default_password": None,
            "first_login": False,
            "kwargs": {
                "location_id": "LOC_HOSTEL_1",
                "assigned_locations": [
                    "LOC_HOSTEL_1",
                    "LOC_ACADEMIC_1",
                    "LOC_MESS_1",
                    "LOC_SAC_1",
                    "LOC_SPORTS_1",
                ],
            },
        },
        {
            "id": "USR_MANAGER_2",
            "class": AppManager,
            "name": "App Manager 2",
            "email": os.environ.get("MANAGER_2_EMAIL", "appmanager2@campus.edu"),
            "password_env": "MANAGER_2_PASSWORD",
            "default_password": "Manager@123",
            "first_login": False,
            "kwargs": {
                "location_id": "LOC_HOSTEL_2",
                "assigned_locations": [
                    "LOC_HOSTEL_2",
                    "LOC_ACADEMIC_2",
                    "LOC_MESS_2",
                    "LOC_SAC_2",
                    "LOC_SPORTS_2",
                ],
            },
        },
        {
            "id": "USR_COORD_1",
            "class": Coordinator,
            "name": "Coordinator 1",
            "email": "coordinator1@campuspulse.edu",
            "password_env": None,
            "default_password": "Coord@123",
            "first_login": False,
            "kwargs": {},
        },
        {
            "id": "USR_COORD_2",
            "class": Coordinator,
            "name": "Coordinator 2",
            "email": "coordinator2@campuspulse.edu",
            "password_env": None,
            "default_password": "Coord@123",
            "first_login": False,
            "kwargs": {},
        },
        {
            "id": "USR_STUDENT",
            "class": Student,
            "name": "Student 1",
            "email": os.environ.get("STUDENT_EMAIL", "student1@campuspulse.edu"),
            "password_env": "STUDENT_PASSWORD",
            "default_password": "Student@123",
            "first_login": False,
            "kwargs": {"location_id": "LOC_HOSTEL_1"},
        },
        {
            "id": "USR_STUDENT_2",
            "class": Student,
            "name": "Student 2",
            "email": "student2@campus.edu",
            "password_env": None,
            "default_password": "Student@123",
            "first_login": False,
            "kwargs": {"location_id": "LOC_HOSTEL_2"},
        },
        {
            "id": "USR_WARDEN",
            "class": LocationInCharge,
            "name": "Warden 1",
            "email": os.environ.get("WARDEN_EMAIL", "warden1@campuspulse.edu"),
            "password_env": "WARDEN_PASSWORD",
            "default_password": "Warden@123",
            "first_login": False,
            "kwargs": {
                "location_id": "LOC_HOSTEL_1",
                "assigned_locations": [
                    "LOC_HOSTEL_1",
                    "LOC_ACADEMIC_1",
                    "LOC_MESS_1",
                    "LOC_SAC_1",
                    "LOC_SPORTS_1",
                ],
            },
        },
        {
            "id": "USR_WARDEN_2",
            "class": LocationInCharge,
            "name": "Warden 2",
            "email": os.environ.get("WARDEN_2_EMAIL", "warden2@campus.edu"),
            "password_env": "WARDEN_2_PASSWORD",
            "default_password": "Warden@123",
            "first_login": False,
            "kwargs": {
                "location_id": "LOC_HOSTEL_2",
                "assigned_locations": [
                    "LOC_HOSTEL_2",
                    "LOC_ACADEMIC_2",
                    "LOC_MESS_2",
                    "LOC_SAC_2",
                    "LOC_SPORTS_2",
                ],
            },
        },
    ]

    if "users" not in data or data["users"] is None:
        data["users"] = []

    existing_users = data["users"]

    user_by_id = {u["user_id"]: u for u in existing_users if "user_id" in u}

    user_by_email = {
        u["email"].strip().lower(): u for u in existing_users if u.get("email")
    }

    is_production = os.environ.get("ENVIRONMENT", "").lower() == "production"

    # Local/demo convenience: explicitly opt in (e.g. in your local .env, or

    # set by tests/conftest.py) to keep the well-known Admin@123-style demo

    # passwords for a fresh non-production database. Without this flag, a

    # fresh non-production boot that wasn't given an explicit password env

    # var gets a random one instead of a predictable default -- so

    # forgetting ENVIRONMENT=production on a real deployment no longer

    # hands out documented, guessable admin credentials.

    allow_demo_passwords = os.environ.get("ALLOW_DEMO_SEED_PASSWORDS", "").lower() in (
        "1",
        "true",
        "yes",
    )

    demo_mode = is_demo_mode()

    demo_by_id = {d["user_id"]: d for d in DEMO_ACCOUNTS}

    for spec in seed_users_spec:
        if demo_mode and spec["id"] in demo_by_id:
            spec["email"] = demo_by_id[spec["id"]]["email"]

            spec["password"] = demo_by_id[spec["id"]]["password"]

            force_first_login = False

        elif is_production:
            spec["password"] = os.environ.get(f"SEED_{spec['id']}_PASSWORD")
            if not spec["password"]:
                continue
            if spec["id"] in ("USR_ADMIN", "USR_MANAGER"):
                email_var = (
                    "ADMIN_EMAIL" if spec["id"] == "USR_ADMIN" else "MANAGER_EMAIL"
                )
                email_val = os.environ.get(email_var)
                if not email_val:
                    logger.error(
                        f"[SECURITY] Refusing to seed {spec['id']}: required environment variable "
                        f"{email_var} is missing or empty in production. Account will NOT be created (fail closed)."
                    )
                    continue
                spec["email"] = email_val
            force_first_login = False
        elif spec["id"] in ("USR_ADMIN", "USR_MANAGER"):
            email_var = "ADMIN_EMAIL" if spec["id"] == "USR_ADMIN" else "MANAGER_EMAIL"
            pwd_var = (
                "ADMIN_PASSWORD" if spec["id"] == "USR_ADMIN" else "MANAGER_PASSWORD"
            )
            email_val = os.environ.get(email_var)
            pwd_val = os.environ.get(pwd_var)
            if not email_val or not pwd_val:
                logger.error(
                    f"[SECURITY] Refusing to seed {spec['id']}: required environment variables "
                    f"({email_var} and {pwd_var}) are missing or empty. Account will NOT be created (fail closed)."
                )
                continue
            spec["email"] = email_val
            spec["password"] = pwd_val
            force_first_login = False
        else:
            explicit_password = (
                os.environ.get(spec["password_env"])
                if spec.get("password_env")
                else None
            )

            force_first_login = False

            if allow_demo_passwords:
                spec["password"] = explicit_password or spec["default_password"]
            elif explicit_password:
                spec["password"] = explicit_password

            else:
                spec["password"] = generate_temp_password()

                force_first_login = True

                env_note = (
                    f"no {spec['password_env']} set and"
                    if spec.get("password_env")
                    else "no explicit password configured and"
                )

                logger.warning(
                    f"{env_note} ALLOW_DEMO_SEED_PASSWORDS is not enabled -- generated a random "
                    f"first-login password for {spec['id']} ({spec['email']}): {spec['password']}"
                )

        email_lower = spec["email"].strip().lower()

        target_user = user_by_id.get(spec["id"]) or user_by_email.get(email_lower)

        if not target_user:
            user_dict = spec["class"](
                spec["id"],
                spec["name"],
                spec["email"],
                hash_password(spec["password"]),
                first_login=spec["first_login"] or force_first_login,
                status="Active",
                **spec["kwargs"],
            ).to_dict()

            existing_users.append(user_dict)

            user_by_id[spec["id"]] = user_dict

            user_by_email[email_lower] = user_dict

            changed = True

        else:
            if (
                target_user.get("user_id") == spec["id"]
                and target_user.get("email") != spec["email"]
            ):
                target_user["email"] = spec["email"]

                changed = True

            if (
                demo_mode
                and spec["id"] in demo_by_id
                and target_user.get("user_id") == spec["id"]
            ):
                if not verify_password(
                    spec["password"], target_user.get("password") or ""
                ):
                    target_user["password"] = hash_password(spec["password"])

                    changed = True

                if (
                    target_user.get("first_login")
                    or target_user.get("status") != "Active"
                ):
                    target_user["first_login"] = False

                    target_user["status"] = "Active"

                    changed = True

            if target_user.get("name") in (
                "App Manager",
                "Warden",
                "Coordinator",
                "Student",
                "Student User",
            ):
                target_user["name"] = spec["name"]

                changed = True

            if spec["kwargs"].get("assigned_locations") and not target_user.get(
                "assigned_locations"
            ):
                target_user["assigned_locations"] = spec["kwargs"]["assigned_locations"]

                changed = True

            if spec["kwargs"].get("location_id") and not target_user.get("location_id"):
                target_user["location_id"] = spec["kwargs"]["location_id"]

                changed = True

    if _lock_super_admin(user_by_id.get("USR_SUPER_ADMIN"), allow_demo_passwords):
        changed = True
        # Anyone still signed in with the old password is signed out.
        try:
            from api.security import invalidate_user_sessions

            invalidate_user_sessions("USR_SUPER_ADMIN")
        except Exception:
            logger.warning("Could not sign out old super admin sessions.")

    data["users"] = existing_users

    if changed:
        auth_service.repository.save(data)

    # Sync all users to SQLite users table so foreign keys and lookups are consistently satisfied

    for u_dict in existing_users:
        try:
            auth_service.save_user(auth_service._user_from_dict(u_dict))

        except Exception:
            pass
    return changed


# The old public demo password. A super admin still using it (e.g. on a demo
# database made before the super admin left the demo list) is locked.
_OLD_PUBLIC_SUPER_ADMIN_PASSWORD = "Superadmin@123"


def _lock_super_admin(user, allow_demo_passwords):
    """Keep the super admin's password private.

    If SUPER_ADMIN_PASSWORD (or SEED_USR_SUPER_ADMIN_PASSWORD) is set, the
    stored password follows it. Otherwise a password that is still the old
    public one is replaced by a random one, unless local demo passwords are
    allowed. Returns True when the stored user changed.
    """
    if not user:
        return False
    private = os.environ.get("SUPER_ADMIN_PASSWORD") or os.environ.get(
        "SEED_USR_SUPER_ADMIN_PASSWORD"
    )
    stored = user.get("password") or ""
    if private:
        if verify_password(private, stored):
            return False
        user["password"] = hash_password(private)
        user["first_login"] = False
        user["status"] = "Active"
        return True
    if allow_demo_passwords:
        return False
    if verify_password(_OLD_PUBLIC_SUPER_ADMIN_PASSWORD, stored):
        user["password"] = hash_password(generate_temp_password())
        logger.warning(
            "Super admin still had the old public password, so it was locked. "
            "Set SUPER_ADMIN_PASSWORD to sign in as super admin."
        )
        return True
    return False
