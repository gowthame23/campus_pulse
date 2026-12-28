import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { AlertTriangle, Clock, MapPin, Play, User } from "lucide-react";
import Badge from "../Badge.jsx";
import Button from "../Button.jsx";
import EmptyState from "../EmptyState.jsx";
import { getLocationName } from "../../hooks/useCoordinatorDashboard.js";
import { formatDate } from "../../utils/dateFormatter.js";
import {
  getPriorityLabel,
  getPriorityTone,
  getStatusLabel,
  getStatusTone,
} from "../../utils/statusColor.js";

function AssignCountdownBadge({ complaint, t }) {
  const priority = complaint.priority || "Medium";
  const priorityLabel = getPriorityLabel(priority, t);
  const hours = { Critical: 0.5, High: 2, Medium: 4, Low: 8 }[priority] || 4;
  const start = new Date(
    complaint.awaiting_assign_since || complaint.created_at || Date.now(),
  ).getTime();
  const deadlineMs = start + hours * 3600 * 1000;
  const diff = deadlineMs - Date.now();
  const isOverdue = diff <= 0;
  const absDiff = Math.abs(diff);
  const m = Math.floor(absDiff / (1000 * 60));
  const h = Math.floor(m / 60);
  const remM = m % 60;
  const timeStr = h > 0 ? `${h}h ${remM}m` : `${remM}m`;

  if (isOverdue) {
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded text-xs font-bold bg-rose-100 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300 border border-rose-300 dark:border-rose-800 animate-pulse">
        <AlertTriangle className="h-3.5 w-3.5" />
        {t("coordinator.badge_overdue", {
          priority: priorityLabel,
          time: timeStr,
        })}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded text-xs font-bold bg-amber-100 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300 border border-amber-300 dark:border-amber-800">
      <Clock className="h-3.5 w-3.5" />
      {t("coordinator.badge_left", {
        priority: priorityLabel,
        time: timeStr,
      })}
    </span>
  );
}

export function CoordinatorToAssignTab({
  t,
  reload,
  toAssignComplaints,
  locations,
  handleStartWork,
  navigate,
}) {
  return (
    <motion.div
      key="to_assign"
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.18 }}
      className="p-5 space-y-4"
    >
      <div className="flex items-center justify-between pb-2">
        <span className="text-xs text-slate-500 font-medium">
          {t(
            "coordinator.to_assign_subtitle",
            "Complaints waiting for assignment, sorted by deadline (soonest first).",
          )}
        </span>
        <Button size="sm" variant="ghost" onClick={reload} className="text-xs">
          {t("coordinator.refresh_queue", "Refresh Queue")}
        </Button>
      </div>

      {toAssignComplaints.length === 0 ? (
        <EmptyState
          title={t("coordinator.all_assigned_title", "All Complaints Assigned")}
          description={t(
            "coordinator.all_assigned_desc",
            "Your team's intake queue is completely clear! No complaints are currently waiting to be assigned.",
          )}
        />
      ) : (
        <motion.div
          className="divide-y divide-slate-100 dark:divide-slate-800"
          initial="hidden"
          animate="show"
          variants={{
            hidden: {},
            show: { transition: { staggerChildren: 0.04 } },
          }}
        >
          {toAssignComplaints.map((c) => (
            <motion.div
              key={c.complaint_id}
              variants={{
                hidden: { opacity: 0, y: 8 },
                show: { opacity: 1, y: 0 },
              }}
              className="py-4 first:pt-0 last:pb-0 flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-3 rounded-xl hover:bg-slate-50/50 dark:hover:bg-slate-900/30 transition-colors"
            >
              <div className="space-y-1.5 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <Link
                    to={`/complaints/${c.complaint_id}`}
                    className="text-sm font-bold text-slate-900 dark:text-slate-100 hover:text-blue-600 transition-colors"
                  >
                    {c.title || c.category}
                  </Link>
                  <Badge tone={getPriorityTone(c.priority)}>
                    {getPriorityLabel(c.priority, t)}
                  </Badge>
                  <AssignCountdownBadge complaint={c} t={t} />
                </div>

                {c.description && (
                  <p className="text-xs text-slate-500 line-clamp-1">
                    {c.description}
                  </p>
                )}

                <div className="flex flex-wrap items-center gap-3 text-xs text-slate-400">
                  <span className="flex items-center gap-1">
                    <MapPin className="h-3.5 w-3.5" />
                    {getLocationName(c.location_id, locations)}
                    {c.exact_spot ? ` • ${c.exact_spot}` : ""}
                  </span>
                  <span>•</span>
                  <span>
                    {t("coordinator.filed", "Filed")} {formatDate(c.created_at)}
                  </span>
                  {c.returned_reason && (
                    <>
                      <span>•</span>
                      <span className="text-rose-600 font-semibold">
                        {t("coordinator.returned", "Returned:")}{" "}
                        {c.returned_reason}
                      </span>
                    </>
                  )}
                </div>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                <Button
                  size="md"
                  variant="primary"
                  onClick={() => handleStartWork(c)}
                  className="bg-blue-600 hover:bg-blue-700 text-white font-extrabold text-xs flex items-center gap-1.5 shadow-sm py-2 px-4 rounded-xl"
                >
                  <Play className="h-4 w-4" />
                  Start
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => navigate(`/complaints/${c.complaint_id}`)}
                  className="text-xs"
                >
                  {t("coordinator.details", "Details")}
                </Button>
              </div>
            </motion.div>
          ))}
        </motion.div>
      )}
    </motion.div>
  );
}

