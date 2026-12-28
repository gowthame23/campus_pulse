import AssignModal from "../AssignModal.jsx";
import Button from "../Button.jsx";
import ConfirmDialog from "../ConfirmDialog.jsx";
import Modal from "../Modal.jsx";
import Select from "../Select.jsx";
import Textarea from "../Textarea.jsx";

export default function ComplaintWorkflowModals({
  complaint,
  coordinators,
  showProgressModal,
  setShowProgressModal,
  handleProgressNoteSubmit,
  progressNoteText,
  setProgressNoteText,
  submittingProgressNote,
  showPauseModal,
  setShowPauseModal,
  handlePauseSubmit,
  pauseReasonText,
  setPauseReasonText,
  submittingPause,
  showResolveModal,
  setShowResolveModal,
  handleResolveSubmit,
  resolveNotesText,
  setResolveNotesText,
  resolvePhotoFile,
  setResolvePhotoFile,
  submittingResolve,
  showWardenVerifyModal,
  setShowWardenVerifyModal,
  wardenVerdictChoice,
  wardenVerdictNotes,
  setWardenVerdictNotes,
  submittingWardenVerify,
  handleWardenVerifySubmit,
  showStudentReopenModal,
  setShowStudentReopenModal,
  handleStudentReopenSubmit,
  studentReopenReason,
  setStudentReopenReason,
  submittingStudentReopen,
  showAdminDecisionModal,
  setShowAdminDecisionModal,
  handleAdminDecisionSubmit,
  adminDecisionChoice,
  setAdminDecisionChoice,
  adminReassignCoord,
  setAdminReassignCoord,
  adminDecisionNotes,
  setAdminDecisionNotes,
  submittingAdminDecision,
  confirmAction,
  setConfirmAction,
  showAssignModal,
  setShowAssignModal,
  setComplaint,
  setMessage,
  load,
}) {
  return (
    <>
      {showProgressModal && (
        <Modal
          isOpen={showProgressModal}
          onClose={() => setShowProgressModal(false)}
          title="📝 Add Progress Note"
        >
          <form onSubmit={handleProgressNoteSubmit} className="space-y-4">
            <p className="text-xs text-slate-500">
              Record real-time field progress or status notes on this work
              ticket.
            </p>
            <Textarea
              label="Progress Update"
              value={progressNoteText}
              onChange={(e) => setProgressNoteText(e.target.value)}
              placeholder="e.g. Technician arrived, dismantled panel, testing wiring..."
              rows={4}
              required
            />
            <div className="flex justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                type="button"
                variant="outline"
                onClick={() => setShowProgressModal(false)}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variant="primary"
                disabled={submittingProgressNote}
              >
                {submittingProgressNote ? "Saving..." : "Log Progress Note"}
              </Button>
            </div>
          </form>
        </Modal>
      )}

      {showPauseModal && (
        <Modal
          isOpen={showPauseModal}
          onClose={() => setShowPauseModal(false)}
          title="⏸️ Pause Work (Waiting for Parts)"
        >
          <form onSubmit={handlePauseSubmit} className="space-y-4">
            <p className="text-xs text-slate-500">
              Temporarily halt active turnaround SLA while waiting for
              replacement parts or materials.
            </p>
            <Textarea
              label="Parts / Materials Reason"
              value={pauseReasonText}
              onChange={(e) => setPauseReasonText(e.target.value)}
              placeholder="e.g. Awaiting 25A MCB switch delivery from central store..."
              rows={3}
              required
            />
            <div className="flex justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                type="button"
                variant="outline"
                onClick={() => setShowPauseModal(false)}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variant="warning"
                disabled={submittingPause}
              >
                {submittingPause ? "Pausing..." : "Pause Ticket"}
              </Button>
            </div>
          </form>
        </Modal>
      )}

      {showResolveModal && (
        <Modal
          isOpen={showResolveModal}
          onClose={() => setShowResolveModal(false)}
          title="✅ Mark Work Completed"
        >
          <form onSubmit={handleResolveSubmit} className="space-y-4">
            <p className="text-xs text-slate-500">
              Complete physical repair work and submit for verification.
              {["high", "critical"].includes(
                (complaint?.priority || "").toLowerCase(),
              ) && (
                <span className="block mt-1 font-bold text-amber-600 dark:text-amber-400">
                  ⚠️ High/Critical priority complaints require an "After Repair"
                  photo attachment.
                </span>
              )}
            </p>
            <Textarea
              label="Resolution Notes"
              value={resolveNotesText}
              onChange={(e) => setResolveNotesText(e.target.value)}
              placeholder="Describe work completed, components replaced, or safety tests done..."
              rows={3}
            />
            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                After Repair Photo{" "}
                {["high", "critical"].includes(
                  (complaint?.priority || "").toLowerCase(),
                )
                  ? "(Required)"
                  : "(Recommended)"}
              </label>
              <input
                type="file"
                accept="image/*"
                onChange={(e) =>
                  setResolvePhotoFile(e.target.files?.[0] || null)
                }
                className="block w-full text-xs text-slate-500 file:mr-3 file:py-2 file:px-3 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-primary file:text-white hover:file:bg-primary/90 cursor-pointer"
              />
              {resolvePhotoFile && (
                <p className="text-[11px] text-emerald-600 dark:text-emerald-400 font-medium mt-1">
                  Selected: {resolvePhotoFile.name}
                </p>
              )}
            </div>
            <div className="flex justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                type="button"
                variant="outline"
                onClick={() => setShowResolveModal(false)}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variant="success"
                disabled={submittingResolve}
              >
                {submittingResolve ? "Submitting..." : "Submit Resolution"}
              </Button>
            </div>
          </form>
        </Modal>
      )}

      {showWardenVerifyModal && (
        <Modal
          isOpen={showWardenVerifyModal}
          onClose={() => setShowWardenVerifyModal(false)}
          title={`🛡️ Warden Verification: ${wardenVerdictChoice}`}
        >
          <div className="space-y-4">
            <p className="text-xs text-slate-500">
              {wardenVerdictChoice === "Verified"
                ? "Confirm in-person inspection of completed work. This will advance the ticket to student confirmation."
                : "Report work as unsatisfactory or issue not fixed. The ticket will return to In Progress for coordinator rework."}
            </p>
            <Textarea
              label={
                wardenVerdictChoice === "Verified"
                  ? "Inspection Notes (Optional)"
                  : "Reason Not Fixed (Required)"
              }
              value={wardenVerdictNotes}
              onChange={(e) => setWardenVerdictNotes(e.target.value)}
              placeholder={
                wardenVerdictChoice === "Verified"
                  ? "e.g. Inspected on-site; wire conduit properly secured and tested."
                  : "e.g. Wire cover plate is missing, corridor switch still sparks..."
              }
              rows={3}
              required={wardenVerdictChoice === "Not Fixed"}
            />
            <div className="flex justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                type="button"
                variant="outline"
                onClick={() => setShowWardenVerifyModal(false)}
              >
                Cancel
              </Button>
              <Button
                type="button"
                variant={
                  wardenVerdictChoice === "Verified" ? "success" : "danger"
                }
                disabled={
                  submittingWardenVerify ||
                  (wardenVerdictChoice === "Not Fixed" &&
                    !wardenVerdictNotes.trim())
                }
                onClick={() =>
                  handleWardenVerifySubmit(
                    wardenVerdictChoice,
                    wardenVerdictNotes,
                  )
                }
              >
                {submittingWardenVerify
                  ? "Submitting..."
                  : `Confirm ${wardenVerdictChoice}`}
              </Button>
            </div>
          </div>
        </Modal>
      )}

      {showStudentReopenModal && (
        <Modal
          isOpen={showStudentReopenModal}
          onClose={() => setShowStudentReopenModal(false)}
          title="⚠️ Report Issue Still Not Fixed"
        >
          <form onSubmit={handleStudentReopenSubmit} className="space-y-4">
            <p className="text-xs text-slate-500">
              Please explain why the issue is not satisfactory. Reopening
              returns the ticket for coordinator rework.
              <span className="block mt-1 font-bold text-slate-700 dark:text-slate-300">
                Cycle {(complaint?.reopen_count || 0) + 1} of 3. (After 3
                reopens, the complaint escalates to Admin Review).
              </span>
            </p>
            <Textarea
              label="Reason Issue Not Fixed"
              value={studentReopenReason}
              onChange={(e) => setStudentReopenReason(e.target.value)}
              placeholder="Explain clearly what is still broken or why the repair is incomplete..."
              rows={4}
              required
            />
            <div className="flex justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                type="button"
                variant="outline"
                onClick={() => setShowStudentReopenModal(false)}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variant="danger"
                disabled={submittingStudentReopen}
              >
                {submittingStudentReopen ? "Submitting..." : "Reopen Complaint"}
              </Button>
            </div>
          </form>
        </Modal>
      )}

      {showAdminDecisionModal && (
        <Modal
          isOpen={showAdminDecisionModal}
          onClose={() => setShowAdminDecisionModal(false)}
          title="⚖️ Admin Review Decision"
        >
          <form onSubmit={handleAdminDecisionSubmit} className="space-y-4">
            <p className="text-xs text-slate-500">
              Disputed complaint review. Choose whether to permanently close the
              ticket or reopen and reassign.
            </p>
            <Select
              label="Review Action Decision"
              value={adminDecisionChoice}
              onChange={(e) => setAdminDecisionChoice(e.target.value)}
            >
              <option value="Close">
                Close — Work is acceptable or verified safe
              </option>
              <option value="Reopen">
                Reopen — Requires further work and staff reassignment
              </option>
            </Select>

            {adminDecisionChoice === "Reopen" && (
              <Select
                label="Reassign To Coordinator"
                value={adminReassignCoord}
                onChange={(e) => setAdminReassignCoord(e.target.value)}
                required
              >
                <option value="">Select Coordinator...</option>
                {coordinators.map((c) => (
                  <option key={c.user_id} value={c.user_id}>
                    {c.name} ({c.email})
                  </option>
                ))}
              </Select>
            )}

            <Textarea
              label="Admin Decision Notes"
              value={adminDecisionNotes}
              onChange={(e) => setAdminDecisionNotes(e.target.value)}
              placeholder="State the findings of your investigation and rationale for this decision..."
              rows={4}
              required
            />

            <div className="flex justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                type="button"
                variant="outline"
                onClick={() => setShowAdminDecisionModal(false)}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variant="primary"
                disabled={submittingAdminDecision}
              >
                {submittingAdminDecision
                  ? "Applying..."
                  : "Submit Admin Decision"}
              </Button>
            </div>
          </form>
        </Modal>
      )}

      <ConfirmDialog
        open={Boolean(confirmAction)}
        title={confirmAction?.title}
        message={confirmAction?.message}
        confirmLabel={confirmAction?.confirmLabel}
        tone={confirmAction?.tone}
        onCancel={() => setConfirmAction(null)}
        onConfirm={() => {
          const action = confirmAction?.action;
          setConfirmAction(null);
          action?.();
        }}
      />

      <AssignModal
        isOpen={showAssignModal}
        onClose={() => setShowAssignModal(false)}
        complaint={complaint}
        onAssigned={(updated) => {
          if (updated && updated.complaint_id) {
            setComplaint(updated);
            setMessage("Complaint assigned successfully!");
          } else {
            load(true);
          }
        }}
      />
    </>
  );
}
