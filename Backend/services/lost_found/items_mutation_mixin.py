import json
from datetime import datetime

from utils.helper import generate_id, now_string

from .items_query_mixin import LF_ADMIN_ROLES


class LostFoundItemsMutationMixin:
    def create_item(
        self,
        report_type,
        reported_by,
        title,
        description,
        category="Other",
        brand="",
        color="",
        serial_number="",
        unique_identifiers=None,
        estimated_value=0.0,
        date_lost_found="",
        time_lost_found="",
        campus_id=None,
        building_id=None,
        block_id=None,
        floor_id=None,
        room_id=None,
        exact_location="",
        current_storage_location="",
        visibility="Public",
        user_role="Student",
        photos=None,
        location_id=None,
        lost_date=None,
    ):
        # 1. Student Role Guard
        if (user_role or "").lower() != "student":
            raise PermissionError("Only students can report lost or found items.")

        # 2. Normalize Report Type (LOST -> Lost, FOUND -> Found)
        rt_upper = (report_type or "").upper()
        if rt_upper == "LOST":
            report_type = "Lost"
        elif rt_upper == "FOUND":
            report_type = "Found"

        if report_type not in self.REPORT_TYPES:
            raise ValueError("Invalid Report Type. Allowed: LOST or FOUND.")

        # 3. Title & Description Validation
        if not title or len(title.strip()) > 150:
            raise ValueError("Title is required and must be under 150 characters.")
        if not description or not description.strip():
            raise ValueError("Description is required.")

        # 4. Location Active Check
        loc_check_id = location_id or building_id
        if loc_check_id:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT active FROM locations WHERE location_id = ? OR LOWER(name) = ?",
                    (loc_check_id, loc_check_id.lower()),
                ).fetchone()
                if row and dict(row).get("active") == 0:
                    raise ValueError("Selected location is inactive.")

        # 5. Future Date Check
        today_str = datetime.now().strftime("%Y-%m-%d")
        date_str = lost_date or date_lost_found or today_str
        if date_str > today_str:
            raise ValueError("Lost/found date cannot be in the future.")

        # 6. Photos Validation (max 3 photos)
        photos = photos or []
        if len(photos) > 3:
            raise ValueError("Maximum 3 photos allowed.")
        photos = [self._persist_photo(p) for p in photos]

        iid = generate_id("LFI")
        now = now_string()
        uniq_dict = unique_identifiers or {}
        if photos:
            uniq_dict["photos"] = photos
        uniq_json = json.dumps(uniq_dict)

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO lost_found_items
                (item_id, report_type, reported_by, title, description, category, brand, color, serial_number, unique_identifiers, estimated_value, date_lost_found, time_lost_found, campus_id, building_id, block_id, floor_id, room_id, exact_location, current_storage_location, status, visibility, created_at, updated_at, is_deleted)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?, ?, 0)
                """,
                (
                    iid,
                    report_type,
                    reported_by,
                    title.strip(),
                    description.strip(),
                    category,
                    brand,
                    color,
                    serial_number,
                    uniq_json,
                    float(estimated_value),
                    date_str,
                    time_lost_found,
                    campus_id,
                    loc_check_id,
                    block_id,
                    floor_id,
                    room_id,
                    exact_location,
                    current_storage_location,
                    visibility,
                    now,
                    now,
                ),
            )

        item = self.get_item(iid)

        if self.audit_service:
            self.audit_service.log_event(
                module="Lost & Found",
                entity_type="Item",
                entity_id=iid,
                action="CREATE",
                performed_by=reported_by,
                description=f"User {reported_by} reported {report_type} item {title}",
            )

        # Notify via NotificationService
        if self.notification_service:
            self.notification_service.publish(
                receiver_id=reported_by,
                title=f"{report_type} Item Report Created",
                message=f"Your {report_type} item report '{title}' (#{iid}) has been submitted.",
                module="Lost & Found",
                notification_type="lost_found_created",
                reference_type="LostItem" if report_type == "Lost" else "FoundItem",
                reference_id=iid,
                priority="Medium",
            )

        # Log Audit
        if self.audit_service:
            self.audit_service.log_event(
                module="Lost & Found",
                entity_type="Item",
                entity_id=iid,
                action="CREATE",
                performed_by=reported_by,
                performed_role=user_role,
                new_value=item,
                description=f"Created {report_type} item report '{title}'",
            )

        # Trigger automatic matching check asynchronously
        self.run_matching_engine(iid)

        return item

    def update_item(self, item_id, updates, *, performer_id, user_role="Student"):
        # performer_id is required: the literal "system" (internal jobs only) skips the
        # ownership check, so it must never be filled in silently by a default.
        item = self.get_item(item_id)
        if not item:
            raise ValueError("Item not found.")

        role_lower = (user_role or "").lower()
        if (
            performer_id != "system"
            and performer_id != item["reported_by"]
            and role_lower
            not in ("administrator", "app_manager", "super_admin", "admin")
        ):
            raise PermissionError("You are not authorized to update this item.")

        allowed = (
            "title",
            "description",
            "category",
            "brand",
            "color",
            "serial_number",
            "estimated_value",
            "exact_location",
            "current_storage_location",
            "status",
            "visibility",
        )
        set_clauses = []
        params = []
        for k in allowed:
            if k in updates:
                set_clauses.append(f"{k} = ?")
                params.append(updates[k])

        if set_clauses:
            now = now_string()
            set_clauses.append("updated_at = ?")
            params.append(now)
            params.append(item_id)
            with self._connect() as conn:
                conn.execute(
                    f"UPDATE lost_found_items SET {', '.join(set_clauses)} WHERE item_id = ?",
                    params,
                )

        updated = self.get_item(item_id)
        if self.audit_service:
            self.audit_service.log_event(
                module="Lost & Found",
                entity_type="Item",
                entity_id=item_id,
                action="UPDATE",
                performed_by=performer_id,
                old_value=item,
                new_value=updated,
                description=f"Updated item {item['title']}",
            )

        # If the item is closed, mark linked conversation read-only
        try:
            if updated and updated.get("status") == "Closed":
                from services.chat_service import ChatService

                chat_service = ChatService()
                linked = chat_service.get_conversation_for_item(item_id)
                if linked:
                    chat_service.set_read_only(linked["conversation_id"], True)
        except Exception:
            pass

        return updated

    def moderate_item(
        self,
        item_id,
        *,
        performer_id,
        user_role,
        reason="",
        action="hide",
    ):
        if not (reason or "").strip():
            raise ValueError("Moderation reason is mandatory.")
        role_lower = (user_role or "").lower()
        if role_lower not in LF_ADMIN_ROLES + ("app_manager",):
            raise PermissionError(
                "Only Admins and App Managers can moderate Lost & Found items."
            )
        item = self.get_item(item_id)
        if not item:
            raise ValueError("Item not found.")

        is_hidden = 1 if (action or "").lower() == "hide" else 0
        now = now_string()
        with self._connect() as conn:
            conn.execute(
                "UPDATE lost_found_items SET is_hidden = ?, moderation_reason = ?, moderated_by = ?, moderated_at = ? WHERE item_id = ?",
                (is_hidden, reason, performer_id, now, item_id),
            )

        if hasattr(self, "log_audit"):
            try:
                self.log_audit(
                    performer_id,
                    "MODERATE_ITEM",
                    f"Item {item_id} moderated ({action}): {reason}",
                )
            except Exception:
                pass

        try:
            if hasattr(self, "notification_service") and self.notification_service:
                self.notification_service.create_notification(
                    recipient_id=item["reported_by"],
                    title=f"Lost & Found Item {'Hidden' if is_hidden else 'Restored'}",
                    message=f"Your post '{item.get('title')}' was moderated by staff: {reason}",
                    severity="warning",
                )
        except Exception:
            pass

        return {
            "item_id": item_id,
            "is_hidden": bool(is_hidden),
            "moderation_reason": reason,
            "moderated_by": performer_id,
            "moderated_at": now,
            "message": f"Item {action}d successfully.",
        }

    def delete_item(self, item_id, *, performer_id, user_role="Student"):
        # performer_id is required: the literal "system" (internal jobs only) skips the
        # ownership check, so it must never be filled in silently by a default.
        item = self.get_item(item_id)
        if not item:
            raise ValueError("Item not found.")

        role_lower = (user_role or "").lower()
        if performer_id != "system" and performer_id != item["reported_by"]:
            raise PermissionError("You can only delete your own reports.")

        if role_lower == "student" and item.get("status") in (
            "Returned",
            "Resolved",
            "Closed",
        ):
            raise ValueError("Returned or resolved reports cannot be deleted.")

        now = now_string()
        with self._connect() as conn:
            # 1. Soft delete the main report item
            conn.execute(
                "UPDATE lost_found_items SET is_deleted = 1, deleted_at = ?, deleted_by = ?, status = 'Closed' WHERE item_id = ?",
                (now, performer_id, item_id),
            )

            # 2. Cancel / delete all associated ownership claims
            conn.execute(
                "UPDATE ownership_claims SET status = 'Cancelled' WHERE item_id = ?",
                (item_id,),
            )

            # 3. Soft-delete all related notifications for this item and its claims
            conn.execute(
                """
                UPDATE notifications 
                SET is_deleted = 1, deleted_at = ?, deleted_by = ?
                WHERE (
                    reference_id = ?
                    OR reference_id IN (SELECT claim_id FROM ownership_claims WHERE item_id = ?)
                    OR (module = 'Lost & Found' AND (message LIKE '%' || ? || '%' OR title LIKE '%' || ? || '%'))
                )
                AND (is_deleted = 0 OR is_deleted IS NULL)
                """,
                (now, performer_id, item_id, item_id, item_id, item_id),
            )

            # 4. Remove associated images
            conn.execute(
                "DELETE FROM lost_found_images WHERE item_id = ?",
                (item_id,),
            )

            # 5. Mark linked chat conversations read-only and soft-delete chat notifications
            conn.execute(
                "UPDATE chat_conversations SET read_only = 1 WHERE item_id = ?",
                (item_id,),
            )
            conn.execute(
                """
                UPDATE notifications 
                SET is_deleted = 1, deleted_at = ?, deleted_by = ?
                WHERE module = 'Chat' AND (reference_id = ? OR message LIKE '%' || ? || '%')
                AND (is_deleted = 0 OR is_deleted IS NULL)
                """,
                (now, performer_id, item_id, item_id),
            )

        if self.audit_service:
            self.audit_service.log_event(
                module="Lost & Found",
                entity_type="Item",
                entity_id=item_id,
                action="SOFT_DELETE",
                performed_by=performer_id,
                description=f"Soft deleted item {item['title']} and cleaned up all dependent operational data",
            )

        return {
            "message": "Item report and all associated operational records soft deleted successfully."
        }
