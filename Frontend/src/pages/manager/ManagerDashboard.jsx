import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  FileText,
  ArrowRight,
  AlertTriangle,
  TrendingUp,
  Users,
} from "lucide-react";
import Button from "../../components/Button.jsx";
import ActionPill from "../../components/ActionPill.jsx";
import EmptyState from "../../components/EmptyState.jsx";
import Loader from "../../components/Loader.jsx";
import StatCard from "../../components/StatCard.jsx";
import Toast from "../../components/Toast.jsx";
import SetupChecklistWidget from "../../components/SetupChecklistWidget.jsx";
import {
  ActivityAlertsPanel,
  AnnouncementsPanel,
  ComplaintOwnershipPanel,
  ReassignComplaintModal,
  listItem,
  listStagger,
} from "../../components/dashboard/OperationsPanels.jsx";
import { useAuth } from "../../context/AuthContext.jsx";
import { useLanguage } from "../../context/LanguageContext.jsx";
import { useOperationsDashboard } from "../../hooks/useOperationsDashboard.js";

export default function ManagerDashboard() {
  const { user } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();

  const [toastMessage, setToastMessage] = useState("");
  const [toastTone, setToastTone] = useState("success");

  // Complaint selected for the Reassign modal
  const [reassignTarget, setReassignTarget] = useState(null);

  const {
    loading,
    error,
    reload,
    complaints,
    announcements,
    notifications,
    locations,
    coordinators,
    activeProblems,
    overdueComplaints,
    setupGapsCount,
  } = useOperationsDashboard();

  const escalatedComplaints = useMemo(() => {
    return complaints.filter(
      (c) => c.priority === "Critical" || c.status === "Escalated",
    );
  }, [complaints]);

  const locationsCount = useMemo(() => {
    return locations.length || user?.assigned_locations?.length || 0;
  }, [locations, user]);

  // Toast after a reassignment; on success the dashboard data is reloaded.
  const showResult = (tone, message) => {
    setToastTone(tone);
    setToastMessage(message);
    if (tone === "success") reload();
  };

  if (loading)
    return <Loader label="Loading manager dashboard..." variant="skeleton" />;
  if (error)
    return <EmptyState title="Dashboard Unavailable" description={error} />;

  return (
    <div className="space-y-6">
      {/* Toast Notification */}
      {toastMessage && (
        <Toast
          message={toastMessage}
          tone={toastTone}
          onClose={() => setToastMessage("")}
        />
      )}

      {/* Header Section */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            Good morning, {user?.name || "Manager"}
          </h1>
          <p className="text-xs font-normal text-slate-500 dark:text-slate-400 mt-1">
            Operations & Service Level Oversight • {complaints.length} campus
            complaints monitored
          </p>
        </div>
        <div className="flex items-center gap-2.5 shrink-0 flex-wrap">
          <Button
            onClick={() => navigate("/coordinators/performance")}
            variant="outline"
            size="md"
            className="font-medium shrink-0 flex items-center gap-1.5"
          >
            <TrendingUp className="h-4 w-4" />
            Coordinator Stats
          </Button>
          <Button
            onClick={() => navigate("/admin/departments")}
            variant="outline"
            size="md"
            className="font-medium shrink-0"
          >
            Coverage Gaps
          </Button>
        </div>
      </div>

      {/* Main Action Pills Block (Max 4) */}
      <motion.div
        className="grid grid-cols-1 sm:grid-cols-3 gap-2 sm:gap-3"
        initial="hidden"
        animate="show"
        variants={listStagger}
      >
        {[
          {
            icon: FileText,
            label: t("pills.all_complaints", "All complaints"),
            count: activeProblems.length,
            to: "/complaints",
            tone: "blue",
          },
          {
            icon: Users,
            label: t("pills.teams_setup", "Teams & setup"),
            count: setupGapsCount,
            to: "/admin/teams",
            tone: "purple",
          },
          {
            icon: TrendingUp,
            label: t("pills.reports", "Reports"),
            to: "/reports",
            tone: "purple",
          },
        ].map((pill) => (
          <motion.div key={pill.to} variants={listItem}>
            <ActionPill
              icon={pill.icon}
              label={pill.label}
              count={pill.count}
              to={pill.to}
              tone={pill.tone}
            />
          </motion.div>
        ))}
      </motion.div>

      {/* Setup Checklist (Part 3.4) */}
      <SetupChecklistWidget />

      {/* 4 Key Metrics Row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
        <StatCard
          label="Active Problems"
          value={activeProblems.length}
          subtext="Open campus issues"
          onClick={() =>
            navigate("/complaints", { state: { status: "active" } })
          }
        />
        <StatCard
          label="Overdue / SLA Risk"
          value={overdueComplaints.length}
          accent={overdueComplaints.length > 0}
          subtext={
            overdueComplaints.length > 0
              ? "Requires manager escalation"
              : "All within turnaround targets"
          }
          onClick={() => navigate("/complaints", { state: { sla: "Overdue" } })}
        />
        <StatCard
          label="Critical / Escalated"
          value={escalatedComplaints.length}
          accent={escalatedComplaints.length > 0}
          subtext="Urgent campus problems"
          onClick={() =>
            navigate("/complaints", { state: { status: "Escalated" } })
          }
        />
        <StatCard
          label="Campus Locations"
          value={locationsCount}
          subtext="Under management"
          onClick={() => navigate("/admin/locations")}
        />
      </div>

      {/* Overdue Alert Banner */}
      {(overdueComplaints.length > 0 || escalatedComplaints.length > 0) && (
        <div className="flex items-center justify-between gap-4 p-4 rounded-xl border border-rose-200/80 dark:border-rose-900/40 bg-rose-50/70 dark:bg-rose-950/20 text-rose-900 dark:text-rose-200 text-xs">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-rose-100 dark:bg-rose-900/50 text-rose-700 dark:text-rose-400 shrink-0">
              <AlertTriangle className="h-4 w-4" />
            </div>
            <div>
              <span className="font-semibold">
                SLA Alert: {overdueComplaints.length} overdue complaint(s)
                across campus.
              </span>
              <p className="text-[11px] text-rose-800/80 dark:text-rose-300/80 mt-0.5">
                Reassign coordinators or adjust priorities to maintain SLA
                compliance.
              </p>
            </div>
          </div>
          <Button
            size="sm"
            variant="outline"
            onClick={() =>
              navigate("/complaints", { state: { sla: "Overdue" } })
            }
            className="!h-8 text-xs font-semibold shrink-0 border-rose-300 dark:border-rose-800 text-rose-900 dark:text-rose-200 hover:bg-rose-100/60"
          >
            Review Overdue
            <ArrowRight className="h-3 w-3 ml-1" />
          </Button>
        </div>
      )}

      {/* Operational Workspace Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left Column: Notices & Live Alerts */}
        <div className="space-y-6">
          <AnnouncementsPanel
            title="Campus Announcements"
            announcements={announcements}
          />
          <ActivityAlertsPanel
            title="Activity Alerts"
            notifications={notifications}
          />
        </div>

        {/* Right Column: Complaint Ownership & Reassign */}
        <div className="space-y-6">
          <ComplaintOwnershipPanel
            title="Active Complaint Ownership & Triage"
            complaints={activeProblems}
            locations={locations}
            limit={8}
            onReassign={setReassignTarget}
          />
        </div>
      </div>

      {/* Reassign Modal */}
      {reassignTarget && (
        <ReassignComplaintModal
          complaint={reassignTarget}
          coordinators={coordinators}
          defaultReason="Managerial reassignment"
          onClose={() => setReassignTarget(null)}
          onDone={showResult}
        />
      )}
    </div>
  );
}
