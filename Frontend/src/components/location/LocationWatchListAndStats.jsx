import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { Award, CheckCircle2, Shield } from "lucide-react";
import Badge from "../Badge.jsx";
import Button from "../Button.jsx";
import Loader from "../Loader.jsx";
import { formatDate } from "../../utils/dateFormatter.js";
import { getPriorityTone, getStatusTone } from "../../utils/statusColor.js";

const listStagger = {
  hidden: {},
  show: { transition: { staggerChildren: 0.05 } },
};
const listItem = { hidden: { opacity: 0, y: 8 }, show: { opacity: 1, y: 0 } };

export default function LocationWatchListAndStats({
  watchListComplaints,
  teams,
  filterLeaveOnly,
  setFilterLeaveOnly,
  reload,
  setAssignModalComplaint,
  navigate,
  loadingStats,
  coordinatorStats,
}) {
  return (
    <>
      <div className="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-[#111827] shadow-xs overflow-hidden">
        <div className="p-4 sm:p-5 border-b border-slate-100 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/30 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-blue-100 dark:bg-blue-900/50 text-blue-700 dark:text-blue-300">
              <Shield className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-slate-900 dark:text-slate-100">
                Facility Watch List ({watchListComplaints.length})
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Active issues across your facility showing team and assigned
                worker.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <label className="flex items-center gap-1.5 text-xs font-semibold text-slate-700 dark:text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={filterLeaveOnly}
                onChange={(e) => setFilterLeaveOnly(e.target.checked)}
                className="rounded text-blue-600"
              />
              Filter: Assignee on leave
            </label>
            <Button
              size="sm"
              variant="ghost"
              onClick={reload}
              className="text-xs"
            >
              Refresh
            </Button>
          </div>
        </div>

        <div className="p-5">
          {watchListComplaints.length === 0 ? (
            <div className="py-8 text-center text-slate-400 dark:text-slate-500">
              <CheckCircle2 className="h-8 w-8 mx-auto mb-2 text-emerald-500 opacity-80" />
              <p className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                No active complaints
              </p>
              <p className="text-[11px] text-slate-400 mt-0.5">
                All facility complaints have been resolved.
              </p>
            </div>
          ) : (
            <motion.div
              className="space-y-3"
              initial="hidden"
              animate="show"
              variants={listStagger}
            >
              {watchListComplaints.map((c) => {
                const team = teams.find((t) => t.team_id === c.team_id);
                const canWardenAssign =
                  Number(c.assign_escalation_level || 0) >= 2 ||
                  !c.team_id ||
                  !c.assigned_to;

                return (
                  <motion.div
                    key={c.complaint_id}
                    variants={listItem}
                    whileHover={{ y: -2 }}
                    className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:border-slate-300 dark:hover:border-slate-700 transition"
                  >
                    <div className="space-y-1 min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <Link
                          to={`/complaints/${c.complaint_id}`}
                          className="text-sm font-bold text-slate-900 dark:text-slate-100 hover:text-primary transition-colors"
                        >
                          {c.title || c.category}
                        </Link>
                        <Badge tone={getPriorityTone(c.priority)}>
                          {c.priority || "Medium"}
                        </Badge>
                        <Badge tone={getStatusTone(c.status)}>{c.status}</Badge>
                        {c.assignee_on_leave_flag && (
                          <span className="px-2 py-0.5 rounded text-[11px] font-bold bg-amber-100 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300 border border-amber-300">
                            Assignee on leave
                          </span>
                        )}
                      </div>

                      <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500">
                        <span className="font-semibold text-slate-700 dark:text-slate-300">
                          Team:{" "}
                          {c.team_name || team?.name || "General Maintenance"}
                        </span>
                        <span>•</span>
                        <span>Worker: {c.assigned_to || "Unassigned"}</span>
                        {c.sla_deadline && (
                          <>
                            <span>•</span>
                            <span>SLA: {formatDate(c.sla_deadline)}</span>
                          </>
                        )}
                      </div>
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      {canWardenAssign && (
                        <Button
                          size="sm"
                          variant="primary"
                          onClick={() => setAssignModalComplaint(c)}
                          className="font-bold text-xs"
                        >
                          Assign
                        </Button>
                      )}
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() =>
                          navigate(`/complaints/${c.complaint_id}`)
                        }
                        className="text-xs"
                      >
                        View
                      </Button>
                    </div>
                  </motion.div>
                );
              })}
            </motion.div>
          )}
        </div>
      </div>

      <div className="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-[#101726] p-5 shadow-xs space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
          <div className="flex items-center gap-2">
            <Award className="h-4 w-4 text-primary" />
            <h2 className="text-xs font-bold uppercase tracking-wider text-slate-900 dark:text-slate-100">
              Coordinator Performance & Operational Metrics
            </h2>
          </div>
          <span className="text-[11px] text-slate-400">
            30-day turnaround performance
          </span>
        </div>

        {loadingStats ? (
          <Loader
            label="Loading coordinator statistics..."
            variant="skeleton"
          />
        ) : coordinatorStats.length === 0 ? (
          <p className="text-xs text-slate-400 py-4 text-center">
            No coordinator performance metrics recorded yet.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead>
                <tr className="border-b border-slate-100 dark:border-slate-800 text-[10px] font-bold uppercase text-slate-400">
                  <th className="py-2.5 px-3">Coordinator</th>
                  <th className="py-2.5 px-3 text-center">Assigned</th>
                  <th className="py-2.5 px-3 text-center">In Progress</th>
                  <th className="py-2.5 px-3 text-center">Resolved (30d)</th>
                  <th className="py-2.5 px-3 text-center">
                    Avg Resolution Time
                  </th>
                  <th className="py-2.5 px-3 text-center">Reopen Rate</th>
                  <th className="py-2.5 px-3 text-center">Overdue</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
                {coordinatorStats.map((cs) => (
                  <tr
                    key={cs.coordinator_id}
                    className="hover:bg-slate-50/50 dark:hover:bg-slate-900/30"
                  >
                    <td className="py-2.5 px-3 font-medium text-slate-900 dark:text-slate-100">
                      <div>{cs.name}</div>
                      <div className="text-[10px] text-slate-400 font-mono">
                        {cs.email}
                      </div>
                    </td>
                    <td className="py-2.5 px-3 text-center font-semibold text-slate-700 dark:text-slate-300">
                      {cs.assigned_count}
                    </td>
                    <td className="py-2.5 px-3 text-center font-semibold text-blue-600 dark:text-blue-400">
                      {cs.in_progress_count}
                    </td>
                    <td className="py-2.5 px-3 text-center font-semibold text-emerald-600 dark:text-emerald-400">
                      {cs.resolved_last_30_days}
                    </td>
                    <td className="py-2.5 px-3 text-center font-mono">
                      {cs.avg_resolution_hours
                        ? `${cs.avg_resolution_hours}h`
                        : "N/A"}
                    </td>
                    <td className="py-2.5 px-3 text-center font-mono">
                      <span
                        className={
                          cs.reopen_rate > 10
                            ? "text-rose-600 font-bold"
                            : "text-slate-600 dark:text-slate-300"
                        }
                      >
                        {cs.reopen_rate}%
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-center font-bold">
                      <span
                        className={
                          cs.overdue_count > 0
                            ? "text-rose-600"
                            : "text-slate-400"
                        }
                      >
                        {cs.overdue_count}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
