import { getApiError } from "../api/axios.js";
import { attachmentService } from "../services/attachmentService.js";
import { complaintService } from "../services/complaintService.js";

export function useComplaintActionHandlers({
  complaintId,
  complaint,
  user,
  locations,
  departments,
  attachments,
  canDirectDelete,
  canRequestDelete,
  canStudentEditOrDelete,
  navigate,
  load,
  askConfirm,
  setComplaint,
  setMessage,
  setError,
  setComments,
  commentText,
  setCommentText,
  isCommentInternal,
  setIsCommentInternal,
  setSubmittingComment,
  selectedPriority,
  priorityReason,
  setPriorityReason,
  setUpdatingPriority,
  escalateReason,
  setEscalateReason,
  setEscalating,
  uploadCategory,
  setAttachments,
  setUploadingFile,
  editLocation,
  editDepartment,
  editType,
  editDescription,
  setEditLocation,
  setEditDepartment,
  setEditType,
  setEditDescription,
  setShowEditModal,
  setEditSubmitting,
  deletionReasonInput,
  setDeletionReasonInput,
  setShowDeletionModal,
  setSubmittingDeletionRequest,
  cancellationReasonInput,
  setShowCancellationModal,
  setSubmittingCancellationRequest,
  rejectCancellationReason,
  setShowRejectCancellationModal,
  setSubmittingRejectCancellation,
  progressNoteText,
  setProgressNoteText,
  setShowProgressModal,
  setSubmittingProgressNote,
  pauseReasonText,
  setPauseReasonText,
  setShowPauseModal,
  setSubmittingPause,
  resolveNotesText,
  setResolveNotesText,
  resolvePhotoFile,
  setResolvePhotoFile,
  setShowResolveModal,
  setSubmittingResolve,
  setShowWardenVerifyModal,
  setWardenVerdictNotes,
  setSubmittingWardenVerify,
  studentReopenReason,
  setStudentReopenReason,
  setShowStudentReopenModal,
  setSubmittingStudentReopen,
  adminDecisionChoice,
  adminDecisionNotes,
  adminReassignCoord,
  setAdminDecisionNotes,
  setShowAdminDecisionModal,
  setSubmittingAdminDecision,
}) {
  const openEditModal = () => {
    if (!complaint) return;

    const locMatch = (locations || []).find(
      (l) =>
        l.location_id === complaint.location_id ||
        l.name === complaint.location_id,
    );
    const locVal = locMatch
      ? locMatch.location_id
      : complaint.location_id || "";

    const deptMatch = (departments || []).find(
      (d) =>
        d.department_id === complaint.department_id ||
        d.name === complaint.department_id,
    );
    const deptVal = deptMatch
      ? deptMatch.department_id
      : complaint.department_id || "";

    setEditLocation(locVal);
    setEditDepartment(deptVal);
    setEditType(complaint.category || complaint.complaint_type || "");
    setEditDescription(complaint.description || "");
    setShowEditModal(true);
  };

  const handleEditSubmit = async (e) => {
    e.preventDefault();
    if (!editDescription.trim()) {
      setError("Description is required.");
      return;
    }
    setEditSubmitting(true);
    setError("");
    try {
      const payload = {
        location_id: editLocation,
        department_id: editDepartment,
        complaint_type: editType,
        category: editType,
        description: editDescription.trim(),
      };
      await complaintService.update(complaintId, payload);
      setMessage("Complaint updated successfully!");
      setShowEditModal(false);
      load();
    } catch (err) {
      setError(getApiError(err, "Failed to update complaint."));
    } finally {
      setEditSubmitting(false);
    }
  };

  const handleDeleteComplaint = () => {
    if (canDirectDelete || canStudentEditOrDelete) {
      askConfirm({
        title: "Delete Complaint",
        message:
          "Are you sure you want to delete this complaint? This complaint will be soft-deleted.",
        confirmLabel: "Delete Complaint",
        tone: "danger",
        action: async () => {
          try {
            await complaintService.delete(complaintId);
            navigate("/complaints", { replace: true });
          } catch (err) {
            setError(getApiError(err, "Failed to delete complaint."));
          }
        },
      });
    } else if (canRequestDelete) {
      setDeletionReasonInput("");
      setShowDeletionModal(true);
    }
  };

  const handleDeletionRequestSubmit = async (e) => {
    e.preventDefault();
    if (!deletionReasonInput.trim()) {
      setError("A reason for deletion is required.");
      return;
    }
    setSubmittingDeletionRequest(true);
    setError("");
    try {
      await complaintService.requestDeletion(
        complaintId,
        deletionReasonInput.trim(),
      );
      setMessage("Deletion request submitted to App Manager for approval.");
      setShowDeletionModal(false);
      load();
    } catch (err) {
      setError(getApiError(err, "Failed to submit deletion request."));
    } finally {
      setSubmittingDeletionRequest(false);
    }
  };

  const handleApproveDeletion = async () => {
    askConfirm({
      title: "Approve Complaint Deletion",
      message: `Confirm deletion of complaint ${complaintId} requested by ${complaint?.deletion_requested_name || "staff"}?`,
      confirmLabel: "Approve & Delete",
      tone: "danger",
      action: async () => {
        try {
          await complaintService.approveDeletion(complaintId);
          navigate("/complaints", { replace: true });
        } catch (err) {
          setError(getApiError(err, "Failed to approve deletion."));
        }
      },
    });
  };

  const handleRejectDeletion = async () => {
    try {
      await complaintService.rejectDeletion(complaintId);
      setMessage("Deletion request rejected.");
      load();
    } catch (err) {
      setError(getApiError(err, "Failed to reject deletion request."));
    }
  };

  const handleCancellationRequestSubmit = async (e) => {
    e.preventDefault();
    if (!cancellationReasonInput.trim()) {
      setError("A cancellation reason is required.");
      return;
    }
    setSubmittingCancellationRequest(true);
    setError("");
    try {
      await complaintService.requestCancellation(
        complaintId,
        cancellationReasonInput.trim(),
      );
      setMessage("Cancellation request submitted for coordinator review.");
      setShowCancellationModal(false);
      load();
    } catch (err) {
      setError(getApiError(err, "Failed to submit cancellation request."));
    } finally {
      setSubmittingCancellationRequest(false);
    }
  };

  const handleApproveCancellation = async () => {
    askConfirm({
      title: "Approve Complaint Cancellation",
      message: `Are you sure you want to approve cancellation of complaint ${complaintId}? The complaint will be marked Cancelled and work stopped.`,
      confirmLabel: "Approve Cancellation",
      tone: "danger",
      action: async () => {
        try {
          await complaintService.approveCancellation(
            complaintId,
            "Approved by coordinator",
          );
          setMessage("Complaint cancelled successfully.");
          load();
        } catch (err) {
          setError(getApiError(err, "Failed to approve cancellation."));
        }
      },
    });
  };

  const handleRejectCancellationSubmit = async (e) => {
    e.preventDefault();
    if (!rejectCancellationReason.trim()) {
      setError("A rejection reason is required.");
      return;
    }
    setSubmittingRejectCancellation(true);
    setError("");
    try {
      await complaintService.rejectCancellation(
        complaintId,
        rejectCancellationReason.trim(),
      );
      setMessage(
        "Cancellation request rejected. Complaint restored to active workflow.",
      );
      setShowRejectCancellationModal(false);
      load();
    } catch (err) {
      setError(getApiError(err, "Failed to reject cancellation."));
    } finally {
      setSubmittingRejectCancellation(false);
    }
  };

  const handleCommentSubmit = async (e) => {
    e.preventDefault();
    if (!commentText.trim()) return;
    setSubmittingComment(true);
    setError("");
    try {
      const response = await complaintService.addComment(
        complaintId,
        commentText.trim(),
        isCommentInternal,
      );
      setComments((prev) => [...prev, response.data]);
      setCommentText("");
      setIsCommentInternal(false);
    } catch (err) {
      setError(getApiError(err, "Failed to submit comment."));
    } finally {
      setSubmittingComment(false);
    }
  };

  const handleEscalateSubmit = async (e) => {
    e.preventDefault();
    if (!escalateReason.trim()) {
      setError("A reason is required to escalate.");
      return;
    }
    setEscalating(true);
    setMessage("");
    setError("");
    try {
      const response = await complaintService.escalate(
        complaintId,
        escalateReason.trim(),
      );
      setComplaint(response.data);
      setEscalateReason("");
      setMessage("Complaint escalated successfully.");
    } catch (err) {
      setError(getApiError(err, "Failed to escalate complaint."));
    } finally {
      setEscalating(false);
    }
  };

  const handleAttachmentUpload = async (e) => {
    const files = Array.from(e.target.files);
    if (files.length === 0) return;

    if (files.length > 5) {
      setError("Maximum of 5 files can be uploaded at once.");
      return;
    }

    setUploadingFile(true);
    setError("");
    setMessage("");

    try {
      const cat =
        user.role.toLowerCase() === "student" ? "Additional" : uploadCategory;
      const res = await attachmentService.upload(complaintId, files, cat);
      setAttachments((prev) => [...prev, ...res.data]);
      setMessage("Files uploaded successfully.");

      const compRes = await complaintService.getById(complaintId);
      setComplaint(compRes.data);
    } catch (err) {
      setError(getApiError(err, "Failed to upload attachments."));
    } finally {
      setUploadingFile(false);
      e.target.value = "";
    }
  };

  const handleAttachmentDelete = async (attachmentId) => {
    setError("");
    setMessage("");
    try {
      await attachmentService.delete(complaintId, attachmentId);
      setAttachments((prev) =>
        prev.filter((a) => a.attachment_id !== attachmentId),
      );
      setMessage("Image deleted successfully.");

      const compRes = await complaintService.getById(complaintId);
      setComplaint(compRes.data);
    } catch (err) {
      setError(getApiError(err, "Failed to delete image."));
    }
  };

  const handlePriorityUpdate = async (e) => {
    e.preventDefault();
    if (!priorityReason.trim()) {
      setError("A reason is required to change priority.");
      return;
    }
    setUpdatingPriority(true);
    setMessage("");
    setError("");
    try {
      const response = await complaintService.changePriority(
        complaintId,
        selectedPriority,
        priorityReason.trim(),
      );
      setComplaint(response.data);
      setPriorityReason("");
      setMessage("Priority updated successfully.");
    } catch (err) {
      setError(getApiError(err, "Failed to update priority."));
    } finally {
      setUpdatingPriority(false);
    }
  };

  const handleDirectDone = async () => {
    setMessage("");
    setError("");
    try {
      await complaintService.resolve(complaintId, {
        notes: "Work completed by coordinator",
        skip_photo: true,
      });
      setMessage("Complaint marked as Fixed.");
      load();
    } catch (err) {
      setError(getApiError(err, "Failed to mark as fixed."));
    }
  };

  const handleStartWork = async () => {
    setMessage("");
    setError("");
    try {
      await complaintService.startWork(complaintId);
      setMessage("Work marked in progress.");
      load();
    } catch (err) {
      setError(getApiError(err, "Failed to start work."));
    }
  };

  const handleProgressNoteSubmit = async (e) => {
    e.preventDefault();
    if (!progressNoteText.trim()) return;
    setSubmittingProgressNote(true);
    setMessage("");
    setError("");
    try {
      await complaintService.addProgressNote(
        complaintId,
        progressNoteText.trim(),
      );
      setMessage("Progress note logged successfully.");
      setProgressNoteText("");
      setShowProgressModal(false);
      load();
    } catch (err) {
      setError(getApiError(err, "Failed to add progress note."));
    } finally {
      setSubmittingProgressNote(false);
    }
  };

  const handlePauseSubmit = async (e) => {
    e.preventDefault();
    if (!pauseReasonText.trim()) {
      setError("Please specify reason for pausing work.");
      return;
    }
    setSubmittingPause(true);
    setMessage("");
    setError("");
    try {
      await complaintService.pause(complaintId, pauseReasonText.trim());
      setMessage("Complaint paused (Waiting for Parts).");
      setPauseReasonText("");
      setShowPauseModal(false);
      load();
    } catch (err) {
      setError(getApiError(err, "Failed to pause work."));
    } finally {
      setSubmittingPause(false);
    }
  };

  const handleResolveSubmit = async (e) => {
    e.preventDefault();
    const p = (complaint.priority || "Medium").toLowerCase();
    const isHighOrCrit = p === "high" || p === "critical";
    const hasExistingAfterRepair = attachments.some(
      (a) => (a.category || "").toLowerCase() === "after repair",
    );

    if (isHighOrCrit && !hasExistingAfterRepair && !resolvePhotoFile) {
      setError(
        "High and Critical priority complaints require an 'After Repair' photo before resolving.",
      );
      return;
    }

    if (
      !hasExistingAfterRepair &&
      !resolvePhotoFile &&
      !resolveNotesText.trim()
    ) {
      setError(
        "Resolution notes are mandatory when no 'After Repair' image is uploaded.",
      );
      return;
    }

    setSubmittingResolve(true);
    setMessage("");
    setError("");
    try {
      if (resolvePhotoFile) {
        await attachmentService.upload(
          complaintId,
          [resolvePhotoFile],
          "After Repair",
        );
      }
      await complaintService.resolve(complaintId, resolveNotesText.trim());
      setMessage("Complaint marked resolved!");
      setResolveNotesText("");
      setResolvePhotoFile(null);
      setShowResolveModal(false);
      load();
    } catch (err) {
      setError(getApiError(err, "Failed to mark complaint resolved."));
    } finally {
      setSubmittingResolve(false);
    }
  };

  const handleWardenVerifySubmit = async (verdict, notes) => {
    setSubmittingWardenVerify(true);
    setMessage("");
    setError("");
    try {
      await complaintService.wardenVerify(complaintId, verdict, notes);
      setMessage(`Warden verification submitted: ${verdict}.`);
      setShowWardenVerifyModal(false);
      setWardenVerdictNotes("");
      load();
    } catch (err) {
      setError(getApiError(err, "Failed to submit warden verification."));
    } finally {
      setSubmittingWardenVerify(false);
    }
  };

  const handleStudentConfirm = async () => {
    setMessage("");
    setError("");
    try {
      await complaintService.verify(complaintId);
      setMessage("Resolution verified and complaint permanently closed!");
      load();
    } catch (err) {
      setError(getApiError(err, "Failed to confirm resolution."));
    }
  };

  const handleStudentReopenSubmit = async (e) => {
    e.preventDefault();
    if (!studentReopenReason.trim()) {
      setError("Please provide a reason why the issue is still not fixed.");
      return;
    }
    setSubmittingStudentReopen(true);
    setMessage("");
    setError("");
    try {
      await complaintService.reopen(complaintId, studentReopenReason.trim());
      setMessage("Complaint reopened.");
      setStudentReopenReason("");
      setShowStudentReopenModal(false);
      load();
    } catch (err) {
      setError(getApiError(err, "Failed to reopen complaint."));
    } finally {
      setSubmittingStudentReopen(false);
    }
  };

  const handleAdminDecisionSubmit = async (e) => {
    e.preventDefault();
    if (!adminDecisionNotes.trim()) {
      setError("Decision notes are required.");
      return;
    }
    if (adminDecisionChoice === "Reopen" && !adminReassignCoord) {
      setError("Please select a coordinator to assign the reopened ticket to.");
      return;
    }
    setSubmittingAdminDecision(true);
    setMessage("");
    setError("");
    try {
      await complaintService.adminDecision(
        complaintId,
        adminDecisionChoice,
        adminDecisionNotes.trim(),
        adminDecisionChoice === "Reopen" ? adminReassignCoord : null,
      );
      setMessage(`Admin review decision applied: ${adminDecisionChoice}.`);
      setShowAdminDecisionModal(false);
      setAdminDecisionNotes("");
      load();
    } catch (err) {
      setError(getApiError(err, "Failed to apply admin decision."));
    } finally {
      setSubmittingAdminDecision(false);
    }
  };

  return {
    openEditModal,
    handleEditSubmit,
    handleDeleteComplaint,
    handleDeletionRequestSubmit,
    handleApproveDeletion,
    handleRejectDeletion,
    handleCancellationRequestSubmit,
    handleApproveCancellation,
    handleRejectCancellationSubmit,
    handleCommentSubmit,
    handleEscalateSubmit,
    handleAttachmentUpload,
    handleAttachmentDelete,
    handlePriorityUpdate,
    handleDirectDone,
    handleStartWork,
    handleProgressNoteSubmit,
    handlePauseSubmit,
    handleResolveSubmit,
    handleWardenVerifySubmit,
    handleStudentConfirm,
    handleStudentReopenSubmit,
    handleAdminDecisionSubmit,
  };
}
