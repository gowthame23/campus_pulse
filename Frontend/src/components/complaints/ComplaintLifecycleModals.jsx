import Button from "../Button.jsx";
import Modal from "../Modal.jsx";
import Select from "../Select.jsx";
import Textarea from "../Textarea.jsx";

export default function ComplaintLifecycleModals({
  showEditModal,
  setShowEditModal,
  handleEditSubmit,
  editLocation,
  setEditLocation,
  editDepartment,
  setEditDepartment,
  editType,
  setEditType,
  editDescription,
  setEditDescription,
  editSubmitting,
  locations,
  availableEditDepartments,
  availableEditIssues,
  showDeletionModal,
  setShowDeletionModal,
  handleDeletionRequestSubmit,
  deletionReasonInput,
  setDeletionReasonInput,
  submittingDeletionRequest,
  showCancellationModal,
  setShowCancellationModal,
  handleCancellationRequestSubmit,
  cancellationReasonInput,
  setCancellationReasonInput,
  submittingCancellationRequest,
  showRejectCancellationModal,
  setShowRejectCancellationModal,
  handleRejectCancellationSubmit,
  rejectCancellationReason,
  setRejectCancellationReason,
  submittingRejectCancellation,
}) {
  return (
    <>
      {showEditModal && (
        <Modal
          isOpen={showEditModal}
          onClose={() => setShowEditModal(false)}
          title="✏️ Edit Complaint Details"
        >
          <form onSubmit={handleEditSubmit} className="space-y-4">
            <p className="text-xs text-slate-500 mb-3">
              Update details while status is <strong>Submitted</strong>.
              Correcting information re-validates against our campus taxonomy.
            </p>

            <Select
              label="Step 1 — Select Location"
              value={editLocation}
              onChange={(e) => {
                setEditLocation(e.target.value);
                setEditDepartment("");
                setEditType("");
              }}
            >
              <option value="">Choose Location</option>
              {locations.map((loc) => (
                <option key={loc.location_id} value={loc.location_id}>
                  {loc.name}
                </option>
              ))}
            </Select>

            <Select
              label="Step 2 — Select Department"
              disabled={!editLocation}
              value={editDepartment}
              onChange={(e) => {
                setEditDepartment(e.target.value);
                setEditType("");
              }}
            >
              <option value="">
                {editLocation
                  ? "Choose Department"
                  : "Select Location First..."}
              </option>
              {availableEditDepartments.map((dept) => (
                <option key={dept.id} value={dept.id}>
                  {dept.name}
                </option>
              ))}
            </Select>

            <Select
              label="Step 3 — Select Issue / Type"
              disabled={!editDepartment}
              value={editType}
              onChange={(e) => setEditType(e.target.value)}
            >
              <option value="">
                {editDepartment ? "Choose Issue" : "Select Department First..."}
              </option>
              {availableEditIssues.map((issue, idx) => (
                <option key={`${issue}-${idx}`} value={issue}>
                  {issue}
                </option>
              ))}
            </Select>

            <Textarea
              label="Step 4 — Description"
              value={editDescription}
              onChange={(e) => setEditDescription(e.target.value)}
              placeholder="Describe your issue clearly..."
              rows={4}
              required
            />

            <div className="flex justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                type="button"
                variant="outline"
                onClick={() => setShowEditModal(false)}
              >
                Cancel
              </Button>
              <Button type="submit" variant="primary" disabled={editSubmitting}>
                {editSubmitting ? "Saving..." : "Save Changes"}
              </Button>
            </div>
          </form>
        </Modal>
      )}

      {showDeletionModal && (
        <Modal
          isOpen={showDeletionModal}
          onClose={() => setShowDeletionModal(false)}
          title="🗑️ Request Complaint Deletion"
        >
          <form onSubmit={handleDeletionRequestSubmit} className="space-y-4">
            <p className="text-xs text-slate-500">
              Please provide a clear reason for requesting deletion of this
              complaint. Your request will be sent to the assigned App Manager
              for approval.
            </p>
            <Textarea
              label="Reason for Deletion"
              value={deletionReasonInput}
              onChange={(e) => setDeletionReasonInput(e.target.value)}
              placeholder="Explain why this complaint should be deleted (e.g. duplicate issue, test data, invalid entry)..."
              rows={4}
              required
            />
            <div className="flex justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                type="button"
                variant="outline"
                onClick={() => setShowDeletionModal(false)}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variant="danger"
                disabled={submittingDeletionRequest}
              >
                {submittingDeletionRequest
                  ? "Submitting..."
                  : "Send Deletion Request"}
              </Button>
            </div>
          </form>
        </Modal>
      )}

      {showCancellationModal && (
        <Modal
          isOpen={showCancellationModal}
          onClose={() => setShowCancellationModal(false)}
          title="⚠️ Request Complaint Cancellation"
        >
          <form
            onSubmit={handleCancellationRequestSubmit}
            className="space-y-4"
          >
            <p className="text-xs text-slate-500">
              This complaint is currently assigned or in progress. Please
              explain why you want to cancel it. The assigned coordinator will
              review and process your request.
            </p>
            <Textarea
              label="Cancellation Reason"
              value={cancellationReasonInput}
              onChange={(e) => setCancellationReasonInput(e.target.value)}
              placeholder="Explain why you wish to cancel this complaint (e.g., issue resolved itself, entered in error, duplicate)..."
              rows={4}
              required
            />
            <div className="flex justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                type="button"
                variant="outline"
                onClick={() => setShowCancellationModal(false)}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variant="danger"
                disabled={submittingCancellationRequest}
              >
                {submittingCancellationRequest
                  ? "Submitting..."
                  : "Submit Cancellation Request"}
              </Button>
            </div>
          </form>
        </Modal>
      )}

      {showRejectCancellationModal && (
        <Modal
          isOpen={showRejectCancellationModal}
          onClose={() => setShowRejectCancellationModal(false)}
          title="❌ Reject Cancellation Request"
        >
          <form onSubmit={handleRejectCancellationSubmit} className="space-y-4">
            <p className="text-xs text-slate-500">
              Please specify the reason for rejecting the student's cancellation
              request. The complaint will remain active in the workflow.
            </p>
            <Textarea
              label="Rejection Reason"
              value={rejectCancellationReason}
              onChange={(e) => setRejectCancellationReason(e.target.value)}
              placeholder="State why the cancellation request is rejected (e.g. technician is already on site, critical safety hazard cannot be cancelled)..."
              rows={4}
              required
            />
            <div className="flex justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                type="button"
                variant="outline"
                onClick={() => setShowRejectCancellationModal(false)}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variant="danger"
                disabled={submittingRejectCancellation}
              >
                {submittingRejectCancellation
                  ? "Rejecting..."
                  : "Confirm Rejection"}
              </Button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
