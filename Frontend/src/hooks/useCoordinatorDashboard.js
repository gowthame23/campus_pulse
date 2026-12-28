import { useEffect, useMemo, useState } from "react";
import { useAuth } from "../context/AuthContext.jsx";
import { useLanguage } from "../context/LanguageContext.jsx";
import { useAsyncData } from "./useAsyncData.js";
import { complaintService } from "../services/complaintService.js";
import { departmentService } from "../services/departmentService.js";
import { leaveService } from "../services/leaveService.js";
import { locationService } from "../services/locationService.js";
import { setupService } from "../services/setupService.js";
import { teamService } from "../services/teamService.js";

export const getLocationName = (locId, locations = []) => {
  if (!locId) return "";
  const match = (locations || []).find(
    (l) => l.location_id === locId || l.name === locId,
  );
  if (match && match.name) return match.name;
  return locId;
};

export function useCoordinatorDashboard() {
  const { user } = useAuth();
  const { t } = useLanguage();

  const presetNotes = [
    { code: "NEED_PARTS", label: t("presets.need_parts", "Need parts") },
    {
      code: "WAITING_ACCESS",
      label: t("presets.waiting_access", "Waiting for access"),
    },
    { code: "WORKSHOP", label: t("presets.workshop", "Sent to workshop") },
    {
      code: "INVESTIGATING",
      label: t("presets.investigating", "Investigating on site"),
    },
  ];

  const [activeTab, setActiveTab] = useState("to_assign");
  const [toastMessage, setToastMessage] = useState("");
  const [toastTone, setToastTone] = useState("success");

  const [assignModalComplaint, setAssignModalComplaint] = useState(null);
  const [showLeaveModal, setShowLeaveModal] = useState(false);

  const [selectedComplaint, setSelectedComplaint] = useState(null);
  const [showResolveModal, setShowResolveModal] = useState(false);
  const [resolveNotesText, setResolveNotesText] = useState("");
  const [resolvePreset, setResolvePreset] = useState("");
  const [proofUrl, setProofUrl] = useState("");
  const [isPhotoSkipped, setIsPhotoSkipped] = useState(false);
  const [photoSkipReason, setPhotoSkipReason] = useState("");
  const [submittingResolve, setSubmittingResolve] = useState(false);
  const [resolveError, setResolveError] = useState("");

  const [showPartsModal, setShowPartsModal] = useState(false);
  const [partsReason, setPartsReason] = useState("");
  const [partsExpectedDate, setPartsExpectedDate] = useState("");
  const [pausingParts, setPausingParts] = useState(false);

  const [showWrongLocModal, setShowWrongLocModal] = useState(false);
  const [newLocationId, setNewLocationId] = useState("");
  const [wrongLocNote, setWrongLocNote] = useState("");
  const [reportingWrongLoc, setReportingWrongLoc] = useState(false);

  const [showReturnModal, setShowReturnModal] = useState(false);
  const [returnReason, setReturnReason] = useState("");
  const [returning, setReturning] = useState(false);

  const [openMenuComplaintId, setOpenMenuComplaintId] = useState(null);

  const {
    data: dashboardData,
    loading,
    reload,
  } = useAsyncData(
    async () => {
      const [compRes, locRes, deptRes, teamsRes, leavesRes, statsRes] =
        await Promise.all([
          complaintService
            .list({ include_archived: false })
            .catch(() => ({ data: [] })),
          locationService.list().catch(() => ({ data: [] })),
          departmentService.list().catch(() => ({ data: [] })),
          teamService.list({ active_only: true }).catch(() => ({ data: [] })),
          leaveService.list({ active_only: true }).catch(() => ({ data: [] })),
          complaintService.getCoordinatorStats().catch(() => ({ data: {} })),
        ]);

      return {
        complaints: compRes.data?.complaints || compRes.data || [],
        locations: locRes.data || locRes || [],
        departments: deptRes.data || deptRes || [],
        teams: teamsRes.data || teamsRes || [],
        leaves: leavesRes.data || leavesRes || [],
        stats: statsRes.data || statsRes || {},
      };
    },
    {
      complaints: [],
      locations: [],
      departments: [],
      teams: [],
      leaves: [],
      stats: {},
    },
  );

  const complaints = dashboardData?.complaints || [];
  const locations = dashboardData?.locations || [];
  const teams = dashboardData?.teams || [];
  const leaves = dashboardData?.leaves || [];
  const stats = dashboardData?.stats || {};

  const myPrimaryTeams = useMemo(
    () => teams.filter((tItem) => tItem.coordinator_id === user?.user_id),
    [teams, user],
  );

  const todayStr = new Date().toISOString().slice(0, 10);

  const actingTeams = useMemo(() => {
    return teams.filter((tItem) => {
      if (tItem.backup_coordinator_id !== user?.user_id) return false;
      const primaryOnLeave = leaves.some(
        (l) =>
          l.user_id === tItem.coordinator_id &&
          l.from_date <= todayStr &&
          todayStr <= l.to_date,
      );
      return primaryOnLeave;
    });
  }, [teams, leaves, user, todayStr]);

  const controlledTeamIds = useMemo(() => {
    const ids = new Set(myPrimaryTeams.map((tItem) => tItem.team_id));
    actingTeams.forEach((tItem) => ids.add(tItem.team_id));
    return ids;
  }, [myPrimaryTeams, actingTeams]);

  const toAssignComplaints = useMemo(() => {
    return complaints
      .filter((c) => {
        const isNotClosed = !c.status?.startsWith("Closed");
        const needsAssign =
          !c.assigned_to ||
          c.status === "Submitted" ||
          c.status === "Awaiting Coordinator Assignment";
        if (!isNotClosed || !needsAssign) return false;
        if (c.team_id && controlledTeamIds.has(c.team_id)) return true;
        return teams.some(
          (tItem) =>
            controlledTeamIds.has(tItem.team_id) &&
            tItem.department_id === c.department_id &&
            tItem.location_ids?.includes(c.location_id),
        );
      })
      .sort((a, b) => {
        const getDeadlineMs = (comp) => {
          const deadlineHours =
            { Critical: 0.5, High: 2, Medium: 4, Low: 8 }[comp.priority] || 4;
          const start = new Date(
            comp.awaiting_assign_since || comp.created_at || 0,
          ).getTime();
          return start + deadlineHours * 3600 * 1000;
        };
        return getDeadlineMs(a) - getDeadlineMs(b);
      });
  }, [complaints, controlledTeamIds, teams]);

  const teamBoardComplaints = useMemo(() => {
    return complaints.filter((c) => {
      const isNotClosed = !c.status?.startsWith("Closed");
      const hasWorker = Boolean(c.assigned_to) && c.status !== "Submitted";
      if (!isNotClosed || !hasWorker) return false;
      if (c.team_id && controlledTeamIds.has(c.team_id)) return true;
      return teams.some(
        (tItem) =>
          controlledTeamIds.has(tItem.team_id) &&
          tItem.department_id === c.department_id &&
          tItem.location_ids?.includes(c.location_id),
      );
    });
  }, [complaints, controlledTeamIds, teams]);

  const myJobs = useMemo(() => {
    return complaints.filter((c) => {
      const isMine = c.assigned_to === user?.user_id;
      const isNotClosed = !c.status?.startsWith("Closed");
      return isMine && isNotClosed;
    });
  }, [complaints, user]);

  const handleStartWork = async (job) => {
    try {
      await complaintService.startWork(job.complaint_id);
      setToastTone("success");
      setToastMessage("Work started! Status is now Going On.");
      reload();
    } catch (err) {
      setToastTone("danger");
      setToastMessage(err.response?.data?.detail || "Failed to start work.");
    }
  };

  const handleDoneWork = async (job) => {
    try {
      await complaintService.resolve(job.complaint_id, {
        notes: "Work completed by coordinator",
        skip_photo: true,
      });
      setToastTone("success");
      setToastMessage("Complaint marked as Fixed!");
      reload();
    } catch {
      setToastTone("danger");
      setToastMessage("Failed to mark complaint as fixed.");
    }
  };

  const handlePresetNote = async (job, presetObj) => {
    try {
      await complaintService.recordProgress(
        job.complaint_id,
        presetObj.label,
        null,
        presetObj.code,
      );
      setToastTone("success");
      setToastMessage(
        t("employee.toast_progress_note", { note: presetObj.label }),
      );
      setOpenMenuComplaintId(null);
      reload();
    } catch (err) {
      setToastTone("danger");
      setToastMessage(
        err.response?.data?.detail || "Failed to log progress note.",
      );
    }
  };

  const handleOpenResolveModal = (c) => {
    setSelectedComplaint(c);
    setResolveNotesText("");
    setResolvePreset("");
    setProofUrl("");
    setIsPhotoSkipped(false);
    setPhotoSkipReason("");
    setResolveError("");
    setShowResolveModal(true);
    setOpenMenuComplaintId(null);
  };

  const handleConfirmResolve = async (e) => {
    e.preventDefault();
    if (!selectedComplaint) return;

    const studentHadPhoto = Boolean(selectedComplaint.attachment_url);
    if (studentHadPhoto && !proofUrl.trim() && !isPhotoSkipped) {
      setResolveError(
        "Photo is required when student provided a photo (or check Skip Photo).",
      );
      return;
    }
    if (
      !studentHadPhoto &&
      !proofUrl.trim() &&
      !resolveNotesText.trim() &&
      !resolvePreset
    ) {
      setResolveError(
        "Please provide resolution notes or select a preset note.",
      );
      return;
    }

    setSubmittingResolve(true);
    setResolveError("");
    try {
      await complaintService.resolve(selectedComplaint.complaint_id, {
        notes: resolveNotesText.trim() || undefined,
        preset_code: resolvePreset || undefined,
        proof_url: proofUrl.trim() || undefined,
        skip_photo: isPhotoSkipped,
        photo_skip_reason: isPhotoSkipped ? photoSkipReason.trim() : undefined,
      });
      setToastTone("success");
      setToastMessage(
        t("employee.toast_resolved", "Complaint marked resolved!"),
      );
      setShowResolveModal(false);
      setSelectedComplaint(null);
      reload();
    } catch (err) {
      setResolveError(
        err.response?.data?.detail || "Failed to resolve complaint.",
      );
    } finally {
      setSubmittingResolve(false);
    }
  };

  const handleConfirmParts = async () => {
    if (!partsReason.trim()) return;
    setPausingParts(true);
    try {
      await complaintService.block(
        selectedComplaint.complaint_id,
        partsReason.trim(),
        partsExpectedDate || null,
      );
      setToastTone("success");
      setToastMessage(
        t(
          "employee.toast_waiting_parts",
          "Complaint marked Waiting for Parts.",
        ),
      );
      setShowPartsModal(false);
      setSelectedComplaint(null);
      setPartsReason("");
      setPartsExpectedDate("");
      reload();
    } catch (err) {
      setToastTone("danger");
      setToastMessage(
        err.response?.data?.detail || "Failed to pause for parts.",
      );
    } finally {
      setPausingParts(false);
    }
  };

  const handleConfirmWrongLocation = async () => {
    if (!newLocationId) return;
    setReportingWrongLoc(true);
    try {
      const relocatedId = selectedComplaint.complaint_id;
      await complaintService.reportWrongLocation(
        relocatedId,
        newLocationId,
        wrongLocNote.trim(),
      );
      setToastTone("success");
      setToastMessage(
        t(
          "employee.toast_location_updated",
          "Wrong location updated. Re-routed to the correct team.",
        ),
      );
      setShowWrongLocModal(false);
      setSelectedComplaint(null);
      setNewLocationId("");
      setWrongLocNote("");
      reload();
    } catch (err) {
      setToastTone("danger");
      setToastMessage(
        err.response?.data?.detail || "Failed to update location.",
      );
    } finally {
      setReportingWrongLoc(false);
    }
  };

  const handleConfirmReturn = async () => {
    if (!returnReason.trim()) return;
    setReturning(true);
    try {
      await complaintService.returnToCoordinator(
        selectedComplaint.complaint_id,
        returnReason.trim(),
      );
      setToastTone("success");
      setToastMessage(t("employee.toast_returned", "Returned job to queue."));
      setShowReturnModal(false);
      setSelectedComplaint(null);
      setReturnReason("");
      reload();
    } catch (err) {
      setToastTone("danger");
      setToastMessage(err.response?.data?.detail || "Failed to return job.");
    } finally {
      setReturning(false);
    }
  };

  const [teamMembersList, setTeamMembersList] = useState([]);
  const [loadingMembers, setLoadingMembers] = useState(false);
  const [slipData, setSlipData] = useState(null);

  const loadAllTeamMembers = async () => {
    setLoadingMembers(true);
    try {
      const res = await teamService.listEmployeesOverview();
      const allEmps = res.data || res || [];
      const userDept = user?.department_id;
      const relevant = allEmps.filter((emp) => {
        if (!userDept) return true;
        const memberships = emp.memberships || [];
        const hasDept = memberships.some((m) => m.department_id === userDept);
        return hasDept || emp.department_id === userDept;
      });
      setTeamMembersList(relevant.length > 0 ? relevant : allEmps);
    } catch (err) {
      console.error("Failed to load staff workforce:", err);
    } finally {
      setLoadingMembers(false);
    }
  };

  useEffect(() => {
    if (activeTab === "team_members") {
      loadAllTeamMembers();
    }
  }, [activeTab, myPrimaryTeams, actingTeams]);

  const handleResetWorkerPassword = async (member) => {
    try {
      const res = await setupService.resetTeamMemberPassword(
        member.team_id,
        member.user_id,
      );
      setSlipData(res);
    } catch (err) {
      setToastTone("danger");
      setToastMessage(
        err.response?.data?.detail || "Failed to reset worker password.",
      );
    }
  };

  return {
    user,
    t,
    presetNotes,
    activeTab,
    setActiveTab,
    toastMessage,
    setToastMessage,
    toastTone,
    setToastTone,
    assignModalComplaint,
    setAssignModalComplaint,
    showLeaveModal,
    setShowLeaveModal,
    selectedComplaint,
    setSelectedComplaint,
    showResolveModal,
    setShowResolveModal,
    resolveNotesText,
    setResolveNotesText,
    resolvePreset,
    setResolvePreset,
    proofUrl,
    setProofUrl,
    isPhotoSkipped,
    setIsPhotoSkipped,
    photoSkipReason,
    setPhotoSkipReason,
    submittingResolve,
    resolveError,
    showPartsModal,
    setShowPartsModal,
    partsReason,
    setPartsReason,
    partsExpectedDate,
    setPartsExpectedDate,
    pausingParts,
    showWrongLocModal,
    setShowWrongLocModal,
    newLocationId,
    setNewLocationId,
    wrongLocNote,
    setWrongLocNote,
    reportingWrongLoc,
    showReturnModal,
    setShowReturnModal,
    returnReason,
    setReturnReason,
    returning,
    openMenuComplaintId,
    setOpenMenuComplaintId,
    loading,
    reload,
    locations,
    leaves,
    stats,
    actingTeams,
    toAssignComplaints,
    teamBoardComplaints,
    myJobs,
    handleStartWork,
    handleDoneWork,
    handlePresetNote,
    handleOpenResolveModal,
    handleConfirmResolve,
    handleConfirmParts,
    handleConfirmWrongLocation,
    handleConfirmReturn,
    teamMembersList,
    loadingMembers,
    slipData,
    setSlipData,
    loadAllTeamMembers,
    handleResetWorkerPassword,
  };
}
