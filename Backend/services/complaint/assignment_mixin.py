import logging

from core.constants import (
    STATUS_AUTO_CLOSED,
    STATUS_BLOCKED,
    STATUS_CLOSED,
    STATUS_REJECTED,
)
from models.complaint import Complaint
from services.complaint.exceptions import ComplaintConflictError
from utils.helper import now_string

logger = logging.getLogger(__name__)


class ComplaintAssignmentMixin:
    def _get_mapped_coordinators(self, location_id, department_id):
        candidate_coords = []
        seen_coords = set()

        dept = self.auth_service.get_department(department_id)
        if dept:
            for cid in (
                getattr(dept, "coordinator_id", None),
                getattr(dept, "coordinator_2_id", None),
            ):
                if cid and cid not in seen_coords:
                    seen_coords.add(cid)
                    u = self.auth_service.get_user(cid)
                    if (
                        u
                        and getattr(u, "active", False)
                        and not getattr(u, "is_deleted", False)
                        and getattr(u, "status", "Active") == "Active"
                    ):
                        candidate_coords.append(cid)

        assignments = (
            self.auth_service.list_coordinator_assignments(
                location_id=location_id, department_id=department_id
            )
            or []
        )
        all_loc_assignments = (
            self.auth_service.list_coordinator_assignments(
                location_id="ALL", department_id=department_id
            )
            or []
        )
        for a in assignments + all_loc_assignments:
            cid = a.get("coordinator_id")
            if cid and cid not in seen_coords:
                seen_coords.add(cid)
                u = self.auth_service.get_user(cid)
                if (
                    u
                    and getattr(u, "active", False)
                    and not getattr(u, "is_deleted", False)
                    and getattr(u, "status", "Active") == "Active"
                ):
                    candidate_coords.append(cid)
        return candidate_coords

    def get_eligible_assignees(self, complaint_id: str):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError(f"Complaint {complaint_id} not found.")

        dept_id = complaint.department_id
        loc_id = complaint.location_id

        # 1. Query employee_work_memberships for (dept_id, loc_id)
        eligible_users = []
        with self.auth_service._connect() as conn:
            query = """
                SELECT DISTINCT u.user_id, u.name, u.email, u.phone_number, u.role, u.department_id, u.active
                FROM employee_work_memberships ewm
                JOIN users u ON ewm.user_id = u.user_id
                WHERE ewm.department_id = ? AND ewm.location_id = ?
                  AND u.active = 1 AND (u.is_deleted = 0 OR u.is_deleted IS NULL)
                  AND u.role IN ('employee', 'coordinator')
                ORDER BY u.name ASC
            """
            rows = conn.execute(query, (dept_id, loc_id)).fetchall()
            eligible_users = [dict(r) for r in rows]

        # Fallback if no specific work memberships configured yet for this (dept, loc)
        is_fallback = False
        if not eligible_users:
            is_fallback = True
            with self.auth_service._connect() as conn:
                fallback_query = """
                    SELECT user_id, name, email, phone_number, role, department_id, active
                    FROM users
                    WHERE (department_id = ? OR role IN ('employee', 'coordinator'))
                      AND active = 1 AND (is_deleted = 0 OR is_deleted IS NULL)
                      AND role IN ('employee', 'coordinator')
                    ORDER BY name ASC
                """
                f_rows = conn.execute(fallback_query, (dept_id,)).fetchall()
                eligible_users = [dict(r) for r in f_rows]

        # 2. Fetch cross-department active jobs and active leaves for all eligible users in bulk
        results = []
        if not eligible_users:
            return results

        candidate_ids = [u["user_id"] for u in eligible_users]
        leaves_by_user = {}
        try:
            for lv in self.team_service.get_user_leaves(active_only=True):
                uid = lv.get("user_id")
                if uid and uid not in leaves_by_user:
                    leaves_by_user[uid] = lv
        except Exception:
            pass

        jobs_by_user = {uid: [] for uid in candidate_ids}
        with self.auth_service._connect() as conn:
            for i in range(0, len(candidate_ids), 500):
                chunk = candidate_ids[i : i + 500]
                marks = ",".join("?" * len(chunk))
                job_rows = conn.execute(
                    f"""
                    SELECT c.assigned_to, c.complaint_id, c.title, c.category, c.department_id, d.name as department_name,
                           c.location_id, l.name as location_name, c.status, c.priority, c.created_at
                    FROM complaints c
                    LEFT JOIN departments d ON c.department_id = d.department_id
                    LEFT JOIN locations l ON c.location_id = l.location_id
                    WHERE c.assigned_to IN ({marks})
                      AND c.status IN ('Assigned', 'In Progress', 'Going On', 'Waiting for Parts')
                      AND (c.is_deleted = 0 OR c.is_deleted IS NULL)
                    ORDER BY c.created_at DESC
                    """,
                    chunk,
                ).fetchall()
                for j in job_rows:
                    jobs_by_user.setdefault(j["assigned_to"], []).append(
                        {
                            "complaint_id": j["complaint_id"],
                            "title": j["title"] or j["category"] or "Work Order",
                            "department_id": j["department_id"],
                            "department_name": j["department_name"] or j["department_id"],
                            "location_id": j["location_id"],
                            "location_name": j["location_name"] or j["location_id"],
                            "status": j["status"],
                            "priority": j["priority"],
                        }
                    )

        for u in eligible_users:
            uid = u["user_id"]
            leave_info = leaves_by_user.get(uid)
            on_leave = leave_info is not None
            leave_until = leave_info.get("to_date") if leave_info else None
            leave_reason = leave_info.get("reason", "On leave") if leave_info else None
            active_jobs = jobs_by_user.get(uid, [])

            # Workload state
            if on_leave:
                workload_state = "on_leave"
            elif len(active_jobs) > 0:
                workload_state = "assigned"
            else:
                workload_state = "available"

            results.append(
                {
                    "user_id": uid,
                    "name": u["name"],
                    "email": u["email"],
                    "phone": u.get("phone_number"),
                    "role": u["role"],
                    "workload_state": workload_state,
                    "active_jobs_count": len(active_jobs),
                    "active_jobs": active_jobs,
                    "on_leave": on_leave,
                    "leave_until": leave_until,
                    "leave_reason": leave_reason,
                    "is_fallback": is_fallback,
                }
            )

        # Sort: available first (least loaded), then assigned (least loaded), then on-leave last
        state_order = {"available": 0, "assigned": 1, "on_leave": 2}
        results.sort(
            key=lambda x: (
                state_order.get(x["workload_state"], 1),
                x["active_jobs_count"],
                x["name"],
            )
        )
        return results

    def assign_work(self, complaint_id, coordinator_id, reason=None, actor_id=None):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found.")

        # Disallow assigning/reassigning closed, rejected, or completed complaints
        if complaint.status in (
            STATUS_CLOSED,
            STATUS_AUTO_CLOSED,
            STATUS_REJECTED,
            "Closed",
            "Closed (Auto Closed)",
            "Rejected",
        ):
            raise ValueError(
                f"Cannot assign or reassign a complaint with status '{complaint.status}'."
            )

        target_user = self.auth_service.get_user(coordinator_id)
        if not target_user:
            raise ValueError("Assigned user does not exist.")
        if (target_user.role or "").lower() not in ("coordinator", "employee"):
            raise ValueError("Target assignee must be a coordinator or employee.")
        if (
            not target_user.active
            or getattr(target_user, "is_deleted", False)
            or getattr(target_user, "status", "Active") != "Active"
        ):
            raise ValueError("Assignee is inactive.")

        # get_user() resolves legacy aliases (e.g. "USR_COORDINATOR") to the
        # real account's own id. Every eligibility check below must use that
        # real id, not whatever id string the caller originally sent in --
        # otherwise a membership/team lookup keyed by the real id never
        # matches the still-unresolved alias and incorrectly rejects a
        # legitimately-assigned coordinator.
        coordinator_id = target_user.user_id

        # Check if target user is on leave today
        if self.team_service.is_user_on_leave(coordinator_id):
            leaves = self.team_service.get_user_leaves(coordinator_id, active_only=True)
            to_date = leaves[0]["to_date"] if leaves else "end of leave"
            raise ValueError(f"User is on leave until {to_date}")

        old_assigned = complaint.assigned_to
        is_reassign = bool(old_assigned and old_assigned != coordinator_id)
        if is_reassign:
            if reason is None:
                assigned_by_name = "another coordinator"
                if getattr(complaint, "assigned_by", None):
                    by_u = self.auth_service.get_user(complaint.assigned_by)
                    if by_u:
                        assigned_by_name = by_u.name
                elif old_assigned:
                    to_u = self.auth_service.get_user(old_assigned)
                    if to_u:
                        assigned_by_name = to_u.name
                raise ComplaintConflictError(f"Already assigned by {assigned_by_name}")
            if not reason.strip():
                raise ValueError("Reassigning requires a mandatory reason.")

        actor = self.auth_service.get_user(actor_id) if actor_id else None
        actor_role = (getattr(actor, "role", "") or "").lower() if actor else ""

        # Team check
        team = (
            self.team_service.get_team(complaint.team_id)
            if getattr(complaint, "team_id", None)
            else None
        )
        if not team:
            team = self.team_service.get_team_for_location_department(
                complaint.location_id, complaint.department_id
            )
            if team:
                complaint.team_id = team["team_id"]

        # Check employee work membership eligibility for (department_id, location_id)
        with self.auth_service._connect() as conn:
            m_count = conn.execute(
                "SELECT COUNT(*) FROM employee_work_memberships WHERE department_id = ? AND location_id = ?",
                (complaint.department_id, complaint.location_id),
            ).fetchone()[0]
            if m_count > 0:
                is_member = conn.execute(
                    "SELECT 1 FROM employee_work_memberships WHERE user_id = ? AND department_id = ? AND location_id = ?",
                    (coordinator_id, complaint.department_id, complaint.location_id),
                ).fetchone()
                dept = self.auth_service.get_department(complaint.department_id)
                is_dept_coord = dept and coordinator_id in (
                    getattr(dept, "coordinator_id", None),
                    getattr(dept, "coordinator_2_id", None),
                )
                if not is_member and not is_dept_coord:
                    raise ValueError(
                        f"User {target_user.name} is not eligible for {complaint.department_id} at this location."
                    )
            elif team and actor_role not in ("administrator", "app_manager"):
                # Legacy team fallback only if no employee work memberships are configured
                is_in_team = self.team_service.is_user_in_team(
                    team["team_id"], coordinator_id
                ) or coordinator_id in (
                    team.get("coordinator_id"),
                    team.get("backup_coordinator_id"),
                )
                if not is_in_team:
                    raise ValueError(
                        f"User {target_user.name} does not belong to team {team['name']}."
                    )

        # Authorization check
        dept_obj = self.auth_service.get_department(complaint.department_id)
        is_dept_coord = dept_obj and actor_id in (
            getattr(dept_obj, "coordinator_id", None),
            getattr(dept_obj, "coordinator_2_id", None),
        )

        if actor_role in ("administrator", "app_manager") or is_dept_coord:
            allowed = True
        elif team:
            acting_coord = self.team_service.get_acting_coordinator(team)
            acting_id = acting_coord.user_id if acting_coord else None
            is_coord = actor_id in (
                team.get("coordinator_id"),
                team.get("backup_coordinator_id"),
                acting_id,
            )
            if not is_coord:
                is_coord = self.auth_service.is_coordinator_assigned(
                    actor_id, complaint.location_id, complaint.department_id
                )
            if is_coord:
                allowed = True
            elif int(getattr(complaint, "assign_escalation_level", 0) or 0) >= 2:
                # Level 2 escalation: Warden or App Manager can assign
                loc_obj = self.auth_service.get_location(complaint.location_id)
                is_warden = (
                    loc_obj and getattr(loc_obj, "in_charge_id", None) == actor_id
                )
                allowed = is_warden or actor_role in (
                    "location_in_charge",
                    "warden",
                    "app_manager",
                )
            else:
                allowed = False
        else:
            is_coord = self.auth_service.is_coordinator_assigned(
                actor_id, complaint.location_id, complaint.department_id
            )
            if is_coord:
                allowed = True
            else:
                # Unrouted complaint: Warden, App Manager, Admin can assign
                loc_obj = self.auth_service.get_location(complaint.location_id)
                is_warden = (
                    loc_obj and getattr(loc_obj, "in_charge_id", None) == actor_id
                )
                allowed = is_warden or actor_role in (
                    "location_in_charge",
                    "warden",
                    "app_manager",
                )

        if not allowed and actor_id:
            raise PermissionError("You are not authorized to assign this complaint.")

        now_str = now_string()
        actor_name = actor.name if actor else (actor_id or "coordinator")

        if is_reassign:
            old_user = (
                self.auth_service.get_user(old_assigned) if old_assigned else None
            )
            old_name = old_user.name if old_user else old_assigned
            complaint.assigned_to = coordinator_id
            complaint.assigned_by = actor_id
            complaint.assigned_at = now_str
            complaint.assignee_on_leave_flag = False
            complaint.assignee_removed_flag = False
            if complaint.status in (
                Complaint.SUBMITTED,
                "Submitted",
                STATUS_BLOCKED,
                "Waiting for Parts",
                "Waiting for parts",
            ):
                complaint.status = Complaint.ASSIGNED
                complaint.blocked_reason = None
                complaint.blocked_until = None
                complaint.blocked_at = None
                complaint.blocked_alerted = False
            hist_msg = f"Reassigned from {old_name} to {target_user.name} ({coordinator_id}) by {actor_name}."
            if reason:
                hist_msg += f" Reason: {reason.strip()}"
            complaint.add_history(hist_msg)
            self.save_complaint(complaint)

            if old_assigned:
                self.notification_service.notify(
                    old_assigned,
                    f"Complaint {complaint.complaint_id} was reassigned away from you: {reason or 'Reassigned by coordinator'}",
                    complaint_id=complaint.complaint_id,
                    title="Complaint Reassigned",
                )
            self.notification_service.notify(
                coordinator_id,
                f"New job assigned to you: {complaint.title or complaint.category} ({complaint.priority})",
                complaint_id=complaint.complaint_id,
                title="New Job Assigned",
            )
            return complaint
        else:
            # Atomic first assignment
            with self.repository._connect() as conn:
                cursor = conn.execute(
                    """
                    UPDATE complaints
                    SET assigned_to = ?, assigned_by = ?, assigned_at = ?, status = 'Assigned',
                        awaiting_assign_since = NULL, updated_at = ?
                    WHERE complaint_id = ? AND (assigned_to IS NULL OR assigned_to = '')
                    """,
                    (coordinator_id, actor_id, now_str, now_str, complaint_id),
                )
                if cursor.rowcount == 0:
                    row = conn.execute(
                        "SELECT assigned_to, assigned_by FROM complaints WHERE complaint_id = ?",
                        (complaint_id,),
                    ).fetchone()
                    assigned_by_name = "another coordinator"
                    if row and row["assigned_by"]:
                        by_u = self.auth_service.get_user(row["assigned_by"])
                        if by_u:
                            assigned_by_name = by_u.name
                    elif row and row["assigned_to"]:
                        to_u = self.auth_service.get_user(row["assigned_to"])
                        if to_u:
                            assigned_by_name = to_u.name
                    raise ComplaintConflictError(
                        f"Already assigned by {assigned_by_name}"
                    )

            complaint.assigned_to = coordinator_id
            complaint.assigned_by = actor_id
            complaint.assigned_at = now_str
            complaint.status = Complaint.ASSIGNED
            complaint.awaiting_assign_since = None
            complaint.assignee_on_leave_flag = False
            complaint.assignee_removed_flag = False
            complaint.add_history(
                f"Assigned to {target_user.name} ({coordinator_id}) by {actor_name}."
            )
            self.save_complaint(complaint)

            self.notification_service.notify(
                coordinator_id,
                f"New job assigned to you: {complaint.title or complaint.category} ({complaint.priority})",
                complaint_id=complaint.complaint_id,
                title="New Job Assigned",
            )
            if complaint.created_by:
                self.notification_service.notify(
                    complaint.created_by,
                    f"Your complaint '{complaint.title or complaint.category}' was assigned to {target_user.name}.",
                    complaint_id=complaint.complaint_id,
                    title="Complaint Assigned",
                )
            return complaint

    def return_to_coordinator(self, complaint_id, user_id, reason):
        if not reason or not reason.strip():
            raise ValueError(
                "Reason is mandatory when returning complaint to coordinator."
            )
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found.")
        user = self.auth_service.get_user(user_id) if user_id else None
        user_name = user.name if user else user_id
        if complaint.assigned_to and complaint.assigned_to != user_id:
            u_role = (getattr(user, "role", "") or "").lower()
            if u_role not in ("administrator", "app_manager"):
                raise PermissionError(
                    "Only the assigned worker can return this complaint to the coordinator."
                )

        now_ts = now_string()
        complaint.status = Complaint.SUBMITTED
        complaint.assigned_to = None
        complaint.awaiting_assign_since = now_ts
        complaint.assign_escalation_level = 0
        complaint.returned_reason = reason.strip()
        complaint.add_history(
            f"Returned to coordinator by {user_name}. Reason: {reason.strip()}"
        )
        self.save_complaint(complaint)

        team = (
            self.team_service.get_team(complaint.team_id) if complaint.team_id else None
        )
        if team:
            acting_coord = self.team_service.get_acting_coordinator(team)
            if acting_coord:
                self.notification_service.notify(
                    acting_coord.user_id,
                    f"Complaint '{complaint.title or complaint.category}' returned to queue by {user_name}: {reason.strip()}",
                    complaint_id=complaint.complaint_id,
                    title="Complaint Returned to Queue",
                )
        return complaint
