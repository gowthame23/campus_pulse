import { useEffect, useMemo, useState } from "react";
import { useForm } from "react-hook-form";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import { getApiError } from "../api/axios.js";
import { useAuth } from "../context/AuthContext.jsx";
import { useLanguage } from "../context/LanguageContext.jsx";
import { attachmentService } from "../services/attachmentService.js";
import { complaintService } from "../services/complaintService.js";
import { departmentService } from "../services/departmentService.js";
import { locationService } from "../services/locationService.js";
import { userService } from "../services/userService.js";
import {  ROLES } from "../utils/constants.js";
import { useComplaintActionHandlers } from "./useComplaintActionHandlers.js";

export function useComplaintDetails() {
  const { complaintId } = useParams();
  const { user } = useAuth();
  const { t } = useLanguage();
  const locState = useLocation();
  const navigate = useNavigate();

  const [complaint, setComplaint] = useState(null);
  const [departments, setDepartments] = useState([]);
  const [locations, setLocations] = useState([]);
  const [coordinators, setCoordinators] = useState([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState(
    locState?.state?.isOther
      ? "Thank you for your information. Your submission has been received and routed to Administration for review."
      : "",
  );
  const [error, setError] = useState("");
  const [confirmAction, setConfirmAction] = useState(null);
  const { reset } = useForm();

  const [comments, setComments] = useState([]);
  const [commentText, setCommentText] = useState("");
  const [submittingComment, setSubmittingComment] = useState(false);
  const [selectedPriority, setSelectedPriority] = useState("Medium");
  const [priorityReason, setPriorityReason] = useState("");
  const [updatingPriority, setUpdatingPriority] = useState(false);

  const [attachments, setAttachments] = useState([]);
  const [attachmentUrls, setAttachmentUrls] = useState({});
  const [uploadCategory, setUploadCategory] = useState("Before Repair");
  const [allUsers, setAllUsers] = useState([]);

  const [showProgressModal, setShowProgressModal] = useState(false);
  const [progressNoteText, setProgressNoteText] = useState("");
  const [submittingProgressNote, setSubmittingProgressNote] = useState(false);

  const [showPauseModal, setShowPauseModal] = useState(false);
  const [pauseReasonText, setPauseReasonText] = useState("");
  const [submittingPause, setSubmittingPause] = useState(false);

  const [showResolveModal, setShowResolveModal] = useState(false);
  const [resolveNotesText, setResolveNotesText] = useState("");
  const [resolvePhotoFile, setResolvePhotoFile] = useState(null);
  const [submittingResolve, setSubmittingResolve] = useState(false);

  const [showWardenVerifyModal, setShowWardenVerifyModal] = useState(false);
  const [wardenVerdictChoice, setWardenVerdictChoice] = useState("Verified");
  const [wardenVerdictNotes, setWardenVerdictNotes] = useState("");
  const [submittingWardenVerify, setSubmittingWardenVerify] = useState(false);

  const [showStudentReopenModal, setShowStudentReopenModal] = useState(false);
  const [studentReopenReason, setStudentReopenReason] = useState("");
  const [submittingStudentReopen, setSubmittingStudentReopen] = useState(false);

  const [showAdminDecisionModal, setShowAdminDecisionModal] = useState(false);
  const [adminDecisionChoice, setAdminDecisionChoice] = useState("Close");
  const [adminDecisionNotes, setAdminDecisionNotes] = useState("");
  const [adminReassignCoord, setAdminReassignCoord] = useState("");
  const [submittingAdminDecision, setSubmittingAdminDecision] = useState(false);
  const [showAssignModal, setShowAssignModal] = useState(false);

  const [, setFeedbacks] = useState([]);
  const [feedbackRating] = useState(5);
  const [feedbackNote, setFeedbackNote] = useState("");
  const [, setSubmittingFeedback] = useState(false);

  const [showEditModal, setShowEditModal] = useState(false);
  const [editLocation, setEditLocation] = useState("");
  const [editDepartment, setEditDepartment] = useState("");
  const [editType, setEditType] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [editSubmitting, setEditSubmitting] = useState(false);

  const [showDeletionModal, setShowDeletionModal] = useState(false);
  const [deletionReasonInput, setDeletionReasonInput] = useState("");
  const [submittingDeletionRequest, setSubmittingDeletionRequest] =
    useState(false);

  const [showCancellationModal, setShowCancellationModal] = useState(false);
  const [cancellationReasonInput, setCancellationReasonInput] = useState("");
  const [submittingCancellationRequest, setSubmittingCancellationRequest] =
    useState(false);

  const [showRejectCancellationModal, setShowRejectCancellationModal] =
    useState(false);
  const [rejectCancellationReason, setRejectCancellationReason] = useState("");
  const [submittingRejectCancellation, setSubmittingRejectCancellation] =
    useState(false);

  const [isCommentInternal, setIsCommentInternal] = useState(false);
  const [escalateReason, setEscalateReason] = useState("");
  const [escalating, setEscalating] = useState(false);
  const [uploadingFile, setUploadingFile] = useState(false);

  const isOwner =
    user &&
    complaint &&
    (user.user_id === complaint.created_by ||
      user.id === complaint.created_by ||
      user.email === complaint.created_by);

  const statusNormalized = useMemo(() => {
    const s = String(complaint?.status || "Complaint Raised").toLowerCase();
    if (
      s.includes("raised") ||
      s.includes("star") ||
      s.includes("submit") ||
      s.includes("pend")
    )
      return "Complaint Raised";
    if (
      s.includes("going") ||
      s.includes("progress") ||
      s.includes("assign") ||
      s.includes("part")
    )
      return "Going On";
    if (
      s.includes("fix") ||
      s.includes("done") ||
      s.includes("close") ||
      s.includes("verif") ||
      s.includes("resolv")
    )
      return "Fixed";
    return complaint?.status || "Complaint Raised";
  }, [complaint?.status]);

  const isAssigned =
    Boolean(complaint?.assigned_to) ||
    !["Submitted", "Pending"].includes(complaint?.status);
  const canStudentEditOrDelete =
    isOwner &&
    (user?.role === ROLES.STUDENT ||
      (user?.role || "").toLowerCase() === "student") &&
    complaint?.status === "Submitted" &&
    !isAssigned;
  const canStudentRequestCancellation =
    isOwner &&
    (user?.role === ROLES.STUDENT ||
      (user?.role || "").toLowerCase() === "student") &&
    isAssigned &&
    complaint?.status !== "Cancelled" &&
    !complaint?.status?.startsWith("Closed") &&
    complaint?.status !== "Cancellation Requested";

  const availableEditDepartments = useMemo(() => {
    if (!editLocation) return [];

    const locObj = (locations || []).find(
      (l) => l.location_id === editLocation || l.name === editLocation,
    );
    const locId = locObj ? locObj.location_id : editLocation;
    const locType = locObj ? locObj.location_type || locObj.name : editLocation;

    const typeToTemplateId = {
      Hostel: "LOC_HOSTEL_A",
      "Academic Block": "LOC_ACADEMIC",
      Mess: "LOC_MESS",
      "Student Activity Center": "LOC_SAC",
      "Sports Complex": "LOC_SPORTS",
      "Other / Not Sure": "LOC_OTHER",
    };
    const templateId =
      typeToTemplateId[locType] ||
      (locObj ? typeToTemplateId[locObj.name] : null);

    return (departments || []).filter(
      (d) =>
        d.location_id === locId ||
        d.location_id === locType ||
        (templateId && d.location_id === templateId),
    );
  }, [editLocation, departments, locations]);

  const availableEditIssues = useMemo(() => {
    if (!editLocation || !editDepartment) return [];

    const deptObj = availableEditDepartments.find(
      (d) =>
        d.department_id === editDepartment ||
        d.id === editDepartment ||
        d.name === editDepartment,
    );
    if (!deptObj) return [];

    return deptObj.complaint_types || [];
  }, [editLocation, editDepartment, availableEditDepartments]);

  const department = useMemo(
    () =>
      departments.find(
        (item) => item.department_id === complaint?.department_id,
      ),
    [departments, complaint],
  );
  const location = useMemo(
    () => locations.find((item) => item.location_id === complaint?.location_id),
    [locations, complaint],
  );

  const coordinatorUser = useMemo(() => {
    return (
      (allUsers || []).find(
        (u) =>
          u.user_id === complaint?.assigned_to ||
          u.email === complaint?.assigned_to ||
          u.id === complaint?.assigned_to,
      ) || null
    );
  }, [allUsers, complaint?.assigned_to]);

  const wardenUser = useMemo(() => {
    return (
      (allUsers || []).find(
        (u) =>
          u.user_id === location?.in_charge_id ||
          u.id === location?.in_charge_id ||
          (u.role === "location_in_charge" &&
            u.location_id === complaint?.location_id),
      ) || null
    );
  }, [allUsers, location?.in_charge_id, complaint?.location_id]);

  const userRole = (user?.role || "").toLowerCase();
  const isCoordinator = userRole === "coordinator";
  const isWarden = userRole === "location_in_charge" || userRole === "warden";
  const isAppManager = userRole === "app_manager";
  const isAdmin = userRole === "administrator" || userRole === "admin";

  const canDirectDelete =
    user && [ROLES.ADMINISTRATOR, ROLES.APP_MANAGER].includes(user.role);
  const canRequestDelete =
    user && [ROLES.COORDINATOR, ROLES.LOCATION_IN_CHARGE].includes(user.role);
  const canDeleteTicket =
    canDirectDelete || canRequestDelete || canStudentEditOrDelete;

  const isLocationWarden =
    isWarden &&
    (location?.in_charge_id === user?.user_id ||
      user?.location_id === complaint?.location_id ||
      isAdmin);

  const isSelfWorkOnTicket =
    user?.user_id === complaint?.assigned_to ||
    user?.email === complaint?.assigned_to ||
    user?.user_id === complaint?.created_by;

  const canWardenVerify =
    (isLocationWarden || isAdmin) &&
    Boolean(
      complaint?.requires_warden_check ||
      complaint?.status === "Pending Warden Verification",
    ) &&
    !isSelfWorkOnTicket;

  const canChangePriority =
    user && (isAdmin || isAppManager || isLocationWarden);

  const canEscalate =
    user &&
    [ROLES.COORDINATOR, ROLES.LOCATION_IN_CHARGE, ROLES.APP_MANAGER].includes(
      user.role,
    ) &&
    !["Closed", "Closed (Auto Closed)"].includes(complaint?.status);

  const canUploadAttachments = useMemo(() => {
    if (!user || !complaint) return false;
    const uRole = (user.role || "").toLowerCase();
    if (["Closed", "Closed (Auto Closed)"].includes(complaint.status))
      return false;
    if (uRole === "student") return complaint.created_by === user.user_id;
    if (uRole === "coordinator") return complaint.assigned_to === user.user_id;
    return false;
  }, [user, complaint]);

  async function load(silent = false) {
    if (!silent) setLoading(true);
    setError("");
    try {
      const [
        complaintResponse,
        departmentResponse,
        locationResponse,
        commentsResponse,
        attachmentsResponse,
        usersResponse,
        feedbackResponse,
      ] = await Promise.all([
        complaintService.getById(complaintId),
        departments.length > 0
          ? Promise.resolve({ data: departments })
          : departmentService.list().catch(() => ({ data: [] })),
        locations.length > 0
          ? Promise.resolve({ data: locations })
          : locationService.list().catch(() => ({ data: [] })),
        complaintService.getComments(complaintId).catch(() => ({ data: [] })),
        attachmentService.list(complaintId).catch(() => ({ data: [] })),
        // GET /users is admin/app-manager only; other roles would just get a 403.
        allUsers.length > 0
          ? Promise.resolve({ data: allUsers })
          : [ROLES.ADMINISTRATOR, ROLES.APP_MANAGER].includes(user?.role)
            ? userService.list().catch(() => ({ data: [] }))
            : Promise.resolve({ data: [] }),
        complaintService.getFeedback(complaintId).catch(() => ({ data: [] })),
      ]);
      setComplaint(complaintResponse.data);
      if (departments.length === 0)
        setDepartments(departmentResponse.data || []);
      if (locations.length === 0) setLocations(locationResponse.data || []);
      setComments(commentsResponse.data || []);
      setAttachments(attachmentsResponse.data || []);
      setFeedbacks(feedbackResponse.data || []);
      if (allUsers.length === 0) {
        const userList = usersResponse.data || [];
        setAllUsers(userList);
        setCoordinators(
          userList.filter(
            (u) => (u.role || "").toLowerCase() === "coordinator",
          ),
        );
      }
      setSelectedPriority(complaintResponse.data.priority || "Medium");
    } catch (err) {
      if (!silent) setError(getApiError(err, "Unable to load complaint."));
    } finally {
      if (!silent) setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [complaintId, user?.role]);

  useEffect(() => {
    const handleWsEvent = (evt) => {
      const detail = evt?.detail;
      if (
        !detail ||
        !detail.complaint_id ||
        detail.complaint_id === complaintId
      ) {
        load(true);
      }
    };
    const handleLiveSync = () => load(true);

    window.addEventListener("campus-pulse-ws-event", handleWsEvent);
    window.addEventListener("campus-pulse-reconnected", handleLiveSync);
    window.addEventListener("campus-pulse-poll", handleLiveSync);

    return () => {
      window.removeEventListener("campus-pulse-ws-event", handleWsEvent);
      window.removeEventListener("campus-pulse-reconnected", handleLiveSync);
      window.removeEventListener("campus-pulse-poll", handleLiveSync);
    };
  }, [complaintId, user?.role]);

  useEffect(() => {
    let active = true;
    const loadedUrls = {};

    Promise.all(
      attachments.map(async (attachment) => {
        try {
          const response = await attachmentService.download(
            complaintId,
            attachment.attachment_id,
          );
          const blobUrl = URL.createObjectURL(response.data);
          if (active) {
            loadedUrls[attachment.attachment_id] = blobUrl;
          } else {
            URL.revokeObjectURL(blobUrl);
          }
        } catch {
          // Keep unavailable attachments without a preview URL.
        }
      }),
    ).then(() => {
      if (active) {
        setAttachmentUrls(loadedUrls);
      } else {
        Object.values(loadedUrls).forEach((url) => URL.revokeObjectURL(url));
      }
    });

    return () => {
      active = false;
      Object.values(loadedUrls).forEach((url) => URL.revokeObjectURL(url));
    };
  }, [attachments, complaintId]);

  const askConfirm = (config) => setConfirmAction(config);

  const actions = useComplaintActionHandlers({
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
    reset,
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
    feedbackRating,
    feedbackNote,
    setFeedbacks,
    setFeedbackNote,
    setSubmittingFeedback,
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
  });

  return {
    complaintId,
    user,
    t,
    complaint,
    setComplaint,
    departments,
    locations,
    coordinators,
    loading,
    message,
    setMessage,
    error,
    setError,
    confirmAction,
    setConfirmAction,
    comments,
    commentText,
    setCommentText,
    submittingComment,
    selectedPriority,
    setSelectedPriority,
    priorityReason,
    setPriorityReason,
    updatingPriority,
    attachments,
    attachmentUrls,
    uploadCategory,
    setUploadCategory,
    coordinatorUser,
    wardenUser,
    department,
    location,
    isOwner,
    statusNormalized,
    canStudentEditOrDelete,
    canStudentRequestCancellation,
    availableEditDepartments,
    availableEditIssues,
    showProgressModal,
    setShowProgressModal,
    progressNoteText,
    setProgressNoteText,
    submittingProgressNote,
    showPauseModal,
    setShowPauseModal,
    pauseReasonText,
    setPauseReasonText,
    submittingPause,
    showResolveModal,
    setShowResolveModal,
    resolveNotesText,
    setResolveNotesText,
    resolvePhotoFile,
    setResolvePhotoFile,
    submittingResolve,
    showWardenVerifyModal,
    setShowWardenVerifyModal,
    wardenVerdictChoice,
    setWardenVerdictChoice,
    wardenVerdictNotes,
    setWardenVerdictNotes,
    submittingWardenVerify,
    showStudentReopenModal,
    setShowStudentReopenModal,
    studentReopenReason,
    setStudentReopenReason,
    submittingStudentReopen,
    showAdminDecisionModal,
    setShowAdminDecisionModal,
    adminDecisionChoice,
    setAdminDecisionChoice,
    adminDecisionNotes,
    setAdminDecisionNotes,
    adminReassignCoord,
    setAdminReassignCoord,
    submittingAdminDecision,
    showAssignModal,
    setShowAssignModal,
    showEditModal,
    setShowEditModal,
    editLocation,
    setEditLocation,
    editDepartment,
    setEditDepartment,
    editType,
    setEditType,
    editDescription,
    setEditDescription,
    editSubmitting,
    showDeletionModal,
    setShowDeletionModal,
    deletionReasonInput,
    setDeletionReasonInput,
    submittingDeletionRequest,
    canDirectDelete,
    canRequestDelete,
    canDeleteTicket,
    showCancellationModal,
    setShowCancellationModal,
    cancellationReasonInput,
    setCancellationReasonInput,
    submittingCancellationRequest,
    showRejectCancellationModal,
    setShowRejectCancellationModal,
    rejectCancellationReason,
    setRejectCancellationReason,
    submittingRejectCancellation,
    isCoordinator,
    isAppManager,
    isAdmin,
    canWardenVerify,
    canChangePriority,
    canEscalate,
    canUploadAttachments,
    isCommentInternal,
    setIsCommentInternal,
    escalateReason,
    setEscalateReason,
    escalating,
    uploadingFile,
    load,
    ...actions,
  };
}
