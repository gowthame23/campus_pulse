import AssignModal from "../AssignModal.jsx";
import Button from "../Button.jsx";
import Modal from "../Modal.jsx";
import Select from "../Select.jsx";
import Textarea from "../Textarea.jsx";

export default function LocationDashboardModals({
  verifyModalTicket,
  setVerifyModalTicket,
  verifyNotes,
  setVerifyNotes,
  submittingVerify,
  handleVerifyFixed,
  rejectModalTicket,
  setRejectModalTicket,
  rejectReason,
  setRejectReason,
  submittingReject,
  handleReportNotFixed,
  priorityModalTicket,
  setPriorityModalTicket,
  newPriority,
  setNewPriority,
  priorityChangeReason,
  setPriorityChangeReason,
  submittingPriority,
  handlePrioritySubmit,
  assignModalComplaint,
  setAssignModalComplaint,
  reload,
}) {
  return (
    <>
      {verifyModalTicket && (
        <Modal
          isOpen={Boolean(verifyModalTicket)}
          onClose={() => setVerifyModalTicket(null)}
          title="🛡️ Confirm Physical In-Person Verification"
        >
          <div className="space-y-4">
            <p className="text-xs text-slate-500">
              Confirm that you have physically inspected ticket{" "}
              <strong>{verifyModalTicket.complaint_id}</strong> on-site and the
              problem is completely fixed.
            </p>
            <Textarea
              label="Inspection Notes (Optional)"
              value={verifyNotes}
              onChange={(e) => setVerifyNotes(e.target.value)}
              placeholder="e.g. Inspected switchboard in person; safe, clean, and fully operational..."
              rows={3}
            />
            <div className="flex justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                type="button"
                variant="outline"
                onClick={() => setVerifyModalTicket(null)}
              >
                Cancel
              </Button>
              <Button
                type="button"
                variant="success"
                disabled={submittingVerify}
                onClick={handleVerifyFixed}
              >
                {submittingVerify
                  ? "Confirming..."
                  : "Confirm & Advance Ticket"}
              </Button>
            </div>
          </div>
        </Modal>
      )}

      {rejectModalTicket && (
        <Modal
          isOpen={Boolean(rejectModalTicket)}
          onClose={() => setRejectModalTicket(null)}
          title="⚠️ Report Work Not Fixed (Send for Rework)"
        >
          <form onSubmit={handleReportNotFixed} className="space-y-4">
            <p className="text-xs text-slate-500">
              Specify what remains broken or deficient on ticket{" "}
              <strong>{rejectModalTicket.complaint_id}</strong>. The coordinator
              will be notified to perform rework.
            </p>
            <Textarea
              label="Reason Not Fixed (Mandatory)"
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
              placeholder="e.g. Switch cover plate not mounted, exposed terminals still visible..."
              rows={4}
              required
            />
            <div className="flex justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                type="button"
                variant="outline"
                onClick={() => setRejectModalTicket(null)}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variant="danger"
                disabled={submittingReject || !rejectReason.trim()}
              >
                {submittingReject ? "Submitting..." : "Send for Rework"}
              </Button>
            </div>
          </form>
        </Modal>
      )}

      {priorityModalTicket && (
        <Modal
          isOpen={Boolean(priorityModalTicket)}
          onClose={() => setPriorityModalTicket(null)}
          title="⚡ Change Complaint Priority"
        >
          <form onSubmit={handlePrioritySubmit} className="space-y-4">
            <p className="text-xs text-slate-500">
              Adjust priority on ticket{" "}
              <strong>{priorityModalTicket.complaint_id}</strong>. A mandatory
              reason is required for the audit record.
            </p>
            <Select
              label="New Priority Level"
              value={newPriority}
              onChange={(e) => setNewPriority(e.target.value)}
            >
              <option value="Low">Low</option>
              <option value="Medium">Medium</option>
              <option value="High">High</option>
              <option value="Critical">Critical</option>
            </Select>
            <Textarea
              label="Reason for Priority Change"
              value={priorityChangeReason}
              onChange={(e) => setPriorityChangeReason(e.target.value)}
              placeholder="Explain why priority is being modified (e.g. resident safety risk escalated)..."
              rows={3}
              required
            />
            <div className="flex justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                type="button"
                variant="outline"
                onClick={() => setPriorityModalTicket(null)}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variant="primary"
                disabled={submittingPriority || !priorityChangeReason.trim()}
              >
                {submittingPriority ? "Updating..." : "Update Priority"}
              </Button>
            </div>
          </form>
        </Modal>
      )}

      <AssignModal
        isOpen={Boolean(assignModalComplaint)}
        onClose={() => setAssignModalComplaint(null)}
        complaint={assignModalComplaint}
        onAssigned={reload}
      />
    </>
  );
}
