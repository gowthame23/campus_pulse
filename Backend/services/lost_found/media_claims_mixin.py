
from utils.helper import generate_id, now_string


class LostFoundMediaClaimsMixin:
    def upload_image(
        self,
        item_id,
        uploaded_by,
        image_url,
        image_type="Overview",
        user_role="Student",
    ):
        item = self.get_item(item_id)
        if not item:
            raise ValueError("Item not found.")

        role_lower = (user_role or "").lower()
        if (
            uploaded_by != "system"
            and uploaded_by != item["reported_by"]
            and role_lower
            not in ("administrator", "app_manager", "super_admin", "admin")
        ):
            raise PermissionError("You are not authorized to add images to this item.")

        if image_type not in self.IMAGE_TYPES:
            raise ValueError(
                f"Invalid Image Type. Allowed: {', '.join(self.IMAGE_TYPES)}"
            )

        image_url = self._persist_photo(image_url)

        img_id = generate_id("IMG")
        now = now_string()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO lost_found_images (image_id, item_id, uploaded_by, image_type, image_url, uploaded_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (img_id, item_id, uploaded_by, image_type, image_url, now),
            )
        return {
            "image_id": img_id,
            "item_id": item_id,
            "image_type": image_type,
            "image_url": image_url,
            "uploaded_at": now,
        }

    def list_images(self, item_id):
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM lost_found_images WHERE item_id = ? ORDER BY uploaded_at ASC",
                (item_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def delete_image(self, image_id, *, performer_id, user_role="Student"):
        # performer_id is required: the literal "system" (internal jobs only) skips the
        # ownership check, so it must never be filled in silently by a default.
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM lost_found_images WHERE image_id = ?", (image_id,)
            ).fetchone()
            if not row:
                return False
            img_dict = dict(row)
            item = self.get_item(img_dict["item_id"])
            if item:
                role_lower = (user_role or "").lower()
                if (
                    performer_id != "system"
                    and performer_id != item["reported_by"]
                    and performer_id != img_dict.get("uploaded_by")
                    and role_lower
                    not in ("administrator", "app_manager", "super_admin", "admin")
                ):
                    raise PermissionError(
                        "You are not authorized to delete this image."
                    )
            cursor = conn.execute(
                "DELETE FROM lost_found_images WHERE image_id = ?", (image_id,)
            )
            return cursor.rowcount > 0

    def run_matching_engine(self, target_item_id):
        # AI matching is disabled in simplified mode. Owner and finder connect directly.
        return []

    def submit_claim(self, item_id, claimed_by, claim_reason="", proof_description=""):
        raise ValueError(
            "Ownership claims workflow is disabled. Owner and finder handle return directly."
        )

    def get_claim(self, claim_id):
        query = """
            SELECT c.*, i.is_deleted as item_is_deleted
            FROM ownership_claims c
            JOIN lost_found_items i ON c.item_id = i.item_id
            WHERE c.claim_id = ?
        """
        with self._connect() as conn:
            row = conn.execute(query, (claim_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            if d.get("item_is_deleted") == 1 or d.get("status") == "Cancelled":
                return None
            d.pop("item_is_deleted", None)
            return d

    def list_claims(
        self, item_id=None, claimed_by=None, status=None, include_cancelled=False
    ):
        query = """
            SELECT c.*, i.title as item_title, i.category
            FROM ownership_claims c
            JOIN lost_found_items i ON c.item_id = i.item_id
            WHERE (i.is_deleted = 0 OR i.is_deleted IS NULL)
        """
        params = []
        if not include_cancelled:
            query += " AND c.status != 'Cancelled'"
        if item_id:
            query += " AND c.item_id = ?"
            params.append(item_id)
        if claimed_by:
            query += " AND c.claimed_by = ?"
            params.append(claimed_by)
        if status:
            query += " AND LOWER(c.status) = LOWER(?)"
            params.append(status)

        query += " ORDER BY c.created_at DESC"
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    def approve_claim(
        self, claim_id, reviewer_id, decision_notes="", user_role="Student"
    ):
        claim = self.get_claim(claim_id)
        if not claim:
            raise ValueError("Claim not found.")

        item = self.get_item(claim["item_id"])
        if not item:
            raise ValueError("Item not found.")

        role_lower = (user_role or "").lower()
        if (
            reviewer_id != "system"
            and reviewer_id != item["reported_by"]
            and role_lower
            not in (
                "administrator",
                "app_manager",
                "location_in_charge",
                "coordinator",
                "super_admin",
                "admin",
            )
        ):
            raise PermissionError(
                "You are not authorized to review claims for this item."
            )
        if (
            reviewer_id != "system"
            and reviewer_id != item["reported_by"]
            and not self.staff_scope_allows(item, role_lower, reviewer_id)
        ):
            raise PermissionError(
                "This claim belongs to an item outside your assigned location."
            )

        now = now_string()
        with self._connect() as conn:
            # 1. Approve target claim
            conn.execute(
                "UPDATE ownership_claims SET status = 'Approved', reviewed_by = ?, reviewed_at = ?, decision_notes = ? WHERE claim_id = ?",
                (reviewer_id, now, decision_notes, claim_id),
            )

            # 2. Reject all other pending claims for this item
            conn.execute(
                "UPDATE ownership_claims SET status = 'Rejected', reviewed_by = ?, reviewed_at = ?, decision_notes = 'Auto-rejected: Another ownership claim was approved' WHERE item_id = ? AND claim_id != ? AND status = 'Pending'",
                (reviewer_id, now, claim["item_id"], claim_id),
            )

            # 3. Update item status to Ready for Return
            conn.execute(
                "UPDATE lost_found_items SET status = 'Ready for Return', updated_at = ? WHERE item_id = ?",
                (now, claim["item_id"]),
            )

        updated = self.get_claim(claim_id)

        if self.notification_service:
            self.notification_service.publish(
                receiver_id=claim["claimed_by"],
                title="Ownership Claim Approved!",
                message=f"Your claim for item {claim['item_id']} was APPROVED! Please collect item from storage location.",
                module="Lost & Found",
                notification_type="claim_approved",
                reference_type="Claim",
                reference_id=claim_id,
                priority="High",
            )

        # Create chat conversation for this item between finder (reported_by) and claimant so they can coordinate collection.
        try:
            from services.chat_service import ChatService

            chat_service = ChatService()
            item = self.get_item(claim["item_id"])
            if item:
                finder = item.get("reported_by")
                claimant = claim.get("claimed_by")
                if finder and claimant:
                    conv = chat_service.start_conversation(finder, claimant)
                    chat_service.create_conversation_link(
                        conv,
                        claim["item_id"],
                        participant_a=finder,
                        participant_b=claimant,
                    )
                    # Notify both parties about created conversation
                    if self.notification_service:
                        self.notification_service.publish(
                            receiver_id=finder,
                            title="Conversation Created",
                            message=f"A conversation has been created for item {item['title']}",
                            module="Chat",
                            notification_type="chat_created",
                            reference_type="LostItem",
                            reference_id=claim["item_id"],
                            priority="Low",
                        )
                        self.notification_service.publish(
                            receiver_id=claimant,
                            title="Conversation Created",
                            message=f"A conversation has been created for item {item['title']}",
                            module="Chat",
                            notification_type="chat_created",
                            reference_type="LostItem",
                            reference_id=claim["item_id"],
                            priority="Low",
                        )
                    # push websocket direct sync if manager is available
                    try:
                        from utils.websocket_manager import manager

                        manager.push_sync(
                            finder,
                            {
                                "event": "chat_created",
                                "data": {
                                    "conversation_id": conv,
                                    "item_id": claim["item_id"],
                                },
                            },
                        )
                        manager.push_sync(
                            claimant,
                            {
                                "event": "chat_created",
                                "data": {
                                    "conversation_id": conv,
                                    "item_id": claim["item_id"],
                                },
                            },
                        )
                    except Exception:
                        pass
        except Exception:
            # non-fatal: conversation creation shouldn't block claim approval
            pass

        if self.audit_service:
            self.audit_service.log_event(
                module="Lost & Found",
                entity_type="Claim",
                entity_id=claim_id,
                action="APPROVE",
                performed_by=reviewer_id,
                description=f"Approved ownership claim {claim_id}",
            )

        return updated

    def reject_claim(
        self, claim_id, reviewer_id, decision_notes="", user_role="Student"
    ):
        claim = self.get_claim(claim_id)
        if not claim:
            raise ValueError("Claim not found.")

        item = self.get_item(claim["item_id"])
        if not item:
            raise ValueError("Item not found.")

        role_lower = (user_role or "").lower()
        if (
            reviewer_id != "system"
            and reviewer_id != item["reported_by"]
            and role_lower
            not in (
                "administrator",
                "app_manager",
                "location_in_charge",
                "coordinator",
                "super_admin",
                "admin",
            )
        ):
            raise PermissionError(
                "You are not authorized to review claims for this item."
            )
        if (
            reviewer_id != "system"
            and reviewer_id != item["reported_by"]
            and not self.staff_scope_allows(item, role_lower, reviewer_id)
        ):
            raise PermissionError(
                "This claim belongs to an item outside your assigned location."
            )

        now = now_string()
        with self._connect() as conn:
            conn.execute(
                "UPDATE ownership_claims SET status = 'Rejected', reviewed_by = ?, reviewed_at = ?, decision_notes = ? WHERE claim_id = ?",
                (reviewer_id, now, decision_notes, claim_id),
            )

        updated = self.get_claim(claim_id)
        if self.notification_service:
            self.notification_service.publish(
                receiver_id=claim["claimed_by"],
                title="Ownership Claim Rejected",
                message=f"Your claim for item {claim['item_id']} was Rejected. Notes: {decision_notes}",
                module="Lost & Found",
                notification_type="claim_rejected",
                reference_type="Claim",
                reference_id=claim_id,
                priority="High",
            )

        return updated

    def mark_returned(self, item_id, *, performer_id, user_role="Student"):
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
            not in (
                "administrator",
                "app_manager",
                "location_in_charge",
                "coordinator",
                "super_admin",
                "admin",
            )
        ):
            raise PermissionError(
                "You are not authorized to mark this item as returned."
            )
        if (
            performer_id != "system"
            and performer_id != item["reported_by"]
            and not self.staff_scope_allows(item, role_lower, performer_id)
        ):
            raise PermissionError("This item is outside your assigned location.")

        now = now_string()
        with self._connect() as conn:
            conn.execute(
                "UPDATE lost_found_items SET status = 'Returned', updated_at = ? WHERE item_id = ?",
                (now, item_id),
            )

        # Mark linked chat conversation read-only
        try:
            from services.chat_service import ChatService

            chat_service = ChatService()
            linked = chat_service.get_conversation_for_item(item_id)
            if linked:
                chat_service.set_read_only(linked["conversation_id"], True)
        except Exception:
            pass

        if self.audit_service:
            self.audit_service.log_event(
                module="Lost & Found",
                entity_type="Item",
                entity_id=item_id,
                action="STATUS_CHANGE",
                performed_by=performer_id,
                description=f"Item {item_id} verified and returned to owner",
            )

        return self.get_item(item_id)
