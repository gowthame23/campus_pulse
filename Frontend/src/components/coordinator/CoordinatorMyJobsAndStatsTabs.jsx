import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Check,
  FileText,
  MapPin,
  MoreVertical,
  Navigation,
  Pause,
  Play,
  RotateCcw,
} from "lucide-react";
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

export function CoordinatorMyJobsTab({
  t,
  reload,
  myJobs,
  locations,
  openMenuComplaintId,
  setOpenMenuComplaintId,
  handleStartWork,
  handleDoneWork,
  presetNotes,
  handlePresetNote,
  setSelectedComplaint,
  setShowPartsModal,
  setShowWrongLocModal,
  setShowReturnModal,
}) {
  return (
    <motion.div
      key="my_jobs"
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.18 }}
      className="p-5 space-y-4"
    >
      <div className="flex items-center justify-between pb-2">
        <span className="text-xs text-slate-500 font-medium">
          {t(
            "coordinator.my_jobs_subtitle",
            "Jobs assigned to you directly. Fast execution with big Mark Done button.",
          )}
        </span>
        <Button size="sm" variant="ghost" onClick={reload} className="text-xs">
          {t("coordinator.refresh_my_jobs", "Refresh My Jobs")}
        </Button>
      </div>

      {myJobs.length === 0 ? (
        <EmptyState
          title={t(
            "coordinator.no_personal_jobs_title",
            "No Personal Assignments",
          )}
          description={t(
            "coordinator.no_personal_jobs_desc",
            "You currently have no jobs assigned to yourself. You can assign complaints to yourself from the 'To assign' queue.",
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
          {myJobs.map((c) => {
            const isMenuOpen = openMenuComplaintId === c.complaint_id;
            return (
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
                    </span>
                    <span>•</span>
                    <span>
                      {t("coordinator.assigned_date", "Assigned")}{" "}
                      {c.assigned_at ? formatDate(c.assigned_at) : "Recently"}
                    </span>
                  </div>
                </div>

                <div className="flex items-center gap-2.5 shrink-0 flex-wrap relative">
                  {c.status === "Complaint Raised" ||
                  c.status === "Starred" ||
                  c.status === "Submitted" ? (
                    <Button
                      size="md"
                      variant="primary"
                      onClick={() => handleStartWork(c)}
                      className="bg-blue-600 hover:bg-blue-700 text-white font-extrabold text-xs flex items-center gap-1.5 shadow-sm py-2 px-4 rounded-xl"
                    >
                      <Play className="h-4 w-4" />
                      Start
                    </Button>
                  ) : c.status === "Going On" ||
                    c.status === "In Progress" ||
                    c.status === "Assigned" ? (
                    <Button
                      size="md"
                      variant="success"
                      onClick={() => handleDoneWork(c)}
                      className="bg-emerald-600 hover:bg-emerald-700 text-white font-extrabold text-xs flex items-center gap-1.5 shadow-sm py-2 px-5 rounded-xl"
                    >
                      <Check className="h-4 w-4" />
                      Done
                    </Button>
                  ) : (
                    <span className="text-xs font-bold text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 px-3 py-1.5 rounded-xl border border-emerald-200 dark:border-emerald-800">
                      Fixed
                    </span>
                  )}

                  <div className="relative">
                    <button
                      type="button"
                      onClick={() =>
                        setOpenMenuComplaintId(
                          isMenuOpen ? null : c.complaint_id,
                        )
                      }
                      className="p-2 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition"
                    >
                      <MoreVertical className="h-5 w-5" />
                    </button>

                    {isMenuOpen && (
                      <div className="absolute right-0 mt-1 w-52 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-xl z-20 py-1 text-xs">
                        <div className="px-3 py-1 text-[10px] font-semibold text-slate-400 uppercase">
                          {t("employee.preset_notes", "Preset Notes")}
                        </div>
                        {presetNotes.map((preset) => (
                          <button
                            key={preset.code}
                            type="button"
                            onClick={() => handlePresetNote(c, preset)}
                            className="w-full px-3 py-1.5 text-left flex items-center gap-2 hover:bg-slate-100 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300"
                          >
                            <FileText className="h-3 w-3 text-blue-500" />
                            {preset.label}
                          </button>
                        ))}

                        <div className="border-t border-slate-100 dark:border-slate-700 my-1" />

                        <button
                          type="button"
                          onClick={() => {
                            setOpenMenuComplaintId(null);
                            setSelectedComplaint(c);
                            setShowPartsModal(true);
                          }}
                          className="w-full px-3 py-2 text-left flex items-center gap-2 hover:bg-slate-100 dark:hover:bg-slate-700 text-slate-800 dark:text-slate-200"
                        >
                          <Pause className="h-3.5 w-3.5 text-amber-500" />
                          {t("employee.waiting_parts", "Waiting for parts")}
                        </button>

                        <button
                          type="button"
                          onClick={() => {
                            setOpenMenuComplaintId(null);
                            setSelectedComplaint(c);
                            setShowWrongLocModal(true);
                          }}
                          className="w-full px-3 py-2 text-left flex items-center gap-2 hover:bg-slate-100 dark:hover:bg-slate-700 text-slate-800 dark:text-slate-200"
                        >
                          <Navigation className="h-3.5 w-3.5 text-indigo-500" />
                          {t("employee.wrong_location", "Wrong location")}
                        </button>

                        <button
                          type="button"
                          onClick={() => {
                            setOpenMenuComplaintId(null);
                            setSelectedComplaint(c);
                            setShowReturnModal(true);
                          }}
                          className="w-full px-3 py-2 text-left flex items-center gap-2 hover:bg-slate-100 dark:hover:bg-slate-700 text-rose-600 dark:text-rose-400"
                        >
                          <RotateCcw className="h-3.5 w-3.5" />
                          {t("coordinator.return_to_queue", "Return to queue")}
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              </motion.div>
            );
          })}
        </motion.div>
      )}
    </motion.div>
  );
}

export function CoordinatorStatsTab({ t, stats, myJobs }) {
  return (
    <motion.div
      key="stats"
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.18 }}
      className="p-5 space-y-6"
    >
      <div>
        <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider mb-3">
          {t("coordinator.team_stats_title", "Team Stats (This Month)")}
        </h3>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="bg-slate-50 dark:bg-slate-800/50 rounded-xl p-4 border border-slate-200 dark:border-slate-700">
            <div className="text-xs text-slate-500">
              {t("coordinator.stat_total_assigned", "Total Assigned")}
            </div>
            <div className="text-2xl font-black text-slate-900 dark:text-slate-100 mt-1">
              {stats?.team_stats?.total_assigned_this_month ?? 0}
            </div>
          </div>
          <div className="bg-slate-50 dark:bg-slate-800/50 rounded-xl p-4 border border-slate-200 dark:border-slate-700">
            <div className="text-xs text-slate-500">
              {t("coordinator.stat_avg_assign_time", "Avg Time to Assign")}
            </div>
            <div className="text-2xl font-black text-blue-600 mt-1">
              {stats?.team_stats?.avg_time_to_assign
                ? `${stats.team_stats.avg_time_to_assign}h`
                : "N/A"}
            </div>
          </div>
          <div className="bg-slate-50 dark:bg-slate-800/50 rounded-xl p-4 border border-slate-200 dark:border-slate-700">
            <div className="text-xs text-slate-500">
              {t("coordinator.stat_overdue_now", "Overdue Now")}
            </div>
            <div className="text-2xl font-black text-rose-600 mt-1">
              {stats?.team_stats?.overdue_now ?? 0}
            </div>
          </div>
          <div className="bg-slate-50 dark:bg-slate-800/50 rounded-xl p-4 border border-slate-200 dark:border-slate-700">
            <div className="text-xs text-slate-500">
              {t("coordinator.stat_escalated", "Escalated to Backup / Warden")}
            </div>
            <div className="text-2xl font-black text-amber-600 mt-1">
              {(stats?.team_stats?.escalations_to_backup_count ?? 0) +
                (stats?.team_stats?.escalations_to_warden_count ?? 0)}
            </div>
          </div>
        </div>
      </div>

      <div>
        <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider mb-3">
          {t("coordinator.my_worker_stats", "My Worker Stats (Personal)")}
        </h3>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="bg-slate-50 dark:bg-slate-800/50 rounded-xl p-4 border border-slate-200 dark:border-slate-700">
            <div className="text-xs text-slate-500">
              {t("employee.stats_open_jobs", "Open Jobs")}
            </div>
            <div className="text-2xl font-black text-slate-900 dark:text-slate-100 mt-1">
              {stats?.worker_stats?.open_jobs ?? myJobs.length}
            </div>
          </div>
          <div className="bg-slate-50 dark:bg-slate-800/50 rounded-xl p-4 border border-slate-200 dark:border-slate-700">
            <div className="text-xs text-slate-500">
              {t("employee.stats_completed_month", "Completed This Month")}
            </div>
            <div className="text-2xl font-black text-emerald-600 mt-1">
              {stats?.worker_stats?.completed_this_month ?? 0}
            </div>
          </div>
          <div className="bg-slate-50 dark:bg-slate-800/50 rounded-xl p-4 border border-slate-200 dark:border-slate-700">
            <div className="text-xs text-slate-500">
              {t("coordinator.stat_avg_fix_time", "Avg Time to Fix")}
            </div>
            <div className="text-2xl font-black text-blue-600 mt-1">
              {stats?.worker_stats?.avg_time_to_fix
                ? `${stats.worker_stats.avg_time_to_fix}h`
                : "N/A"}
            </div>
          </div>
          <div className="bg-slate-50 dark:bg-slate-800/50 rounded-xl p-4 border border-slate-200 dark:border-slate-700">
            <div className="text-xs text-slate-500">
              {t("coordinator.stat_on_time_rate", "On-time Rate")}
            </div>
            <div className="text-2xl font-black text-indigo-600 mt-1">
              {stats?.worker_stats?.on_time_rate ?? 100}%
            </div>
          </div>
        </div>
      </div>
    </motion.div>
  );
}