export function CoordinatorTeamBoardTab({
  t,
  reload,
  teamBoardComplaints,
  locations,
  setAssignModalComplaint,
  handleOpenResolveModal,
  navigate,
}) {
  return (
    <motion.div
      key="team_board"
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.18 }}
      className="p-5 space-y-4"
    >
      <div className="flex items-center justify-between pb-2">
        <span className="text-xs text-slate-500 font-medium">
          {t(
            "coordinator.team_board_subtitle",
            "Active jobs across the team with assigned worker and status.",
          )}
        </span>
        <Button size="sm" variant="ghost" onClick={reload} className="text-xs">
          {t("coordinator.refresh_board", "Refresh Board")}
        </Button>
      </div>

      {teamBoardComplaints.length === 0 ? (
        <EmptyState
          title={t(
            "coordinator.no_active_jobs_title",
            "No Active Jobs on Board",
          )}
          description={t(
            "coordinator.no_active_jobs_desc",
            "No open jobs currently assigned across the team.",
          )}
        />
      ) : (
        <motion.div
          className="divide-y divide-slate-100 dark:divide-slate-800"
          initial="hidden"
          animate="show"
          variants={{
            hidden: {},
            show: { transition: { staggerChildren: 0.04 } },
          }}
        >
          {teamBoardComplaints.map((c) => (
            <motion.div
              key={c.complaint_id}
              variants={{
                hidden: { opacity: 0, y: 8 },
                show: { opacity: 1, y: 0 },
              }}
              className="py-4 first:pt-0 last:pb-0 flex flex-col lg:flex-row lg:items-center justify-between gap-4 p-3 rounded-xl hover:bg-slate-50/50 dark:hover:bg-slate-900/30 transition-colors"
            >
              <div className="space-y-1.5 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <Link
                    to={`/complaints/${c.complaint_id}`}
                    className="text-sm font-bold text-slate-900 dark:text-slate-100 hover:text-blue-600 transition-colors"
                  >
                    {c.title || c.category}
                  </Link>
                  <Badge tone={getPriorityTone(c.priority)}>
                    {getPriorityLabel(c.priority, t)}
                  </Badge>
                  <Badge tone={getStatusTone(c.status)}>
                    {getStatusLabel(c.status, t)}
                  </Badge>
                  {c.assignee_on_leave_flag && (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-bold bg-amber-100 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300 border border-amber-300">
                      {t("coordinator.assignee_on_leave", "Assignee on leave")}
                    </span>
                  )}
                  {c.assignee_removed_flag && (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-bold bg-rose-100 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300 border border-rose-300">
                      {t(
                        "coordinator.assignee_removed",
                        "Assignee removed — reassign",
                      )}
                    </span>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500">
                  <span className="flex items-center gap-1 font-semibold text-slate-800 dark:text-slate-200">
                    <User className="h-3.5 w-3.5 text-blue-500" />
                    {t("coordinator.worker", "Worker:")} {c.assigned_to}
                  </span>
                  <span>•</span>
                  <span className="flex items-center gap-1">
                    <MapPin className="h-3.5 w-3.5" />
                    {getLocationName(c.location_id, locations)}
                  </span>
                  {c.sla_deadline && (
                    <>
                      <span>•</span>
                      <span className="flex items-center gap-1">
                        <Clock className="h-3.5 w-3.5 text-slate-400" />
                        {t("employee.sla", "SLA:")} {formatDate(c.sla_deadline)}
                      </span>
                    </>
                  )}
                </div>
              </div>

              <div className="flex items-center gap-2 shrink-0 flex-wrap">
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => setAssignModalComplaint(c)}
                  className="text-xs font-semibold"
                >
                  {t("coordinator.reassign", "Reassign")}
                </Button>
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => handleOpenResolveModal(c)}
                  className="text-xs"
                >
                  {t("coordinator.mark_done_behalf", "Mark Done on Behalf")}
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => navigate(`/complaints/${c.complaint_id}`)}
                  className="text-xs"
                >
                  {t("coordinator.details", "Details")}
                </Button>
              </div>
            </motion.div>
          ))}
        </motion.div>
      )}
    </motion.div>
  );
}
