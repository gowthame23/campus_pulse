import AssignModal from "../AssignModal.jsx";
import Button from "../Button.jsx";
import CredentialSlipModal from "../CredentialSlipModal.jsx";
import LeaveModal from "../LeaveModal.jsx";
import Modal from "../Modal.jsx";

export default function CoordinatorModals({
  t,
  reload,
  setToastTone,
  setToastMessage,
  assignModalComplaint,
  setAssignModalComplaint,
  showLeaveModal,
  setShowLeaveModal,
  slipData,
  setSlipData,
  showResolveModal,
  setShowResolveModal,
  resolveError,
  selectedComplaint,
  proofUrl,
  setProofUrl,
  isPhotoSkipped,
  setIsPhotoSkipped,
  photoSkipReason,
  setPhotoSkipReason,
  resolveNotesText,
  setResolveNotesText,
  submittingResolve,
  handleConfirmResolve,
  showPartsModal,
  setShowPartsModal,
  partsReason,
  setPartsReason,
  partsExpectedDate,
  setPartsExpectedDate,
  pausingParts,
  handleConfirmParts,
  showWrongLocModal,
  setShowWrongLocModal,
  newLocationId,
  setNewLocationId,
  locations,
  wrongLocNote,
  setWrongLocNote,
  reportingWrongLoc,
  handleConfirmWrongLocation,
  showReturnModal,
  setShowReturnModal,
  returnReason,
  setReturnReason,
  returning,
  handleConfirmReturn,
}) {
  return (
    <>
      <AssignModal
        isOpen={Boolean(assignModalComplaint)}
        onClose={() => setAssignModalComplaint(null)}
        complaint={assignModalComplaint}
        onAssigned={() => {
          reload();
          setToastTone("success");
          setToastMessage(
            t("coordinator.toast_assigned", "Complaint assigned successfully."),
          );
        }}
      />

      <LeaveModal
        isOpen={showLeaveModal}
        onClose={() => setShowLeaveModal(false)}
        onLeaveChanged={reload}
      />

      <CredentialSlipModal
        isOpen={Boolean(slipData)}
        onClose={() => setSlipData(null)}
        credentialData={slipData}
      />

      <Modal
        isOpen={showResolveModal}
        onClose={() => setShowResolveModal(false)}
        title={t("employee.modal_resolve_title", "Mark Job as Resolved")}
      >
        <form onSubmit={handleConfirmResolve} className="space-y-4">
          {resolveError && (
            <div className="p-3 text-sm bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 rounded-lg border border-rose-200">
              {resolveError}
            </div>
          )}

          {selectedComplaint && (
            <div className="p-3 bg-slate-50 dark:bg-slate-800/60 rounded-xl text-sm">
              <div className="font-semibold">
                {selectedComplaint.title || selectedComplaint.category}
              </div>
              <div className="text-xs text-slate-500 mt-0.5">
                {t("coordinator.worker", "Worker:")}{" "}
                <span className="font-medium text-slate-700 dark:text-slate-300">
                  {selectedComplaint.assigned_to}
                </span>
              </div>
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase mb-1">
              {t("employee.photo_url_label", "After-repair Photo URL")}
            </label>
            <input
              type="text"
              placeholder={t(
                "employee.photo_url_placeholder",
                "https://... or uploaded image URL",
              )}
              value={proofUrl}
              onChange={(e) => setProofUrl(e.target.value)}
              disabled={isPhotoSkipped}
              className="w-full text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-2 text-slate-900 dark:text-slate-100 outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          {selectedComplaint?.attachment_url && (
            <div className="space-y-2 p-3 bg-amber-50 dark:bg-amber-950/30 rounded-xl border border-amber-200 dark:border-amber-800">
              <label className="flex items-center gap-2 text-xs font-semibold text-amber-900 dark:text-amber-200 cursor-pointer">
                <input
                  type="checkbox"
                  checked={isPhotoSkipped}
                  onChange={(e) => setIsPhotoSkipped(e.target.checked)}
                  className="rounded text-blue-600"
                />
                {t("employee.skip_photo", "Skip after-repair photo")}
              </label>
              {isPhotoSkipped && (
                <input
                  type="text"
                  placeholder={t(
                    "employee.skip_photo_placeholder",
                    "Reason for skipping photo...",
                  )}
                  value={photoSkipReason}
                  onChange={(e) => setPhotoSkipReason(e.target.value)}
                  className="w-full text-xs rounded border border-amber-300 bg-white dark:bg-slate-900 p-1.5 text-slate-900 dark:text-slate-100 outline-none"
                  required
                />
              )}
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase mb-1">
              {t("employee.resolution_notes_label", "Resolution Notes")}
            </label>
            <textarea
              rows={2}
              placeholder={t(
                "employee.resolution_notes_placeholder",
                "What was fixed...",
              )}
              value={resolveNotesText}
              onChange={(e) => setResolveNotesText(e.target.value)}
              className="w-full text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-2 text-slate-900 dark:text-slate-100 outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div className="flex justify-end gap-2 pt-2 border-t border-slate-200 dark:border-slate-800">
            <Button
              variant="secondary"
              onClick={() => setShowResolveModal(false)}
              disabled={submittingResolve}
            >
              {t("common.cancel", "Cancel")}
            </Button>
            <Button
              variant="primary"
              type="submit"
              disabled={submittingResolve}
              className="bg-emerald-600 hover:bg-emerald-700 text-white"
            >
              {submittingResolve
                ? t("employee.submitting", "Resolving...")
                : t("employee.confirm_mark_done", "Confirm Done")}
            </Button>
          </div>
        </form>
      </Modal>

      <Modal
        isOpen={showPartsModal}
        onClose={() => setShowPartsModal(false)}
        title={t("employee.waiting_parts", "Waiting for Parts")}
      >
        <div className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase mb-1">
              {t("employee.parts_needed_label", "Parts Details / Reason")}{" "}
              <span className="text-rose-500">*</span>
            </label>
            <input
              type="text"
              placeholder="e.g. Spare motor ordered"
              value={partsReason}
              onChange={(e) => setPartsReason(e.target.value)}
              className="w-full text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-2 text-slate-900 dark:text-slate-100 outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase mb-1">
              {t(
                "employee.expected_date_label",
                "Expected Arrival Date (Optional)",
              )}
            </label>
            <input
              type="date"
              value={partsExpectedDate}
              onChange={(e) => setPartsExpectedDate(e.target.value)}
              className="w-full text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-2 text-slate-900 dark:text-slate-100 outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button
              variant="secondary"
              onClick={() => setShowPartsModal(false)}
              disabled={pausingParts}
            >
              {t("common.cancel", "Cancel")}
            </Button>
            <Button
              variant="primary"
              disabled={!partsReason.trim() || pausingParts}
              onClick={handleConfirmParts}
            >
              {pausingParts
                ? t("employee.pausing", "Pausing...")
                : t("employee.confirm_pause", "Pause for Parts")}
            </Button>
          </div>
        </div>
      </Modal>

      <Modal
        isOpen={showWrongLocModal}
        onClose={() => setShowWrongLocModal(false)}
        title={t("employee.modal_wrong_loc_title", "Report Wrong Location")}
      >
        <div className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase mb-1">
              {t("employee.actual_location_label", "Correct Location")}{" "}
              <span className="text-rose-500">*</span>
            </label>
            <select
              value={newLocationId}
              onChange={(e) => setNewLocationId(e.target.value)}
              className="w-full text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-2 text-slate-900 dark:text-slate-100 outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="">
                {t("employee.select_location", "Select location...")}
              </option>
              {locations.map((loc) => (
                <option key={loc.location_id} value={loc.location_id}>
                  {loc.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase mb-1">
              {t("employee.additional_details_label", "Note (Optional)")}
            </label>
            <input
              type="text"
              placeholder="e.g. Found in Block B instead of Block A"
              value={wrongLocNote}
              onChange={(e) => setWrongLocNote(e.target.value)}
              className="w-full text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-2 text-slate-900 dark:text-slate-100 outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button
              variant="secondary"
              onClick={() => setShowWrongLocModal(false)}
              disabled={reportingWrongLoc}
            >
              {t("common.cancel", "Cancel")}
            </Button>
            <Button
              variant="primary"
              disabled={!newLocationId || reportingWrongLoc}
              onClick={handleConfirmWrongLocation}
            >
              {reportingWrongLoc
                ? t("employee.updating", "Updating...")
                : t("employee.reroute_btn", "Submit New Location")}
            </Button>
          </div>
        </div>
      </Modal>

      <Modal
        isOpen={showReturnModal}
        onClose={() => setShowReturnModal(false)}
        title={t(
          "coordinator.modal_return_queue_title",
          "Return Complaint to Queue",
        )}
      >
        <div className="space-y-4">
          <p className="text-xs text-slate-500">
            {t(
              "coordinator.modal_return_queue_desc",
              "This complaint will return to the 'To assign' queue, and the assign timer will reset.",
            )}
          </p>
          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase mb-1">
              {t("employee.return_reason_label", "Reason for Return")}{" "}
              <span className="text-rose-500">*</span>
            </label>
            <textarea
              rows={3}
              placeholder={t(
                "coordinator.reassign_reason_placeholder",
                "Reason for returning this job...",
              )}
              value={returnReason}
              onChange={(e) => setReturnReason(e.target.value)}
              className="w-full text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-2 text-slate-900 dark:text-slate-100 outline-none focus:ring-2 focus:ring-blue-500"
              required
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button
              variant="secondary"
              onClick={() => setShowReturnModal(false)}
              disabled={returning}
            >
              {t("common.cancel", "Cancel")}
            </Button>
            <Button
              variant="danger"
              disabled={!returnReason.trim() || returning}
              onClick={handleConfirmReturn}
            >
              {returning
                ? t("employee.returning", "Returning...")
                : t("employee.return_queue_btn", "Return Job")}
            </Button>
          </div>
        </div>
      </Modal>
    </>
  );
}
