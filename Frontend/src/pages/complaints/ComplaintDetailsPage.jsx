import { Link } from "react-router-dom";
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  Edit,
  Trash2,
} from "lucide-react";
import Badge from "../../components/Badge.jsx";
import Button from "../../components/Button.jsx";
import EmptyState from "../../components/EmptyState.jsx";
import Loader from "../../components/Loader.jsx";
import StageTimeline from "../../components/StageTimeline.jsx";
import Toast from "../../components/Toast.jsx";
import ComplaintDetailsLeftColumn from "../../components/complaints/ComplaintDetailsLeftColumn.jsx";
import ComplaintDetailsRightColumn from "../../components/complaints/ComplaintDetailsRightColumn.jsx";
import ComplaintLifecycleModals from "../../components/complaints/ComplaintLifecycleModals.jsx";
import ComplaintWorkflowModals from "../../components/complaints/ComplaintWorkflowModals.jsx";
import { useComplaintDetails } from "../../hooks/useComplaintDetails.js";
import { formatDate } from "../../utils/dateFormatter.js";
import { getSlaTone, getStatusTone } from "../../utils/statusColor.js";

export default function ComplaintDetailsPage() {
  const vm = useComplaintDetails();
  const {
    complaint,
    department,
    location,
    loading,
    error,
    setError,
    message,
    setMessage,
    canStudentEditOrDelete,
    openEditModal,
    canStudentRequestCancellation,
    setCancellationReasonInput,
    setShowCancellationModal,
    canDeleteTicket,
    handleDeleteComplaint,
    canRequestDelete,
    coordinatorUser,
    wardenUser,
    attachments,
    isCoordinator,
    isAdmin,
    isAppManager,
    handleApproveCancellation,
    setRejectCancellationReason,
    setShowRejectCancellationModal,
    canDirectDelete,
    handleApproveDeletion,
    handleRejectDeletion,
  } = vm;

  if (loading) return <Loader label="Loading complaint" variant="skeleton" />;
  if (error && !complaint)
    return <EmptyState title="Complaint unavailable" description={error} />;

  return (
    <div className="grid gap-6">
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-200/80 dark:border-slate-800 pb-5">
        <div>
          <Link
            to="/complaints"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 dark:text-slate-400 hover:text-primary transition-colors"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Complaints Tracker
          </Link>
          <div className="flex flex-wrap items-center gap-2.5 mt-2">
            <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100 tracking-tight">
              {complaint.title || "Untitled Complaint"}
            </h1>
            <span className="text-xs font-mono font-bold px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
              {complaint.complaint_id}
            </span>
          </div>
          <p className="mt-1 text-xs font-medium text-slate-500 dark:text-slate-400 flex flex-wrap items-center gap-2">
            <span>
              {department?.name ||
                complaint.department_name ||
                complaint.department_id}
            </span>
            <span>•</span>
            <span>
              {location?.name ||
                complaint.location_name ||
                complaint.location_id}
            </span>
            <span>•</span>
            <span>
              {complaint.category ||
                complaint.complaint_type ||
                "General Issue"}
            </span>
            {complaint.exact_spot && (
              <>
                <span>•</span>
                <span className="font-semibold text-amber-600 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/40 px-1.5 py-0.5 rounded border border-amber-200 dark:border-amber-800">
                  📍 {complaint.exact_spot}
                </span>
              </>
            )}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {canStudentEditOrDelete && (
            <button
              type="button"
              onClick={openEditModal}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-slate-700 dark:text-slate-200 bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 rounded-xl transition-all shadow-2xs cursor-pointer active:scale-95"
            >
              <Edit className="h-3.5 w-3.5" />
              Edit
            </button>
          )}
          {canStudentRequestCancellation && (
            <button
              type="button"
              onClick={() => {
                setCancellationReasonInput("");
                setShowCancellationModal(true);
              }}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-white bg-amber-600 hover:bg-amber-700 rounded-xl transition-all shadow-2xs cursor-pointer active:scale-95"
            >
              <AlertTriangle className="h-3.5 w-3.5" />
              Request Cancellation
            </button>
          )}
          {canDeleteTicket && (
            <button
              type="button"
              onClick={handleDeleteComplaint}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-white bg-rose-600 hover:bg-rose-700 rounded-xl transition-all shadow-2xs cursor-pointer active:scale-95"
            >
              <Trash2 className="h-3.5 w-3.5" />
              {canRequestDelete ? "Request Deletion" : "Delete"}
            </button>
          )}
          {complaint.sla_status && (
            <Badge tone={getSlaTone(complaint.sla_status)}>
              {complaint.sla_status}
            </Badge>
          )}
          <Badge tone={getStatusTone(complaint.status)}>
            {complaint.status}
          </Badge>
        </div>
      </div>

      <StageTimeline
        complaint={complaint}
        coordinatorUser={coordinatorUser}
        wardenUser={wardenUser}
        attachments={attachments}
      />

      {(complaint?.status === "Cancellation Requested" ||
        complaint?.cancellation_requested) && (
        <div className="bg-amber-50 dark:bg-amber-950/40 border-2 border-amber-400 dark:border-amber-700 rounded-xl p-4 text-amber-900 dark:text-amber-100 flex flex-wrap items-center justify-between gap-4 shadow-sm">
          <div className="flex items-start gap-3">
            <AlertTriangle className="h-6 w-6 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
            <div>
              <h3 className="text-sm font-bold text-amber-950 dark:text-amber-100">
                Cancellation Requested by{" "}
                {complaint.cancellation_requested_by_name ||
                  complaint.cancellation_requested_by ||
                  "Student"}
              </h3>
              <p className="text-xs text-amber-800 dark:text-amber-200 mt-1 font-medium">
                <strong>Reason:</strong> "
                {complaint.cancellation_reason || "No reason specified"}"
              </p>
              {complaint.cancellation_requested_at && (
                <span className="text-[11px] text-amber-700 dark:text-amber-300 font-semibold block mt-1">
                  Requested on {formatDate(complaint.cancellation_requested_at)}
                </span>
              )}
            </div>
          </div>
          {(isCoordinator || isAdmin || isAppManager) && (
            <div className="flex items-center gap-2">
              <Button
                type="button"
                variant="danger"
                onClick={handleApproveCancellation}
                className="text-xs font-bold py-1.5 px-3 bg-rose-600 hover:bg-rose-700 text-white"
              >
                Approve Cancellation
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  setRejectCancellationReason("");
                  setShowRejectCancellationModal(true);
                }}
                className="text-xs font-bold py-1.5 px-3 text-amber-950 dark:text-amber-100 border-amber-400 dark:border-amber-600 hover:bg-amber-100 dark:hover:bg-amber-900/60"
              >
                Reject Cancellation
              </Button>
            </div>
          )}
        </div>
      )}

      {complaint?.deletion_requested && canDirectDelete && (
        <div className="bg-amber-50 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-900/50 rounded-xl p-4 text-amber-900 dark:text-amber-200 flex flex-wrap items-center justify-between gap-3 shadow-xs">
          <div className="flex items-start gap-3">
            <AlertCircle className="h-5 w-5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
            <div>
              <h3 className="text-sm font-bold text-amber-900 dark:text-amber-100">
                Deletion Requested by{" "}
                {complaint.deletion_requested_name ||
                  complaint.deletion_requested_by}{" "}
                ({complaint.deletion_requested_role})
              </h3>
              <p className="text-xs text-amber-800 dark:text-amber-300 mt-1 font-medium">
                <strong>Reason:</strong> "
                {complaint.deletion_reason || "No reason specified"}"
              </p>
              {complaint.deletion_requested_at && (
                <span className="text-[10px] text-amber-600 dark:text-amber-400 font-semibold block mt-1">
                  Requested on {formatDate(complaint.deletion_requested_at)}
                </span>
              )}
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Button
              type="button"
              variant="danger"
              onClick={handleApproveDeletion}
              className="text-xs font-bold py-1.5 px-3"
            >
              Approve & Delete
            </Button>
            <Button
              type="button"
              variant="outline"
              onClick={handleRejectDeletion}
              className="text-xs font-bold py-1.5 px-3 text-amber-900 dark:text-amber-200 border-amber-300 dark:border-amber-800 hover:bg-amber-100 dark:hover:bg-amber-900/40"
            >
              Reject Request
            </Button>
          </div>
        </div>
      )}

      <Toast message={message} tone="success" onClose={() => setMessage("")} />
      <Toast message={error} tone="danger" onClose={() => setError("")} />

      <div className="grid gap-6 lg:grid-cols-[65%_35%] items-start">
        <ComplaintDetailsLeftColumn {...vm} />
        <ComplaintDetailsRightColumn {...vm} />
      </div>

      <ComplaintLifecycleModals {...vm} />
      <ComplaintWorkflowModals {...vm} />
    </div>
  );
}
