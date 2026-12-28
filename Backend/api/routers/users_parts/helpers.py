from fastapi import HTTPException, status
from api.schemas import user_to_response


def _hide_super_admin(target_user, current_user):
    """The platform Super Admin is invisible to institution roles."""
    if (
        target_user
        and target_user.role == "super_admin"
        and current_user.role != "super_admin"
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found."
        )


def _enrich_user_response(user, auth_service, all_locs, all_depts):
    d = user_to_response(user)
    if d.get("location_id") and d["location_id"] in all_locs:
        d["location_name"] = all_locs[d["location_id"]]
    if d.get("department_id") and d["department_id"] in all_depts:
        d["department_name"] = all_depts[d["department_id"]]

    u_role = (user.role or "").lower()
    if u_role == "app_manager":
        mgr_locs = auth_service.get_app_manager_locations(user.user_id)
        d["assigned_locations"] = [l.location_id for l in mgr_locs]
        d["assigned_location_names"] = [l.name for l in mgr_locs]
    elif u_role == "location_in_charge":
        warden_locs = auth_service.get_warden_locations(user.user_id)
        d["assigned_locations"] = [l.location_id for l in warden_locs]
        d["assigned_location_names"] = [l.name for l in warden_locs]
    elif u_role in ("coordinator", "employee"):
        coord_asgns = (
            auth_service.list_coordinator_assignments(coordinator_id=user.user_id) or []
        )
        assigned_dept_ids = []
        assigned_dept_names = []
        for a in coord_asgns:
            did = a["department_id"]
            if did not in assigned_dept_ids:
                assigned_dept_ids.append(did)
                assigned_dept_names.append(all_depts.get(did, did))

        if (
            getattr(user, "department_id", None)
            and user.department_id not in assigned_dept_ids
        ):
            assigned_dept_ids.append(user.department_id)
            assigned_dept_names.append(
                all_depts.get(user.department_id, user.department_id)
            )

        d["assigned_departments"] = assigned_dept_ids
        d["assigned_department_names"] = assigned_dept_names

        with auth_service._connect() as conn:
            coord_row = conn.execute(
                "SELECT department_id, name, 'Coordinator 1' as pos, 1 as slot FROM departments WHERE coordinator_id = ? "
                "UNION ALL "
                "SELECT department_id, name, 'Coordinator 2' as pos, 2 as slot FROM departments WHERE coordinator_2_id = ?",
                (user.user_id, user.user_id),
            ).fetchone()
            if coord_row:
                d["coordinator_position"] = f"{coord_row['pos']} ({coord_row['name']})"
                d["coordinator_department_id"] = coord_row["department_id"]
                d["coordinator_department_name"] = coord_row["name"]
                d["coordinator_slot"] = coord_row["slot"]
            m_cnt = conn.execute(
                "SELECT COUNT(*) FROM employee_work_memberships WHERE user_id = ?",
                (user.user_id,),
            ).fetchone()[0]
            d["work_memberships_count"] = m_cnt

            dept_rows = conn.execute(
                "SELECT DISTINCT d.department_id, d.name "
                "FROM employee_work_memberships ewm "
                "JOIN departments d ON ewm.department_id = d.department_id "
                "WHERE ewm.user_id = ?",
                (user.user_id,),
            ).fetchall()
            for dr in dept_rows:
                if dr["department_id"] not in d["assigned_departments"]:
                    d["assigned_departments"].append(dr["department_id"])
                    d["assigned_department_names"].append(dr["name"])
    return d
