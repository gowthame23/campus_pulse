import { motion } from "framer-motion";
import { Key } from "lucide-react";
import Button from "../Button.jsx";
import EmptyState from "../EmptyState.jsx";

export default function CoordinatorWorkforceTab({
  t,
  loadAllTeamMembers,
  loadingMembers,
  teamMembersList,
  handleResetWorkerPassword,
}) {
  return (
    <motion.div
      key="team_members"
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.18 }}
      className="p-5 space-y-4"
    >
      <div className="flex items-center justify-between pb-2 border-b border-slate-100 dark:border-slate-800">
        <div>
          <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100">
            {t("coordinator.workforce_title", "Team Members & Workforce")}
          </h3>
          <p className="text-xs text-slate-500">
            {t(
              "coordinator.workforce_subtitle",
              "Manage worker accounts, coverage, and reset temporary passwords for in-person handoff.",
            )}
          </p>
        </div>
        <Button
          size="sm"
          variant="ghost"
          onClick={loadAllTeamMembers}
          className="text-xs"
        >
          {t("coordinator.refresh_workforce", "Refresh Workforce")}
        </Button>
      </div>

      {loadingMembers ? (
        <div className="p-8 text-center text-xs text-slate-500">
          {t("coordinator.loading_workforce", "Loading team workforce...")}
        </div>
      ) : teamMembersList.length === 0 ? (
        <EmptyState
          title={t("coordinator.no_workers_title", "No Workers Assigned")}
          description={t(
            "coordinator.no_workers_desc",
            "No employees currently assigned to this department.",
          )}
        />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 dark:bg-slate-800/60 text-slate-500 font-bold border-y border-slate-200 dark:border-slate-700">
              <tr>
                <th className="py-2.5 px-3">
                  {t("coordinator.col_member", "Name")}
                </th>
                <th className="py-2.5 px-3">
                  {t("coordinator.col_role", "Role")}
                </th>
                <th className="py-2.5 px-3">
                  {t("coordinator.col_phone", "Phone")}
                </th>
                <th className="py-2.5 px-3">Department / Assigned Scope</th>
                <th className="py-2.5 px-3">
                  {t("coordinator.col_status", "Status")}
                </th>
                <th className="py-2.5 px-3 text-right">
                  {t("coordinator.col_actions", "Actions")}
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {teamMembersList.map((m) => (
                <tr
                  key={m.user_id}
                  className="hover:bg-slate-50/50 dark:hover:bg-slate-800/30"
                >
                  <td className="py-3 px-3 font-bold text-slate-900 dark:text-slate-100">
                    {m.name}
                  </td>
                  <td className="py-3 px-3 text-slate-600 dark:text-slate-300">
                    {t("roles.employee", "Employee")}
                  </td>
                  <td className="py-3 px-3 text-slate-700 dark:text-slate-300 font-mono">
                    {m.phone || "—"}
                  </td>
                  <td className="py-3 px-3 text-slate-500">
                    {(m.memberships || [])
                      .map((x) => `${x.department_name} @ ${x.location_name}`)
                      .join(", ") ||
                      m.department_id ||
                      "Campus Maintenance"}
                  </td>
                  <td className="py-3 px-3">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        m.on_leave
                          ? "bg-amber-100 text-amber-800"
                          : "bg-emerald-100 text-emerald-800"
                      }`}
                    >
                      {m.on_leave
                        ? t("coordinator.status_on_leave", "On Leave")
                        : t("coordinator.status_available", "Available")}
                    </span>
                  </td>
                  <td className="py-3 px-3 text-right">
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => handleResetWorkerPassword(m)}
                      className="text-xs font-bold border-amber-300 text-amber-700 dark:border-amber-800 dark:text-amber-300 hover:bg-amber-50 dark:hover:bg-amber-950/40"
                      title={t(
                        "coordinator.title_reset_slip",
                        "Generate and print login slip with CP-XXXX temporary password",
                      )}
                    >
                      <Key className="h-3.5 w-3.5 mr-1 text-amber-600" />
                      {t(
                        "coordinator.btn_reset_pwd_slip",
                        "Reset Password Slip",
                      )}
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </motion.div>
  );
}
