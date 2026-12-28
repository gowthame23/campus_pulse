import { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { FileText, Users, TrendingUp, Scale } from "lucide-react";
import Button from "../../components/Button.jsx";
import ActionPill from "../../components/ActionPill.jsx";
import EmptyState from "../../components/EmptyState.jsx";
import Loader from "../../components/Loader.jsx";
import StatCard from "../../components/StatCard.jsx";
import Badge from "../../components/Badge.jsx";
import Modal from "../../components/Modal.jsx";
import Textarea from "../../components/Textarea.jsx";
import Toast from "../../components/Toast.jsx";
import SetupChecklistWidget from "../../components/SetupChecklistWidget.jsx";
import {
  ActivityAlertsPanel,
  AnnouncementsPanel,
  ComplaintOwnershipPanel,
  ReassignComplaintModal,
  getLocationName,
  listItem,
  listStagger,
} from "../../components/dashboard/OperationsPanels.jsx";
import { useAuth } from "../../context/AuthContext.jsx";
import { useLanguage } from "../../context/LanguageContext.jsx";
import { useOperationsDashboard } from "../../hooks/useOperationsDashboard.js";
import { complaintService } from "../../services/complaintService.js";

export default function AdminDashboard() {
  const { user } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();

  const [toastMessage, setToastMessage] = useState("");
  const [toastTone, setToastTone] = useState("success");

  // Complaint selected for the Reassign modal
  const [reassignTarget, setReassignTarget] = useState(null);

  // Admin Review Decision Modal State
  const [reviewTarget, setReviewTarget] = useState(null);
  const [reviewDecision, setReviewDecision] = useState("close"); // "close" | "reopen"
  const [reviewNotes, setReviewNotes] = useState("");
  const [submittingReview, setSubmittingReview] = useState(false);

  const {
    loading,
    error,
    reload,
    complaints,
    announcements,
    notifications,
    users,
    locations,
    coordinators,
    activeProblems,
    overdueComplaints,
    setupGapsCount,
  } = useOperationsDashboard();

  const adminReviewComplaints = useMemo(() => {
    return complaints.filter(
      (c) => c.status === "Admin Review" || c.status === "admin_review",
    );
  }, [complaints]);

  const usersCount = users.length || 0;

  // Actions
  // Toast after a reassignment; on success the dashboard data is reloaded.
  const showResult = (tone, message) => {
    setToastTone(tone);
    setToastMessage(message);
    if (tone === "success") reload();
  };

  const handleReviewDecisionSubmit = async (e) => {
    e.preventDefault();
    if (!reviewTarget) return;
    setSubmittingReview(true);
    try {
      await complaintService.adminDecision(
        reviewTarget.complaint_id,
        reviewDecision,
        reviewNotes.trim() || `Administrative decision: ${reviewDecision}`,
      );
      setToastTone("success");
      setToastMessage(
        `Admin review decision recorded: ${reviewDecision === "close" ? "Approved Closed" : "Reopened to Coordinator"}.`,
      );
      setReviewTarget(null);
      setReviewNotes("");
      reload();
    } catch (err) {
      setToastTone("danger");
      setToastMessage(
        err.response?.data?.detail || "Failed to submit review decision.",
      );
    } finally {
      setSubmittingReview(false);
    }
  };

  if (loading)
    return <Loader label="Loading admin dashboard..." variant="skeleton" />;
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
            Good morning, {user?.name || "Admin"}
          </h1>
          <p className="text-xs font-normal text-slate-500 dark:text-slate-400 mt-1">
            {complaints.length}{" "}
            tickets and {usersCount} campus members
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
            className="font-medium shrink-0 flex items-center gap-1.5"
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
          subtext="Campus open tickets"
          onClick={() =>
            navigate("/complaints", { state: { status: "active" } })
          }
        />
        <StatCard
          label="Admin Review Queue"
          value={adminReviewComplaints.length}
          accent={adminReviewComplaints.length > 0}
          subtext={
            adminReviewComplaints.length > 0
              ? "Disputes requiring decision"
              : "No pending disputes"
          }
          onClick={() =>
            navigate("/complaints", { state: { status: "Admin Review" } })
          }
        />
        <StatCard
          label="Overdue / SLA Risk"
          value={overdueComplaints.length}
          accent={overdueComplaints.length > 0}
          subtext={
            overdueComplaints.length > 0
              ? "Breached SLA deadline"
              : "Turnaround within SLA"
          }
          onClick={() => navigate("/complaints", { state: { sla: "Overdue" } })}
        />
        <StatCard
          label="Campus Accounts"
          value={usersCount}
          subtext="Registered campus users"
          onClick={() => navigate("/admin/users")}
        />
      </div>

      {/* Critical Escalations / Admin Review Notice */}
      {(adminReviewComplaints.length > 0 || overdueComplaints.length > 0) && (
        <div className="flex items-center justify-between gap-4 p-4 rounded-xl border border-rose-200/80 dark:border-rose-900/40 bg-rose-50/70 dark:bg-rose-950/20 text-rose-900 dark:text-rose-200 text-xs">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-rose-100 dark:bg-rose-900/50 text-rose-700 dark:text-rose-400 shrink-0">
              <Scale className="h-4 w-4" />
            </div>
            <div>
              <span className="font-semibold">
                Administrative Attention: {adminReviewComplaints.length}{" "}
                ticket(s) in Admin Review queue, {overdueComplaints.length}{" "}
                overdue ticket(s).
              </span>
              <p className="text-[11px] text-rose-800/80 dark:text-rose-300/80 mt-0.5">
                Review disputes or reassign coordinators to maintain operational
                flow.
              </p>
            </div>
          </div>
          <Button
            size="sm"
            variant="outline"
            onClick={() => navigate("/complaints")}
            className="!h-8 text-xs font-semibold shrink-0 border-rose-300 dark:border-rose-800 text-rose-900 dark:text-rose-200 hover:bg-rose-100/60"
          >
            Inspect All
          </Button>
        </div>
      )}

      {/* Operational Workspace Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left Column: Notices & Live Alerts */}
        <div className="space-y-6">
          <AnnouncementsPanel
            title="Institutional Notices"
            announcements={announcements}
          />
          <ActivityAlertsPanel
            title="Audit & Activity Alerts"
            notifications={notifications}
          />
        </div>

        {/* Right Column: Admin Review Queue & Complaint Assignees */}
        <div className="space-y-6">
          {/* Admin Review Queue Section */}
          <div className="space-y-3">
            <div className="flex items-center justify-between pb-2 border-b border-slate-200/80 dark:border-slate-800/80">
              <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100 flex items-center gap-1.5">
                <Scale className="h-3.5 w-3.5 text-sky-600" />
                Admin Review Queue (Disputes)
              </h2>
              <span className="text-[11px] font-bold px-2 py-0.5 rounded-full bg-sky-100 text-sky-800 dark:bg-sky-950/60 dark:text-sky-300">
                {adminReviewComplaints.length} Pending
              </span>
            </div>

            {adminReviewComplaints.length === 0 ? (
              <div className="p-4 rounded-xl border border-dashed border-slate-200 dark:border-slate-800 text-center text-xs text-slate-400">
                No tickets currently escalated to Admin Review.
              </div>
            ) : (
              <motion.div
                className="space-y-2.5"
                initial="hidden"
                animate="show"
                variants={listStagger}
              >
                {adminReviewComplaints.map((c) => (
                  <motion.div
                    key={c.complaint_id}
                    variants={listItem}
                    whileHover={{ y: -2 }}
                    className="p-3.5 rounded-xl border border-sky-200 dark:border-sky-900/60 bg-sky-50/50 dark:bg-sky-950/20 text-xs space-y-2"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <Link
                        to={`/complaints/${c.complaint_id}`}
                        className="font-bold text-slate-900 dark:text-slate-100 hover:text-primary transition-colors truncate"
                      >
                        {c.title}
                      </Link>
                      <Badge tone="purple">Admin Review</Badge>
                    </div>

                    <div className="flex flex-wrap items-center gap-2 text-[11px] text-slate-500">
                      <span>ID: {c.complaint_id}</span>
                      <span>•</span>
                      <span>{getLocationName(c.location_id, locations)}</span>
                      <span>•</span>
                      <span className="text-sky-700 font-semibold">
                        Reopened {c.reopen_count || 3} times
                      </span>
                    </div>

                    <div className="flex items-center gap-2 pt-1">
                      <Button
                        size="xs"
                        variant="primary"
                        onClick={() => {
                          setReviewTarget(c);
                          setReviewDecision("close");
                          setReviewNotes("");
                        }}
                        className="text-xs font-semibold"
                      >
                        Decide Dispute
                      </Button>
                      <Button
                        size="xs"
                        variant="outline"
                        onClick={() =>
                          navigate(`/complaints/${c.complaint_id}`)
                        }
                        className="text-xs"
                      >
                        View Timeline
                      </Button>
                    </div>
                  </motion.div>
                ))}
              </motion.div>
            )}
          </div>

          <ComplaintOwnershipPanel
            title="Active Complaint Ownership"
            complaints={activeProblems}
            locations={locations}
            limit={6}
            onReassign={setReassignTarget}
          />
        </div>
      </div>

      {/* Reassign Modal */}
      {reassignTarget && (
        <ReassignComplaintModal
          complaint={reassignTarget}
          coordinators={coordinators}
          defaultReason="Administrative workload rebalance"
          onClose={() => setReassignTarget(null)}
          onDone={showResult}
        />
      )}

      {/* Admin Review Decision Modal */}
      {reviewTarget && (
        <Modal
          isOpen={true}
          onClose={() => setReviewTarget(null)}
          title={`Admin Review: ${reviewTarget.complaint_id}`}
        >
          <form onSubmit={handleReviewDecisionSubmit} className="space-y-4">
            <div className="p-3 rounded-xl bg-sky-50 dark:bg-sky-950/40 text-xs space-y-1">
              <div className="font-bold text-slate-900 dark:text-slate-100">
                {reviewTarget.title}
              </div>
              <div className="text-slate-500">
                This ticket reached Admin Review after 3 reopens or persistent
                dispute between student and staff.
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                Administrative Verdict
              </label>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => setReviewDecision("close")}
                  className={`p-3 rounded-xl text-xs font-bold border transition-colors ${
                    reviewDecision === "close"
                      ? "border-emerald-500 bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-300"
                      : "border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-slate-600"
                  }`}
                >
                  ✅ Approve Fixed (Close)
                </button>
                <button
                  type="button"
                  onClick={() => setReviewDecision("reopen")}
                  className={`p-3 rounded-xl text-xs font-bold border transition-colors ${
                    reviewDecision === "reopen"
                      ? "border-rose-500 bg-rose-50 text-rose-700 dark:bg-rose-950/40 dark:text-rose-300"
                      : "border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-slate-600"
                  }`}
                >
                  🔄 Not Fixed (Reopen to Coordinator)
                </button>
              </div>
            </div>

            <Textarea
              label="Administrative Finding / Notes"
              value={reviewNotes}
              onChange={(e) => setReviewNotes(e.target.value)}
              placeholder="Explain the inspection findings or resolution rationale..."
              rows={3}
              required
            />

            <div className="flex justify-end gap-2 pt-2 border-t border-slate-100 dark:border-slate-800">
              <Button
                type="button"
                variant="outline"
                onClick={() => setReviewTarget(null)}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variant="primary"
                disabled={submittingReview}
              >
                {submittingReview ? "Recording..." : "Enforce Decision"}
              </Button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
