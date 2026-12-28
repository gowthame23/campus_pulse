import os


from utils.logger import get_logger

from utils.passwords import (
    hash_password,
)


_DUMMY_PASSWORD_HASH = hash_password("timing-equalization-only")

logger = get_logger(__name__)


# Public demo accounts. With DEMO_MODE=true these ten users are recreated on
# every start with exactly these emails and passwords (overriding any
# *_EMAIL / *_PASSWORD env vars), and GET /auth/demo-accounts lists them so the
# login page can show them. Never enable DEMO_MODE on a deployment with real data.
DEMO_ACCOUNTS = [
    {
        "user_id": "USR_SUPER_ADMIN",
        "label": "Super Admin",
        "email": "superadmin@campuspulse.edu",
        "password": "Superadmin@123",
    },
    {
        "user_id": "USR_ADMIN",
        "label": "Admin",
        "email": "admin@campuspulse.edu",
        "password": "Admin@123",
    },
    {
        "user_id": "USR_MANAGER",
        "label": "App Manager 1",
        "email": "manager1@campuspulse.edu",
        "password": "Manager@123",
    },
    {
        "user_id": "USR_MANAGER_2",
        "label": "App Manager 2",
        "email": "manager2@campuspulse.edu",
        "password": "Manager@123",
    },
    {
        "user_id": "USR_COORD_1",
        "label": "Coordinator 1",
        "email": "coordinator1@campuspulse.edu",
        "password": "Coord@123",
    },
    {
        "user_id": "USR_COORD_2",
        "label": "Coordinator 2",
        "email": "coordinator2@campuspulse.edu",
        "password": "Coord@123",
    },
    {
        "user_id": "USR_STUDENT",
        "label": "Student 1",
        "email": "student1@campuspulse.edu",
        "password": "Student@123",
    },
    {
        "user_id": "USR_STUDENT_2",
        "label": "Student 2",
        "email": "student2@campuspulse.edu",
        "password": "Student@123",
    },
    {
        "user_id": "USR_WARDEN",
        "label": "Warden 1",
        "email": "warden1@campuspulse.edu",
        "password": "Warden@123",
    },
    {
        "user_id": "USR_WARDEN_2",
        "label": "Warden 2",
        "email": "warden2@campuspulse.edu",
        "password": "Warden@123",
    },
]


def is_demo_mode():
    return os.environ.get("DEMO_MODE", "").strip().lower() in ("1", "true", "yes")
