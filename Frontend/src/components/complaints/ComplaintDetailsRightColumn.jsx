import {
  AlertTriangle,
  Check,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  PhoneCall,
  PlayCircle,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import Badge from "../Badge.jsx";
import Button from "../Button.jsx";
import Card from "../Card.jsx";
import ResponsiblePersonnelCard from "../ResponsiblePersonnelCard.jsx";
import Select from "../Select.jsx";
import Textarea from "../Textarea.jsx";
import { formatDate } from "../../utils/dateFormatter.js";

export default function ComplaintDetailsRightColumn({
  complaint,
  location,
  coordinatorUser,
  wardenUser,
  isCoordinator,
  isAdmin,
  isAppManager,
  statusNormalized,
  handleStartWork,
  handleDirectDone,
  canWardenVerify,
  setWardenVerdictChoice,
  setWardenVerdictNotes,
  setShowWardenVerifyModal,
  isOwner,
  handleStudentConfirm,
  setShowStudentReopenModal,
  canChangePriority,
  handlePriorityUpdate,
  selectedPriority,
  setSelectedPriority,
  priorityReason,
  setPriorityReason,
  updatingPriority,
  canEscalate,
  handleEscalateSubmit,
  escalateReason,
  setEscalateReason,
  escalating,
}) {
  return (
    <div className="grid gap-6">
      <Card>
        <div className="grid gap-3">
          {(isCoordinator || isAdmin || isAppManager) && (
            <div className="space-y-3">
              {statusNormalized === "Complaint Raised" && (
                <Button
                  type="button"
                  onClick={handleStartWork}
                  variant="primary"
                  className="w-full font-extrabold py-3.5 text-sm flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 text-white rounded-xl shadow-md transition-all active:scale-95"
                >
                  <PlayCircle className="h-5 w-5" />
                  Start
                </Button>
              )}

              {statusNormalized === "Going On" && (
                <Button
                  type="button"
                  onClick={handleDirectDone}
                  variant="primary"
                  className="w-full font-extrabold py-3.5 text-sm flex items-center justify-center gap-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl shadow-md transition-all active:scale-95"
                >
                  <CheckCircle2 className="h-5 w-5" />
                  Done
                </Button>
              )}

              {statusNormalized === "Fixed" && (
                <div className="w-full py-3 px-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-300 font-bold text-center flex items-center justify-center gap-2 text-sm">
                  <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                  Fixed
                </div>
              )}
            </div>
          )}

          {canWardenVerify && (
            <div className="p-3.5 rounded-xl border border-sky-200 dark:border-sky-900/60 bg-sky-50/50 dark:bg-sky-950/20 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-sky-900 dark:text-sky-100 flex items-center gap-1.5">
                  <ShieldCheck className="h-4 w-4 text-sky-600 dark:text-sky-400" />
                  Physical Inspection Required
                </span>
                <Badge tone="sky">Warden Authority</Badge>
              </div>
              <p className="text-[11px] text-sky-700 dark:text-sky-300">
                Verify this repair on-site to confirm resolution or flag
                incomplete work.
              </p>
              <Button
                type="button"
                variant="primary"
                onClick={() => {
                  setWardenVerdictChoice("Verified");
                  setWardenVerdictNotes("");
                  setShowWardenVerifyModal(true);
                }}
                className="w-full font-bold text-xs py-2 flex items-center justify-center gap-1.5"
              >
                <ClipboardCheck className="h-4 w-4" />
                Conduct In-Person Inspection
              </Button>
            </div>
          )}

          {(isOwner || isAdmin) && statusNormalized === "Fixed" && (
            <div className="p-3.5 rounded-xl border border-emerald-200 dark:border-emerald-900/60 bg-emerald-50/50 dark:bg-emerald-950/20 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-emerald-900 dark:text-emerald-100 flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                  Is your issue resolved?
                </span>
              </div>
              <div className="grid grid-cols-2 gap-2 pt-1">
                <Button
                  type="button"
                  variant="success"
                  onClick={handleStudentConfirm}
                  className="font-bold text-xs py-2.5 flex items-center justify-center gap-1.5"
                >
                  <Check className="h-4 w-4" />
                  Yes, All Fixed
                </Button>
                <Button
                  type="button"
                  variant="danger"
                  onClick={() => setShowStudentReopenModal(true)}
                  className="font-bold text-xs py-2.5 flex items-center justify-center gap-1.5"
                >
                  Not Fixed
                </Button>
              </div>
            </div>
          )}
        </div>
      </Card>

      {(complaint.priority || "").toLowerCase() === "critical" && (
        <Card className="border-rose-200 dark:border-rose-900/60 bg-rose-50/50 dark:bg-rose-950/20 shadow-xs">
          <div className="flex items-center gap-2 mb-3 pb-2.5 border-b border-rose-100 dark:border-rose-900/40">
            <ShieldAlert className="h-4 w-4 text-rose-600 dark:text-rose-400" />
            <div>
              <h2 className="text-xs font-bold uppercase tracking-wider text-rose-800 dark:text-rose-200">
                Emergency Direct Contacts
              </h2>
              <p className="text-[11px] text-rose-700/80 dark:text-rose-300/80 font-medium mt-0.5">
                Critical Priority — Designated escalation authorities for
                immediate response
              </p>
            </div>
          </div>

          <div className="space-y-2 text-xs">
            {complaint.emergency_contacts &&
            complaint.emergency_contacts.length > 0 ? (
              complaint.emergency_contacts.map((contact, idx) => (
                <div
                  key={idx}
                  className="p-2 rounded-lg bg-white dark:bg-slate-900 border border-rose-200/80 dark:border-rose-900/50 flex items-center justify-between gap-2 shadow-2xs"
                >
                  <div className="min-w-0">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-rose-600 dark:text-rose-400">
                      {contact.role}:
                    </span>
                    <span className="font-semibold text-slate-900 dark:text-slate-100 truncate text-xs ml-1.5">
                      {contact.name}
                    </span>
                  </div>

                  {contact.phone_available ? (
                    <a
                      href={`tel:${contact.phone}`}
                      className="shrink-0 inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-bold bg-rose-600 hover:bg-rose-700 text-white shadow-xs transition-colors"
                    >
                      <PhoneCall className="h-3 w-3" />
                      Call
                    </a>
                  ) : (
                    <span className="text-[10px] text-slate-400 dark:text-slate-500 italic">
                      No phone registered
                    </span>
                  )}
                </div>
              ))
            ) : (
              <div className="p-2 rounded-lg bg-white/60 dark:bg-slate-900/60 text-center text-rose-700 dark:text-rose-300 text-xs font-medium">
                Authorities notified via priority broadcast
              </div>
            )}
          </div>
        </Card>
      )}

      <ResponsiblePersonnelCard
        complaint={complaint}
        location={location}
        coordinatorUser={coordinatorUser}
        wardenUser={wardenUser}
      />

      <Card>
        <h2 className="text-xs font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500 mb-3 flex items-center gap-2">
          <Clock className="h-4 w-4 text-primary" />
          SLA & Timeline
        </h2>
        <div className="space-y-3 text-xs">
          <div className="flex items-start justify-between gap-2 pb-2.5 border-b border-slate-100 dark:border-slate-800/80">
            <span className="text-slate-400 dark:text-slate-500 font-medium">
              Target Due Date:
            </span>
            <span className="font-semibold text-slate-800 dark:text-slate-200">
              {complaint.due_date ? formatDate(complaint.due_date) : "N/A"}
            </span>
          </div>
          <div className="flex items-start justify-between gap-2 pb-2.5 border-b border-slate-100 dark:border-slate-800/80">
            <span className="text-slate-400 dark:text-slate-500 font-medium">
              Priority Level:
            </span>
            <span className="font-semibold text-slate-800 dark:text-slate-200">
              {complaint.priority || "Medium"}
            </span>
          </div>
          {complaint.resolved_at && (
            <div className="flex items-start justify-between gap-2">
              <span className="text-slate-400 dark:text-slate-500 font-medium">
                Resolved At:
              </span>
              <span className="font-semibold text-emerald-600 dark:text-emerald-400">
                {formatDate(complaint.resolved_at)}
              </span>
            </div>
          )}
          {(!complaint.due_date ||
            complaint.location_id === "LOC_OTHER" ||
            complaint.department_id === "DEPT_OTHER_GENERAL") && (
            <div className="px-2.5 py-1.5 rounded-lg bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800 text-[11px] text-amber-700 dark:text-amber-400 flex items-center gap-1.5 font-medium">
              <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
              <span>Under admin review (unlisted category or location)</span>
            </div>
          )}
        </div>
      </Card>

      {canChangePriority && (
        <Card>
          <h2 className="text-xs font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500 mb-3 flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 text-warning" />
            Update Priority
          </h2>
          <form onSubmit={handlePriorityUpdate} className="grid gap-3">
            <Select
              label="Select Priority"
              value={selectedPriority}
              onChange={(e) => setSelectedPriority(e.target.value)}
            >
              <option value="Low">Low</option>
              <option value="Medium">Medium</option>
              <option value="High">High</option>
              <option value="Critical">Critical</option>
            </Select>
            <Textarea
              label="Reason for Change"
              placeholder="Specify why priority is changing..."
              value={priorityReason}
              onChange={(e) => setPriorityReason(e.target.value)}
              className="text-xs"
              required
            />
            <Button
              type="submit"
              variant="primary"
              disabled={updatingPriority}
              className="w-full font-bold text-xs"
            >
              {updatingPriority ? "Updating..." : "Update Priority"}
            </Button>
          </form>
        </Card>
      )}

      {canEscalate && (
        <Card>
          <h2 className="text-xs font-bold uppercase tracking-wider text-rose-600 dark:text-rose-400 mb-3 flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 text-rose-600" />
            Escalate Complaint
          </h2>
          <form onSubmit={handleEscalateSubmit} className="grid gap-3">
            <Textarea
              label="Reason for Escalation"
              placeholder="Specify reason for higher authority escalation..."
              value={escalateReason}
              onChange={(e) => setEscalateReason(e.target.value)}
              className="text-xs"
              required
            />
            <Button
              type="submit"
              variant="danger"
              disabled={escalating}
              className="w-full font-bold text-xs"
            >
              {escalating ? "Escalating..." : "Escalate to Next Level"}
            </Button>
          </form>
        </Card>
      )}
    </div>
  );
}
