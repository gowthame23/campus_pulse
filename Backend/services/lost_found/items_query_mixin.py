import base64
import json
import sqlite3
from storage import db_engine

from utils.helper import generate_id

_PHOTO_MAX_BYTES = 5 * 1024 * 1024  # 5 MB, matches the frontend's existing limit
_PHOTO_SIGNATURES = {
    "jpeg": (b"\xff\xd8\xff",),
    "png": (b"\x89PNG",),
    "gif": (b"GIF87a", b"GIF89a"),
    "webp": (b"RIFF",),
}


# Who may see private (non-Public) lost & found items.
LF_ADMIN_ROLES = ("administrator", "admin", "super_admin", "superadmin")
LF_LOCATION_STAFF_ROLES = ("app_manager", "location_in_charge", "warden", "coordinator")


class LostFoundItemsQueryMixin:
    def staff_scope_allows(self, item, role, user_id):
        """Whether the role and location assignment cover this item.

        Deny by default: admins see everything; location staff see items in
        their assigned locations; every other role (student, employee, or an
        unknown role) gets False, so it only sees Public items and its own
        reports (see can_view_item). If the item has no location recorded, or
        auth_service wasn't wired in, location staff keep access because the
        scope can't be narrowed.
        """
        role = (role or "").lower()
        if role in LF_ADMIN_ROLES:
            return True
        if role not in LF_LOCATION_STAFF_ROLES:
            return False
        item_loc = item.get("location_id") or item.get("building_id")
        if not item_loc or not self.auth_service:
            return True
        if role == "app_manager":
            return self.auth_service.is_app_manager_assigned(user_id, item_loc)
        if role in ("location_in_charge", "warden"):
            return self.auth_service.is_warden_assigned(user_id, item_loc)
        if role == "coordinator":
            assignments = (
                self.auth_service.list_coordinator_assignments(coordinator_id=user_id)
                or []
            )
            return any(
                a.get("location_id") in ("ALL", None, item_loc) for a in assignments
            )
        return False

    def can_view_item(self, item, role, user_id):
        """Public items and your own reports are visible to everyone; private
        items only to admins and to location staff assigned to that location."""
        if item.get("visibility") == "Public" or item.get("reported_by") == user_id:
            return True
        return self.staff_scope_allows(item, role, user_id)

    def _connect(self):
        conn = db_engine.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_seeds(self):
        pass

    def _persist_photo(self, raw):
        """Accepts either a plain URL (passed through unchanged) or an inline
        `data:image/...;base64,...` URI from the file picker. Base64 payloads
        are decoded, validated, and written to disk under
        storage/lost_found_photos/ so the DB stores a small served path
        instead of the full image bytes as text."""
        if not raw or not isinstance(raw, str) or not raw.startswith("data:"):
            return raw

        try:
            header, encoded = raw.split(",", 1)
        except ValueError:
            return raw

        if ";base64" not in header:
            return raw

        mime = header[5:].split(";", 1)[0].lower()  # e.g. "image/jpeg"
        ext = mime.split("/", 1)[1] if "/" in mime else ""
        ext = {"jpg": "jpeg"}.get(ext, ext)
        if ext not in _PHOTO_SIGNATURES:
            raise ValueError(
                f"Unsupported photo format '{ext}'. Allowed: JPG, PNG, GIF, WEBP."
            )

        try:
            file_bytes = base64.b64decode(encoded, validate=True)
        except Exception:
            raise ValueError("Photo data is not valid base64 content.")

        if len(file_bytes) > _PHOTO_MAX_BYTES:
            raise ValueError("Photo exceeds the maximum allowed size of 5 MB.")

        if not any(file_bytes.startswith(sig) for sig in _PHOTO_SIGNATURES[ext]):
            raise ValueError(
                f"Photo content does not match a valid {ext.upper()} file."
            )

        storage_dir = self.storage_dir
        stored_filename = f"{generate_id('LFP')}.{'jpg' if ext == 'jpeg' else ext}"
        with open(storage_dir / stored_filename, "wb") as f:
            f.write(file_bytes)

        return f"/static/lost_found_photos/{stored_filename}"

    def list_items(
        self,
        report_type=None,
        category=None,
        status=None,
        building_id=None,
        visibility=None,
        q=None,
        user=None,
        include_deleted=False,
        reported_by=None,
    ):
        query = """
            SELECT l.*, u.name as reported_by_name
            FROM lost_found_items l
            LEFT JOIN users u ON l.reported_by = u.user_id
            WHERE 1=1
        """
        params = []

        if not include_deleted:
            query += " AND (l.is_deleted = 0 OR l.is_deleted IS NULL)"

        if reported_by:
            query += " AND l.reported_by = ?"
            params.append(reported_by)

        # Role Scoping & Soft-hidden moderation filter
        if user:
            role = (user.role or "").lower()
            if role not in ("administrator", "app_manager", "superadmin", "admin"):
                query += (
                    " AND (l.is_hidden = 0 OR l.is_hidden IS NULL OR l.reported_by = ?)"
                )
                params.append(user.user_id)
            if role not in LF_ADMIN_ROLES and role not in LF_LOCATION_STAFF_ROLES:
                # Students, employees and unknown roles: Public items and own reports.
                query += " AND (l.visibility = 'Public' OR l.reported_by = ?)"
                params.append(user.user_id)
        else:
            query += " AND (l.is_hidden = 0 OR l.is_hidden IS NULL)"

        if report_type:
            query += " AND LOWER(l.report_type) = LOWER(?)"
            params.append(report_type)
        if category:
            query += " AND LOWER(l.category) = LOWER(?)"
            params.append(category)
        if status:
            s_lower = status.lower()
            if s_lower == "active":
                query += " AND l.status NOT IN ('Returned', 'Resolved', 'Closed', 'Archived')"
            elif s_lower in ("resolved", "returned"):
                query += " AND l.status IN ('Returned', 'Resolved', 'Closed')"
            else:
                query += " AND l.status = ?"
                params.append(status)
        if building_id:
            query += " AND l.building_id = ?"
            params.append(building_id)
        if visibility:
            query += " AND l.visibility = ?"
            params.append(visibility)

        if q:
            term = f"%{q.strip()}%"
            query += " AND (l.title LIKE ? OR l.description LIKE ? OR l.brand LIKE ? OR l.color LIKE ? OR l.serial_number LIKE ?)"
            params.extend([term, term, term, term, term])

        query += " ORDER BY l.created_at DESC"

        with self._connect() as conn:
            items = [
                self._row_to_dict(r) for r in conn.execute(query, params).fetchall()
            ]
        if user and (user.role or "").lower() in LF_LOCATION_STAFF_ROLES:
            # Location staff: private items only from their assigned locations.
            items = [
                it for it in items if self.can_view_item(it, user.role, user.user_id)
            ]
        return items

    def get_item(self, item_id):
        query = """
            SELECT l.*, u.name as reported_by_name
            FROM lost_found_items l
            LEFT JOIN users u ON l.reported_by = u.user_id
            WHERE l.item_id = ? AND (l.is_deleted = 0 OR l.is_deleted IS NULL)
        """
        with self._connect() as conn:
            row = conn.execute(query, (item_id,)).fetchone()
            return self._row_to_dict(row) if row else None

    def _row_to_dict(self, row):
        if not row:
            return None
        d = dict(row)
        if d.get("unique_identifiers"):
            try:
                d["unique_identifiers"] = json.loads(d["unique_identifiers"])
            except Exception:
                pass
        return d
