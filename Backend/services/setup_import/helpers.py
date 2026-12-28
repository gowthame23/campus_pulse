import re
import secrets
from typing import Optional


def normalize_phone(phone: Optional[str]) -> Optional[str]:
    """Normalize phone numbers consistently across CampusPulse.
    Strips spaces, hyphens, parentheses, dots and +91/91 country prefix.
    Stores 10-15 digits.
    """
    if not phone:
        return None
    raw = str(phone).strip()
    # Strip spaces, hyphens, brackets, dots
    cleaned = re.sub(r"[\s\-\(\)\.]", "", raw)
    if cleaned.startswith("+91") and len(cleaned) == 13:
        cleaned = cleaned[3:]
    elif cleaned.startswith("91") and len(cleaned) == 12:
        cleaned = cleaned[2:]
    elif cleaned.startswith("+"):
        cleaned = cleaned[1:]
    return cleaned if cleaned else None


def generate_worker_temp_password() -> str:
    """Generate temporary password in format CP-<4 digits> (e.g. CP-4821)"""
    return f"CP-{secrets.randbelow(9000) + 1000}"
