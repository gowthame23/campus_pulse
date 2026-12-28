import { useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import {
  Calendar,
  CheckCircle2,
  Clock,
  RefreshCw,
  Shield,
  TrendingUp,
  Users,
  Wrench,
} from "lucide-react";
import ActionPill from "../../components/ActionPill.jsx";
import Button from "../../components/Button.jsx";
import PinnedEmergenciesBanner from "../../components/PinnedEmergenciesBanner.jsx";
import StatCard from "../../components/StatCard.jsx";
import Toast from "../../components/Toast.jsx";
import CoordinatorModals from "../../components/coordinator/CoordinatorModals.jsx";
import {
  CoordinatorMyJobsTab,
  CoordinatorStatsTab,
} from "../../components/coordinator/CoordinatorMyJobsAndStatsTabs.jsx";
import {
  CoordinatorTeamBoardTab,
  CoordinatorToAssignTab,
} from "../../components/coordinator/CoordinatorToAssignAndBoardTabs.jsx";
import CoordinatorWorkforceTab from "../../components/coordinator/CoordinatorWorkforceTab.jsx";
import { useCoordinatorDashboard } from "../../hooks/useCoordinatorDashboard.js";

export default function CoordinatorDashboard() {
  const navigate = useNavigate();
  const vm = useCoordinatorDashboard();
  const {
    user,
    t,
    activeTab,
    setActiveTab,
    toastMessage,
    setToastMessage,
    toastTone,
    setShowLeaveModal,
    loading,
    reload,
    leaves,
    stats,
    actingTeams,
    toAssignComplaints,
    teamBoardComplaints,
    myJobs,
  } = vm;

  return (
    <div className="space-y-6 max-w-6xl mx-auto pb-12">
      {toastMessage && (
        <Toast
          message={toastMessage}
          tone={toastTone}
          onClose={() => setToastMessage("")}
        />
      )}

      <PinnedEmergenciesBanner onActionDone={reload} />

      {actingTeams.map((tItem) => {
        const l = leaves.find((lev) => lev.user_id === tItem.coordinator_id);
        const leaveTo = l ? l.to_date : "return";
        return (
          <div
            key={tItem.team_id}
            className="p-4 rounded-2xl bg-amber-500/10 border-2 border-amber-500/40 text-amber-900 dark:text-amber-200 text-sm font-bold flex items-center justify-between gap-3 shadow-sm"
          >
            <div className="flex items-center gap-2.5">
              <Shield className="h-5 w-5 text-amber-600 shrink-0" />
              <span>
                {t("coordinator.acting_banner", {
                  name: tItem.name,
                  date: leaveTo,
                })}
              </span>
            </div>
            <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-amber-500/20 text-amber-800 dark:text-amber-200">
              {t("coordinator.active_coverage", "Active Coverage")}
            </span>
          </div>
        );
      })}

      <div className="bg-white dark:bg-slate-900 rounded-2xl p-4 sm:p-6 border border-slate-200 dark:border-slate-800 shadow-sm flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <div className="text-xl font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
            <Users className="h-5 w-5 text-blue-600" />
            {user?.name || t("roles.coordinator", "Coordinator")}
          </div>
          <div className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            {t("coordinator.department", "Department:")}{" "}
            <span className="font-semibold text-slate-800 dark:text-slate-200">
              {user?.department_name ||
                user?.department_id ||
                "Campus Maintenance"}
            </span>
          </div>
        </div>

        <div className="flex items-center gap-2 w-full sm:w-auto">
          <Button
            variant="secondary"
            className="flex-1 sm:flex-none flex items-center justify-center gap-1.5 text-xs font-semibold"
            onClick={() => setShowLeaveModal(true)}
          >
            <Calendar className="h-4 w-4 text-amber-500" />
            {t("coordinator.on_leave_btn", "I am on leave")}
          </Button>
          <Button
            variant="ghost"
            className="p-2"
            onClick={reload}
            title={t("common.refresh", "Refresh")}
          >
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          </Button>
        </div>
      </div>

      <motion.div
        className="grid grid-cols-1 sm:grid-cols-3 gap-2 sm:gap-3"
        initial="hidden"
        animate="show"
        variants={{
          hidden: {},
          show: { transition: { staggerChildren: 0.06 } },
        }}
      >
        {[
          {
            icon: Users,
            label: t("nav.workload", "Team Workload"),
            to: "/workload",
            tone: "indigo",
          },
          {
            icon: TrendingUp,
            label: t("coordinator.performance_btn", "Coordinator Stats"),
            to: "/coordinators/performance",
            tone: "purple",
          },
          {
            icon: CheckCircle2,
            label: t("nav.resolved", "Resolved Archive"),
            to: "/resolved",
            tone: "blue",
          },
        ].map((pill) => (
          <motion.div
            key={pill.to}
            variants={{
              hidden: { opacity: 0, y: 10 },
              show: { opacity: 1, y: 0 },
            }}
          >
            <ActionPill
              icon={pill.icon}
              label={pill.label}
              to={pill.to}
              tone={pill.tone}
            />
          </motion.div>
        ))}
      </motion.div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
        <StatCard
          label={t("coordinator.stat_to_assign", "To Assign")}
          value={toAssignComplaints.length}
          accent={toAssignComplaints.length > 0}
          subtext={t(
            "coordinator.stat_to_assign_sub",
            "Needs worker assignment",
          )}
          onClick={() => setActiveTab("to_assign")}
        />
        <StatCard
          label={t("coordinator.stat_team_board", "Team Board")}
          value={teamBoardComplaints.length}
          subtext={t(
            "coordinator.stat_team_board_sub",
            "Active jobs across team",
          )}
          onClick={() => setActiveTab("team_board")}
        />
        <StatCard
          label={t("coordinator.stat_my_jobs", "My Jobs")}
          value={myJobs.length}
          subtext={t("coordinator.stat_my_jobs_sub", "Assigned to me directly")}
          onClick={() => setActiveTab("my_jobs")}
        />
        <StatCard
          label={t("coordinator.stat_avg_assign_time", "Avg Time to Assign")}
          value={
            stats?.avg_time_to_assign ? `${stats.avg_time_to_assign}h` : "N/A"
          }
          subtext={t("coordinator.stat_avg_assign_sub", "Team responsiveness")}
          onClick={() => setActiveTab("stats")}
        />
      </div>

      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm overflow-hidden">
        <div className="flex border-b border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-900/50 overflow-x-auto max-w-full scrollbar-none">
          <button
            type="button"
            onClick={() => setActiveTab("to_assign")}
            className={`flex items-center gap-2 px-4 sm:px-6 py-3 sm:py-3.5 text-xs font-bold border-b-2 transition-all cursor-pointer whitespace-nowrap shrink-0 ${
              activeTab === "to_assign"
                ? "border-blue-600 text-blue-600 dark:text-blue-400 bg-white dark:bg-slate-900"
                : "border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200"
            }`}
          >
            <Clock className="h-4 w-4" />
            {t("coordinator.tab_to_assign", "To assign")}
            <span
              className={`px-2 py-0.5 text-[10px] rounded-full font-bold ${
                activeTab === "to_assign"
                  ? "bg-blue-600 text-white"
                  : "bg-slate-200 dark:bg-slate-800 text-slate-600 dark:text-slate-400"
              }`}
            >
              {toAssignComplaints.length}
            </span>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab("team_board")}
            className={`flex items-center gap-2 px-4 sm:px-6 py-3 sm:py-3.5 text-xs font-bold border-b-2 transition-all cursor-pointer whitespace-nowrap shrink-0 ${
              activeTab === "team_board"
                ? "border-blue-600 text-blue-600 dark:text-blue-400 bg-white dark:bg-slate-900"
                : "border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200"
            }`}
          >
            <Users className="h-4 w-4" />
            {t("coordinator.tab_team_board", "Department board")}
            <span
              className={`px-2 py-0.5 text-[10px] rounded-full font-bold ${
                activeTab === "team_board"
                  ? "bg-blue-600 text-white"
                  : "bg-slate-200 dark:bg-slate-800 text-slate-600 dark:text-slate-400"
              }`}
            >
              {teamBoardComplaints.length}
            </span>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab("my_jobs")}
            className={`flex items-center gap-2 px-4 sm:px-6 py-3 sm:py-3.5 text-xs font-bold border-b-2 transition-all cursor-pointer whitespace-nowrap shrink-0 ${
              activeTab === "my_jobs"
                ? "border-blue-600 text-blue-600 dark:text-blue-400 bg-white dark:bg-slate-900"
                : "border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200"
            }`}
          >
            <Wrench className="h-4 w-4" />
            {t("coordinator.tab_my_jobs", "My jobs")}
            <span
              className={`px-2 py-0.5 text-[10px] rounded-full font-bold ${
                activeTab === "my_jobs"
                  ? "bg-blue-600 text-white"
                  : "bg-slate-200 dark:bg-slate-800 text-slate-600 dark:text-slate-400"
              }`}
            >
              {myJobs.length}
            </span>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab("stats")}
            className={`flex items-center gap-2 px-4 sm:px-6 py-3 sm:py-3.5 text-xs font-bold border-b-2 transition-all cursor-pointer whitespace-nowrap shrink-0 ${
              activeTab === "stats"
                ? "border-blue-600 text-blue-600 dark:text-blue-400 bg-white dark:bg-slate-900"
                : "border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200"
            }`}
          >
            <TrendingUp className="h-4 w-4" />
            {t("coordinator.tab_stats", "Stats & Performance")}
          </button>

          <button
            type="button"
            onClick={() => setActiveTab("team_members")}
            className={`flex items-center gap-2 px-4 sm:px-6 py-3 sm:py-3.5 text-xs font-bold border-b-2 transition-all cursor-pointer whitespace-nowrap shrink-0 ${
              activeTab === "team_members"
                ? "border-blue-600 text-blue-600 dark:text-blue-400 bg-white dark:bg-slate-900"
                : "border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200"
            }`}
          >
            <Users className="h-4 w-4" />
            {t("coordinator.tab_workforce", "Staff Workforce")}
          </button>
        </div>

        <AnimatePresence>
          {activeTab === "to_assign" && (
            <CoordinatorToAssignTab {...vm} navigate={navigate} />
          )}
          {activeTab === "team_board" && (
            <CoordinatorTeamBoardTab {...vm} navigate={navigate} />
          )}
          {activeTab === "my_jobs" && <CoordinatorMyJobsTab {...vm} />}
          {activeTab === "stats" && <CoordinatorStatsTab {...vm} />}
          {activeTab === "team_members" && <CoordinatorWorkforceTab {...vm} />}
        </AnimatePresence>
      </div>

      <CoordinatorModals {...vm} />
    </div>
  );
}
