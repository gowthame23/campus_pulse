import { useEffect, useMemo, useState } from "react";
import { useAuth } from "../context/AuthContext.jsx";
import { useAsyncData } from "./useAsyncData.js";
import { announcementService } from "../services/announcementService.js";
import { complaintService } from "../services/complaintService.js";
import { locationService } from "../services/locationService.js";
import { notificationService } from "../services/notificationService.js";
import { teamService } from "../services/teamService.js";

const getLocationName = (locId, locations = []) => {
  if (!locId) return "";
  const match = (locations || []).find(
    (l) => l.location_id === locId || l.name === locId,
  );
  if (match && match.name) return match.name;
  const idStr = String(locId).trim();
  const knownMap = {
    LOC_HOSTEL_A: "Hostel Block A",
    LOC_HOSTEL_B: "Hostel Block B",
    LOC_HOSTEL_C: "Hostel Block C",
    LOC_ACADEMIC: "Academic Block",
    LOC_MESS: "Mess Hall",
    LOC_SAC: "Student Activity Center",
    LOC_SPORTS: "Sports Complex",
    LOC_OTHER: "Other Campus Location",
  };
  if (knownMap[idStr]) return knownMap[idStr];
  return idStr;
};

export function useLocationDashboardData() {
  const { user } = useAuth();

  const [toastMessage, setToastMessage] = useState("");
  const [toastTone, setToastTone] = useState("success");

  const [priorityModalTicket, setPriorityModalTicket] = useState(null);
  const [newPriority, setNewPriority] = useState("Medium");
  const [priorityChangeReason, setPriorityChangeReason] = useState("");
  const [submittingPriority, setSubmittingPriority] = useState(false);

  const [rejectModalTicket, setRejectModalTicket] = useState(null);
  const [rejectReason, setRejectReason] = useState("");
  const [submittingReject, setSubmittingReject] = useState(false);

  const [verifyModalTicket, setVerifyModalTicket] = useState(null);
  const [verifyNotes, setVerifyNotes] = useState("");
  const [submittingVerify, setSubmittingVerify] = useState(false);

  const [coordinatorStats, setCoordinatorStats] = useState([]);
  const [loadingStats, setLoadingStats] = useState(false);

  const [assignModalComplaint, setAssignModalComplaint] = useState(null);
  const [filterLeaveOnly, setFilterLeaveOnly] = useState(false);

  const {
    data: dashboardData,
    loading,
    error,
    reload,
  } = useAsyncData(
    async () => {
      const [compRes, ancRes, notifRes, locRes, teamsRes] = await Promise.all([
        complaintService.list().catch(() => ({ data: [] })),
        announcementService.list().catch(() => ({ data: [] })),
        notificationService
          .listPaginated({ limit: 5 })
          .then((res) => ({ data: res.data.items }))
          .catch(() => ({ data: [] })),
        locationService.list().catch(() => ({ data: [] })),
        teamService.list({ active_only: true }).catch(() => ({ data: [] })),
      ]);
      return {
        complaints: compRes.data || [],
        announcements: ancRes.data || [],
        notifications: notifRes.data || [],
        locations: locRes.data || [],
        teams: teamsRes.data || teamsRes || [],
      };
    },
    {
      complaints: [],
      announcements: [],
      notifications: [],
      locations: [],
      teams: [],
    },
  );

  const complaints = dashboardData?.complaints || [];
  const locations = dashboardData?.locations || [];
  const teams = dashboardData?.teams || [];

  const watchListComplaints = useMemo(() => {
    return complaints.filter((c) => {
      const isNotClosed = ![
        "Closed",
        "Closed (Auto Closed)",
        "Rejected",
      ].includes(c.status);
      if (!isNotClosed) return false;
      if (filterLeaveOnly && !c.assignee_on_leave_flag) return false;
      return true;
    });
  }, [complaints, filterLeaveOnly]);

  const locationTitle = useMemo(() => {
    return (
      user?.location_name ||
      getLocationName(user?.location_id, locations) ||
      "Assigned Location"
    );
  }, [user, locations]);

  useEffect(() => {
    async function loadStats() {
      setLoadingStats(true);
      try {
        const res = await complaintService.getCoordinatorStats();
        setCoordinatorStats(res.data || []);
      } catch {
        setCoordinatorStats([]);
      } finally {
        setLoadingStats(false);
      }
    }
    loadStats();
  }, []);

  const needsMyVerificationComplaints = useMemo(() => {
    return complaints.filter((c) => {
      const needsInspection = Boolean(
        c.requires_warden_check || c.status === "Pending Warden Verification",
      );
      if (!needsInspection) return false;
      if (user?.location_id && c.location_id !== user.location_id) return false;
      return true;
    });
  }, [complaints, user]);

  const activeProblems = useMemo(() => {
    return complaints.filter(
      (c) => !["Closed", "Closed (Auto Closed)", "Rejected"].includes(c.status),
    );
  }, [complaints]);

  const overdueComplaints = useMemo(() => {
    return complaints.filter(
      (c) =>
        c.is_overdue || c.status === "Overdue" || c.sla_status === "Breached",
    );
  }, [complaints]);

  const unclaimedComplaints = useMemo(() => {
    return complaints.filter((c) => {
      if (user?.location_id && c.location_id !== user.location_id) return false;
      return (
        (c.status === "Submitted" ||
          c.status === "Pending" ||
          !c.assigned_to) &&
        c.accept_due_at &&
        new Date(c.accept_due_at) < new Date()
      );
    });
  }, [complaints, user]);

  const blockedTooLongComplaints = useMemo(() => {
    return complaints.filter((c) => {
      if (user?.location_id && c.location_id !== user.location_id) return false;
      if (c.status !== "Waiting for Parts") return false;
      if (c.paused_at) {
        const pausedMs = Date.now() - new Date(c.paused_at).getTime();
        return pausedMs > 72 * 3600 * 1000;
      }
      return false;
    });
  }, [complaints, user]);

  const photoSkipComplaints = useMemo(() => {
    return complaints.filter((c) => {
      if (user?.location_id && c.location_id !== user.location_id) return false;
      return (
        c.photo_skipped || (c.photo_skip_streak && c.photo_skip_streak >= 2)
      );
    });
  }, [complaints, user]);

  const handlePhotoMismatch = async (ticket) => {
    try {
      await complaintService.wardenVerify(
        ticket.complaint_id,
        "Not Fixed",
        "Photo does not match the actual reported issue or repair work.",
        { photo_mismatch: true },
      );
      setToastTone("success");
      setToastMessage(
        `Ticket ${ticket.complaint_id} flagged for photo mismatch and returned to coordinator.`,
      );
      reload();
    } catch (err) {
      setToastTone("danger");
      setToastMessage(
        err.response?.data?.detail || "Photo mismatch submission failed.",
      );
    }
  };

  const handleVerifyFixed = async () => {
    if (!verifyModalTicket) return;
    setSubmittingVerify(true);
    try {
      await complaintService.wardenVerify(
        verifyModalTicket.complaint_id,
        "Verified",
        verifyNotes.trim(),
      );
      setToastTone("success");
      setToastMessage(
        `Ticket ${verifyModalTicket.complaint_id} verified and sent for student confirmation.`,
      );
      setVerifyModalTicket(null);
      setVerifyNotes("");
      reload();
    } catch (err) {
      setToastTone("danger");
      setToastMessage(err.response?.data?.detail || "Verification failed.");
    } finally {
      setSubmittingVerify(false);
    }
  };

  const handleReportNotFixed = async (e) => {
    e.preventDefault();
    if (!rejectModalTicket || !rejectReason.trim()) return;
    setSubmittingReject(true);
    try {
      await complaintService.wardenVerify(
        rejectModalTicket.complaint_id,
        "Not Fixed",
        rejectReason.trim(),
      );
      setToastTone("success");
      setToastMessage(
        `Ticket ${rejectModalTicket.complaint_id} rejected and returned to In Progress for rework.`,
      );
      setRejectModalTicket(null);
      setRejectReason("");
      reload();
    } catch (err) {
      setToastTone("danger");
      setToastMessage(
        err.response?.data?.detail || "Rejection submission failed.",
      );
    } finally {
      setSubmittingReject(false);
    }
  };

  const handlePrioritySubmit = async (e) => {
    e.preventDefault();
    if (!priorityModalTicket || !priorityChangeReason.trim()) return;
    setSubmittingPriority(true);
    try {
      await complaintService.changePriority(
        priorityModalTicket.complaint_id,
        newPriority,
        priorityChangeReason.trim(),
      );
      setToastTone("success");
      setToastMessage(
        `Priority of ${priorityModalTicket.complaint_id} updated to ${newPriority}.`,
      );
      setPriorityModalTicket(null);
      setPriorityChangeReason("");
      reload();
    } catch (err) {
      setToastTone("danger");
      setToastMessage(err.response?.data?.detail || "Priority update failed.");
    } finally {
      setSubmittingPriority(false);
    }
  };

  return {
    user,
    toastMessage,
    setToastMessage,
    toastTone,
    priorityModalTicket,
    setPriorityModalTicket,
    newPriority,
    setNewPriority,
    priorityChangeReason,
    setPriorityChangeReason,
    submittingPriority,
    rejectModalTicket,
    setRejectModalTicket,
    rejectReason,
    setRejectReason,
    submittingReject,
    verifyModalTicket,
    setVerifyModalTicket,
    verifyNotes,
    setVerifyNotes,
    submittingVerify,
    coordinatorStats,
    loadingStats,
    assignModalComplaint,
    setAssignModalComplaint,
    filterLeaveOnly,
    setFilterLeaveOnly,
    loading,
    error,
    reload,
    teams,
    watchListComplaints,
    locationTitle,
    needsMyVerificationComplaints,
    activeProblems,
    overdueComplaints,
    unclaimedComplaints,
    blockedTooLongComplaints,
    photoSkipComplaints,
    handlePhotoMismatch,
    handleVerifyFixed,
    handleReportNotFixed,
    handlePrioritySubmit,
  };
}
