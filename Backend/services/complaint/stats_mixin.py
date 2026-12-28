import logging

from core.constants import (
    SLA_ACTIVE_STATUSES,
    STATUS_ASSIGNED,
    STATUS_AUTO_CLOSED,
    STATUS_BLOCKED,
    STATUS_CLOSED,
    STATUS_IN_PROGRESS,
    STATUS_PENDING_WARDEN,
    STATUS_REOPENED,
    STATUS_WAITING_STUDENT,
)
from models.complaint import Complaint
from utils.helper import now, parse_date

logger = logging.getLogger(__name__)


class ComplaintStatsMixin:
    def get_coordinator_stats(
        self,
        location_id=None,
        department_id=None,
        from_date=None,
        to_date=None,
        current_user=None,
    ):
        current_time = now()
        user_role = (
            (getattr(current_user, "role", "") or "").lower()
            if current_user
            else "administrator"
        )

        # Scope filter based on caller role (Part J3)
        if user_role == "employee":
            u = (
                self.auth_service.get_user(current_user.user_id)
                if current_user
                else None
            )
            target_coordinators = [u] if u else []
        elif user_role == "coordinator":
            # Coordinator sees his own numbers + his team's numbers + each team member's numbers
            user_teams = (
                self.team_service.get_user_teams(current_user.user_id)
                if current_user
                else []
            )
            coord_teams = [
                t
                for t in self.team_service.list_teams(active_only=True)
                if t.get("coordinator_id") == current_user.user_id
                or t.get("backup_coordinator_id") == current_user.user_id
            ]
            all_my_teams = {t["team_id"]: t for t in (user_teams + coord_teams)}
            member_ids = set()
            for t in all_my_teams.values():
                member_ids.update(t.get("member_ids") or [])
                if t.get("coordinator_id"):
                    member_ids.add(t["coordinator_id"])
                if t.get("backup_coordinator_id"):
                    member_ids.add(t["backup_coordinator_id"])
            if current_user:
                member_ids.add(current_user.user_id)
            target_coordinators = [
                self.auth_service.get_user(mid) for mid in member_ids
            ]
            target_coordinators = [u for u in target_coordinators if u]
            target_coordinators.sort(
                key=lambda x: 0 if x.user_id == current_user.user_id else 1
            )
        elif user_role in ("location_in_charge", "warden"):
            w_loc = getattr(current_user, "location_id", None) or location_id
            coord_ids = set()
            if w_loc:
                assignments = (
                    self.auth_service.list_coordinator_assignments(location_id=w_loc)
                    or []
                )
                all_assignments = (
                    self.auth_service.list_coordinator_assignments(location_id="ALL")
                    or []
                )
                coord_ids = {
                    a.get("coordinator_id")
                    for a in assignments + all_assignments
                    if a.get("is_active", 1)
                }
                for t in self.team_service.list_teams(active_only=True):
                    if w_loc in t.get("location_ids", []):
                        coord_ids.update(t.get("member_ids") or [])
                        if t.get("coordinator_id"):
                            coord_ids.add(t["coordinator_id"])
            target_coordinators = [self.auth_service.get_user(uid) for uid in coord_ids]
            target_coordinators = [u for u in target_coordinators if u]
        else:
            all_coords = self.auth_service.list_users(role="coordinator")
            all_employees = self.auth_service.list_users(role="employee")
            target_coordinators = all_coords + all_employees

        # Filter complaints
        all_complaints = self.list_all(include_archived=True)
        if location_id:
            all_complaints = [
                comp for comp in all_complaints if comp.location_id == location_id
            ]
        if department_id:
            all_complaints = [
                comp for comp in all_complaints if comp.department_id == department_id
            ]
        if from_date:
            from_dt = parse_date(from_date)
            if from_dt:
                all_complaints = [
                    comp
                    for comp in all_complaints
                    if parse_date(comp.created_at)
                    and parse_date(comp.created_at) >= from_dt
                ]
        if to_date:
            to_dt = parse_date(to_date)
            if to_dt:
                all_complaints = [
                    comp
                    for comp in all_complaints
                    if parse_date(comp.created_at)
                    and parse_date(comp.created_at) <= to_dt
                ]

        stats = []
        open_statuses = (
            STATUS_ASSIGNED,
            STATUS_IN_PROGRESS,
            STATUS_BLOCKED,
            STATUS_REOPENED,
            "Assigned",
            "In Progress",
            "Waiting for Parts",
            "Blocked",
            "Reopened",
        )
        completed_statuses = (
            STATUS_CLOSED,
            STATUS_AUTO_CLOSED,
            STATUS_WAITING_STUDENT,
            STATUS_PENDING_WARDEN,
            Complaint.CLOSED,
            Complaint.AUTO_CLOSED,
            "Waiting for Verification",
            "Pending Warden Verification",
        )

        for c in target_coordinators:
            cid = c.user_id
            c_complaints = [comp for comp in all_complaints if comp.assigned_to == cid]

            open_jobs_count = sum(
                1 for comp in c_complaints if comp.status in open_statuses
            )
            accepted_count = sum(
                1 for comp in c_complaints if not getattr(comp, "auto_assigned", False)
            )
            auto_assigned_count = sum(
                1 for comp in c_complaints if getattr(comp, "auto_assigned", False)
            )
            in_prog_count = sum(
                1
                for comp in c_complaints
                if comp.status in (STATUS_IN_PROGRESS, Complaint.IN_PROGRESS)
            )
            waiting_parts_count = sum(
                1
                for comp in c_complaints
                if comp.status
                in (STATUS_BLOCKED, Complaint.BLOCKED, "Waiting for Parts")
            )

            completed_complaints = [
                comp
                for comp in c_complaints
                if comp.status in completed_statuses
                or getattr(comp, "fixed_at", None)
                or comp.resolved_at
            ]
            completed_count = len(completed_complaints)

            completed_this_month = 0
            for comp in completed_complaints:
                res_ts = parse_date(getattr(comp, "fixed_at", None) or comp.resolved_at)
                if (
                    res_ts
                    and res_ts.year == current_time.year
                    and res_ts.month == current_time.month
                ):
                    completed_this_month += 1

            on_time_count = 0
            late_count = 0
            for comp in completed_complaints:
                res_ts = parse_date(getattr(comp, "fixed_at", None) or comp.resolved_at)
                sla_dt = parse_date(getattr(comp, "sla_deadline", None))
                if res_ts and sla_dt:
                    if res_ts <= sla_dt:
                        on_time_count += 1
                    else:
                        late_count += 1
                else:
                    on_time_count += 1

            for comp in c_complaints:
                if comp.status in (
                    STATUS_ASSIGNED,
                    STATUS_IN_PROGRESS,
                    STATUS_BLOCKED,
                    STATUS_REOPENED,
                ):
                    sla_dt = parse_date(getattr(comp, "sla_deadline", None))
                    if sla_dt and current_time > sla_dt:
                        late_count += 1

            accept_times = []
            fix_times = []
            for comp in c_complaints:
                c_dt = parse_date(comp.created_at)
                start_dt = parse_date(
                    getattr(comp, "started_at", None)
                    or getattr(comp, "assigned_at", None)
                )
                fixed_dt = parse_date(
                    getattr(comp, "fixed_at", None) or comp.resolved_at
                )

                if c_dt and start_dt and start_dt >= c_dt:
                    accept_times.append((start_dt - c_dt).total_seconds() / 3600.0)
                if start_dt and fixed_dt and fixed_dt >= start_dt:
                    fix_times.append((fixed_dt - start_dt).total_seconds() / 3600.0)
                elif c_dt and fixed_dt and fixed_dt >= c_dt:
                    fix_times.append((fixed_dt - c_dt).total_seconds() / 3600.0)

            avg_time_to_accept = (
                round(sum(accept_times) / len(accept_times), 1) if accept_times else 0.0
            )
            avg_time_to_fix = (
                round(sum(fix_times) / len(fix_times), 1) if fix_times else 0.0
            )

            total_reopens = sum(
                int(getattr(comp, "reopen_count", 0) or 0) for comp in c_complaints
            )
            warden_not_fixed_count = sum(
                1
                for comp in c_complaints
                if getattr(comp, "warden_verdict", "")
                in ("Not Fixed", "not_fixed", "rejected")
            )
            photo_skips = sum(
                1 for comp in c_complaints if getattr(comp, "photo_skipped", False)
            )

            jobs_with_student_photo = [
                comp
                for comp in c_complaints
                if comp.attachment_url
                or getattr(comp, "photo_skipped", False)
                or getattr(comp, "resolution_proof_url", None)
            ]
            fixes_with_after = [
                comp
                for comp in jobs_with_student_photo
                if not getattr(comp, "photo_skipped", False)
            ]
            photo_pct = (
                round(100.0 * len(fixes_with_after) / len(jobs_with_student_photo), 1)
                if jobs_with_student_photo
                else 100.0
            )
            on_time_rate = (
                round(100.0 * on_time_count / completed_count, 1)
                if completed_count
                else 100.0
            )

            stats.append(
                {
                    "coordinator_id": cid,
                    "user_id": cid,
                    "name": c.name,
                    "email": getattr(c, "email", ""),
                    "role": getattr(c, "role", "coordinator"),
                    # Part J1 worker metrics:
                    "open_jobs": open_jobs_count,
                    "completed_this_month": completed_this_month,
                    "avg_time_to_fix": avg_time_to_fix,
                    "warden_rejections": warden_not_fixed_count,
                    "on_time_rate": on_time_rate,
                    # Additional counts:
                    "accepted": accepted_count,
                    "auto_assigned": auto_assigned_count,
                    "in_progress": in_prog_count,
                    "waiting_for_parts": waiting_parts_count,
                    "completed": completed_count,
                    "on_time": on_time_count,
                    "late": late_count,
                    "avg_time_to_accept": avg_time_to_accept,
                    "reopens": total_reopens,
                    "warden_not_fixed": warden_not_fixed_count,
                    "photo_skip_count": photo_skips,
                    "photo_percent": photo_pct,
                    "avg_rating": 0.0,
                    "thank_you_count": 0,
                    # Legacy compatibility keys
                    "assigned_count": accepted_count + auto_assigned_count,
                    "in_progress_count": in_prog_count,
                    "resolved_last_30_days": completed_count,
                    "avg_resolution_hours": avg_time_to_fix,
                    "reopen_rate": round(total_reopens / len(c_complaints), 2)
                    if c_complaints
                    else 0.0,
                    "overdue_count": late_count,
                }
            )

        # Team stats (Part J2)
        team_complaints = all_complaints
        if user_role == "coordinator":
            team_ids = set(all_my_teams.keys())
            team_complaints = [
                comp
                for comp in all_complaints
                if getattr(comp, "team_id", None) in team_ids
                or comp.assigned_to in member_ids
            ]

        total_assigned_this_month = sum(
            1
            for comp in team_complaints
            if comp.assigned_to
            and parse_date(getattr(comp, "assigned_at", None))
            and parse_date(comp.assigned_at).year == current_time.year
            and parse_date(comp.assigned_at).month == current_time.month
        )

        assign_times = []
        for comp in team_complaints:
            c_dt = parse_date(comp.created_at)
            a_dt = parse_date(getattr(comp, "assigned_at", None))
            if c_dt and a_dt and a_dt >= c_dt:
                assign_times.append((a_dt - c_dt).total_seconds() / 3600.0)
        avg_time_to_assign = (
            round(sum(assign_times) / len(assign_times), 1) if assign_times else 0.0
        )

        overdue_now = sum(
            1
            for comp in team_complaints
            if comp.status in open_statuses
            and parse_date(getattr(comp, "sla_deadline", None))
            and current_time > parse_date(comp.sla_deadline)
        )
        escalations_to_backup_count = sum(
            1
            for comp in team_complaints
            if int(getattr(comp, "assign_escalation_level", 0) or 0) >= 1
        )
        escalations_to_warden_count = sum(
            1
            for comp in team_complaints
            if int(getattr(comp, "assign_escalation_level", 0) or 0) >= 2
        )

        team_stats = {
            "total_assigned_this_month": total_assigned_this_month,
            "avg_time_to_assign": avg_time_to_assign,
            "overdue_now": overdue_now,
            "escalations_to_backup_count": escalations_to_backup_count,
            "escalations_to_warden_count": escalations_to_warden_count,
            "accepted": sum(s["accepted"] for s in stats),
            "auto_assigned": sum(s["auto_assigned"] for s in stats),
            "in_progress": sum(s["in_progress"] for s in stats),
            "waiting_for_parts": sum(s["waiting_for_parts"] for s in stats),
            "completed": sum(s["completed"] for s in stats),
            "on_time": sum(s["on_time"] for s in stats),
            "late": sum(s["late"] for s in stats),
        }

        if user_role == "employee":
            return {
                "worker": stats[0] if stats else None,
                **(stats[0] if stats else {}),
            }

        if user_role == "coordinator":
            return {
                "coordinator": stats[0] if stats else None,
                "team_totals": team_stats,
                "team_stats": team_stats,
                "coordinators": stats,
                "members": stats,
            }

        return stats

    def find_least_loaded_coordinator(self, location_id, department_id):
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
        candidate_ids = []
        seen = set()
        for a in assignments + all_loc_assignments:
            cid = a.get("coordinator_id")
            if cid and cid not in seen:
                seen.add(cid)
                u = self.auth_service.get_user(cid)
                if (
                    u
                    and getattr(u, "active", False)
                    and not getattr(u, "is_deleted", False)
                    and getattr(u, "status", "Active") == "Active"
                ):
                    candidate_ids.append(cid)

        if not candidate_ids:
            return None
        if len(candidate_ids) == 1:
            return candidate_ids[0]

        counts = {cid: 0 for cid in candidate_ids}
        for c in self.list_all():
            if c.assigned_to in counts and c.status in SLA_ACTIVE_STATUSES:
                counts[c.assigned_to] += 1

        return min(counts.keys(), key=lambda k: counts[k])

    def analytics(self):
        complaints = self.list_all()
        status_counts = {}
        dept_counts = {}
        loc_counts = {}
        resolution_times = []

        auto_closed_count = 0
        escalated_count = 0
        reopened_count = 0
        unassigned_count = 0

        for complaint in complaints:
            status_counts[complaint.status] = status_counts.get(complaint.status, 0) + 1
            dept_counts[complaint.department_id] = (
                dept_counts.get(complaint.department_id, 0) + 1
            )
            loc_counts[complaint.location_id] = (
                loc_counts.get(complaint.location_id, 0) + 1
            )

            if complaint.auto_closed:
                auto_closed_count += 1
            if complaint.escalated:
                escalated_count += 1
            if complaint.reopen_count > 0:
                reopened_count += 1
            if not complaint.assigned_to:
                unassigned_count += 1

            if (
                complaint.status in (Complaint.CLOSED, Complaint.AUTO_CLOSED)
                or complaint.resolved_at
            ):
                try:
                    t_start = parse_date(complaint.created_at)
                    t_end = parse_date(complaint.resolved_at or complaint.updated_at)
                    if t_start and t_end:
                        diff = (t_end - t_start).total_seconds() / 3600.0
                        resolution_times.append(diff)
                except Exception:
                    pass

        avg_res_time = (
            sum(resolution_times) / len(resolution_times) if resolution_times else 0.0
        )

        return {
            "total": len(complaints),
            "by_status": status_counts,
            "auto_closed": auto_closed_count,
            "escalated": escalated_count,
            "reopened": reopened_count,
            "unassigned": unassigned_count,
            "average_resolution_time": round(avg_res_time, 2),
            "by_department": dept_counts,
            "by_location": loc_counts,
        }
