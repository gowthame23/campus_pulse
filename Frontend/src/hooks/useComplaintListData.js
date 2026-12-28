import { useEffect, useMemo, useState } from "react";
import { useLocation } from "react-router-dom";
import { getApiError } from "../api/axios.js";
import { useAuth } from "../context/AuthContext.jsx";
import { useAsyncData } from "./useAsyncData.js";
import { complaintService } from "../services/complaintService.js";
import { departmentService } from "../services/departmentService.js";
import { locationService } from "../services/locationService.js";

export const isClosedStatus = (statusStr) => {
  if (!statusStr) return false;
  const s = String(statusStr).toLowerCase();
  return s.startsWith("closed") || s === "rejected";
};

export function useComplaintListData() {
  const { user } = useAuth();
  const location = useLocation();

  const getInitialParams = () => {
    const sp = new URLSearchParams(location.search);
    return {
      query:
        sp.get("query") ||
        sp.get("category") ||
        sp.get("search") ||
        location.state?.query ||
        "",
      status: sp.get("status") || location.state?.status || "",
      sla:
        sp.get("sla") ||
        sp.get("slaFilter") ||
        location.state?.sla ||
        location.state?.slaFilter ||
        "",
      department:
        sp.get("department") ||
        sp.get("department_id") ||
        location.state?.department ||
        location.state?.department_id ||
        "",
      location:
        sp.get("location") ||
        sp.get("location_id") ||
        location.state?.location ||
        location.state?.location_id ||
        "all",
    };
  };

  const initial = getInitialParams();

  const [query, setQuery] = useState(initial.query);
  const [status, setStatus] = useState(initial.status);
  const [activeLocationTab, setActiveLocationTab] = useState(initial.location);
  const [selectedDepartment, setSelectedDepartment] = useState(
    initial.department,
  );
  const [slaFilter, setSlaFilter] = useState(initial.sla);

  const [lifecycleTab, setLifecycleTab] = useState(() => {
    const s = String(initial.status).toLowerCase();
    if (s.startsWith("closed") || s === "rejected") return "closed";
    if (s === "all") return "all";
    return "remaining";
  });

  const [complaintToDelete, setComplaintToDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [message, setMessage] = useState("");
  const [actionError, setActionError] = useState("");

  const [locations, setLocations] = useState([]);
  const [departments, setDepartments] = useState([]);

  useEffect(() => {
    const sp = new URLSearchParams(location.search);
    const targetStatus =
      sp.get("status") !== null ? sp.get("status") : location.state?.status;
    if (targetStatus !== undefined && targetStatus !== null) {
      const s = String(targetStatus).toLowerCase();
      if (s.startsWith("closed") || s === "rejected") {
        setLifecycleTab("closed");
      } else if (s === "all") {
        setLifecycleTab("all");
      } else {
        setLifecycleTab("remaining");
      }
      setStatus(targetStatus);
    }

    const targetSla =
      sp.get("sla") !== null
        ? sp.get("sla") || sp.get("slaFilter")
        : location.state?.sla || location.state?.slaFilter;
    if (targetSla !== undefined && targetSla !== null) {
      setSlaFilter(targetSla);
    }

    const targetQuery =
      sp.get("query") !== null
        ? sp.get("query") || sp.get("category") || sp.get("search")
        : location.state?.query;
    if (targetQuery !== undefined && targetQuery !== null) {
      setQuery(targetQuery);
    }

    const targetDept =
      sp.get("department_id") ||
      sp.get("department") ||
      location.state?.department_id ||
      location.state?.department;
    if (
      targetDept !== undefined &&
      targetDept !== null &&
      (departments || []).length > 0
    ) {
      const match = (departments || []).find(
        (d) =>
          d.department_id === targetDept ||
          d.name?.toLowerCase() === targetDept.toLowerCase(),
      );
      setSelectedDepartment(match ? match.name : targetDept);
    }

    const targetLoc =
      sp.get("location_id") ||
      sp.get("location") ||
      location.state?.location_id ||
      location.state?.location;
    if (targetLoc !== undefined && targetLoc !== null) {
      setActiveLocationTab(targetLoc);
    }
  }, [location.search, location.state, departments]);

  const handleTabChange = (tab) => {
    setLifecycleTab(tab);
    if (tab === "remaining" && isClosedStatus(status)) {
      setStatus("");
    } else if (
      tab === "closed" &&
      status &&
      !isClosedStatus(status) &&
      status !== "active"
    ) {
      setStatus("");
    }
  };

  const { data, loading, error, reload } = useAsyncData(async () => {
    const [compRes, locRes, deptRes] = await Promise.all([
      complaintService.list(),
      locationService.list().catch(() => ({ data: [] })),
      departmentService
        .list({ include_archived: true })
        .catch(() => ({ data: [] })),
    ]);
    setLocations(locRes.data || []);
    setDepartments(deptRes.data || []);
    return compRes.data || [];
  }, []);

  const availableDepartments = useMemo(() => {
    const names = new Set();

    if (!activeLocationTab || activeLocationTab === "all") {
      (departments || []).forEach((d) => {
        if (d.name && d.name.trim()) names.add(d.name.trim());
      });
      (data || []).forEach((c) => {
        const dName = c.department_name || c.department_id;
        if (dName && dName.trim()) names.add(dName.trim());
      });
      return Array.from(names).sort();
    }

    const locObj = (locations || []).find(
      (l) =>
        l.location_id === activeLocationTab || l.name === activeLocationTab,
    );
    const targetLocId = locObj ? locObj.location_id : activeLocationTab;
    const targetLocName = locObj ? locObj.name : activeLocationTab;

    const matchedDepts = (departments || []).filter(
      (d) =>
        !d.archived &&
        d.active !== false &&
        (!d.location_ids ||
          d.location_ids.length === 0 ||
          d.location_ids.includes(targetLocId) ||
          d.location_ids.includes(targetLocName) ||
          (d.operating_locations &&
            d.operating_locations.some(
              (l) => l.location_id === targetLocId || l.name === targetLocName,
            )) ||
          d.location_id === targetLocId ||
          d.location_id === targetLocName ||
          !d.location_id),
    );

    matchedDepts.forEach((d) => {
      if (d.name && d.name.trim()) names.add(d.name.trim());
    });

    (data || []).forEach((c) => {
      const locMatch = (locations || []).find(
        (l) => l.location_id === c.location_id || l.name === c.location_id,
      );
      const cLocId = locMatch ? locMatch.location_id : c.location_id || "";
      const cLocName = locMatch ? locMatch.name : c.location_id || "";
      if (cLocId === targetLocId || cLocName === targetLocName) {
        const rawDeptId =
          c.department_id === "DEPT_ELECTRICAL"
            ? "DEPT_HOSTEL_ELECTRICAL"
            : c.department_id;
        const deptMatch = (departments || []).find(
          (d) =>
            d.department_id === rawDeptId ||
            d.name === rawDeptId ||
            d.department_id === c.department_id ||
            d.name === c.department_id,
        );
        const dName =
          c.department_name ||
          (deptMatch
            ? deptMatch.name
            : rawDeptId !== "DEPT_ELECTRICAL"
              ? rawDeptId
              : "Electrical");
        if (
          dName &&
          dName.trim() &&
          dName !== "DEPT_ELECTRICAL" &&
          dName !== "dept_electrical"
        ) {
          names.add(dName.trim());
        }
      }
    });

    return Array.from(names).sort();
  }, [departments, locations, activeLocationTab, data]);

  useEffect(() => {
    if (
      selectedDepartment &&
      availableDepartments.length > 0 &&
      !availableDepartments.includes(selectedDepartment)
    ) {
      const match = (departments || []).find(
        (d) =>
          d.department_id === selectedDepartment ||
          d.name?.toLowerCase() === selectedDepartment.toLowerCase(),
      );
      if (match && availableDepartments.includes(match.name)) {
        setSelectedDepartment(match.name);
      } else if (!match) {
        setSelectedDepartment("");
      }
    }
  }, [
    activeLocationTab,
    availableDepartments,
    selectedDepartment,
    departments,
  ]);

  useEffect(() => {
    const handleLiveSync = () => reload(true);
    window.addEventListener("campus-pulse-ws-event", handleLiveSync);
    window.addEventListener("campus-pulse-reconnected", handleLiveSync);
    window.addEventListener("campus-pulse-poll", handleLiveSync);
    return () => {
      window.removeEventListener("campus-pulse-ws-event", handleLiveSync);
      window.removeEventListener("campus-pulse-reconnected", handleLiveSync);
      window.removeEventListener("campus-pulse-poll", handleLiveSync);
    };
  }, [reload]);

  const getLocationCount = (locId) => {
    const rawData = data || [];
    const scopedData = rawData.filter((c) => {
      const isClosed = isClosedStatus(c.status);
      if (lifecycleTab === "remaining" && isClosed) return false;
      if (lifecycleTab === "closed" && !isClosed) return false;
      return true;
    });

    if (locId === "all") return scopedData.length;
    return scopedData.filter((c) => {
      const locMatch = locations.find(
        (l) => l.location_id === c.location_id || l.name === c.location_id,
      );
      const lId = locMatch ? locMatch.location_id : c.location_id || "";
      const lName = locMatch ? locMatch.name : c.location_id || "";
      return lId === locId || lName === locId;
    }).length;
  };

  const getDepartmentCount = (deptName) => {
    const rawData = data || [];
    const scopedData = rawData.filter((c) => {
      const isClosed = isClosedStatus(c.status);
      if (lifecycleTab === "remaining" && isClosed) return false;
      if (lifecycleTab === "closed" && !isClosed) return false;

      if (activeLocationTab !== "all") {
        const locMatch = locations.find(
          (l) => l.location_id === c.location_id || l.name === c.location_id,
        );
        const lId = locMatch ? locMatch.location_id : c.location_id || "";
        const lName = locMatch ? locMatch.name : c.location_id || "";
        if (lId !== activeLocationTab && lName !== activeLocationTab)
          return false;
      }
      return true;
    });

    if (!deptName) return scopedData.length;
    return scopedData.filter((c) => {
      const rawDeptId =
        c.department_id === "DEPT_ELECTRICAL"
          ? "DEPT_HOSTEL_ELECTRICAL"
          : c.department_id;
      const deptMatch = departments.find(
        (d) =>
          d.department_id === rawDeptId ||
          d.name === rawDeptId ||
          d.department_id === c.department_id ||
          d.name === c.department_id,
      );
      const dName =
        c.department_name ||
        (deptMatch
          ? deptMatch.name
          : rawDeptId !== "DEPT_ELECTRICAL"
            ? rawDeptId
            : "Electrical");
      return dName && dName.toLowerCase() === deptName.toLowerCase();
    }).length;
  };

  const remainingCount = useMemo(
    () => (data || []).filter((c) => !isClosedStatus(c.status)).length,
    [data],
  );
  const closedCount = useMemo(
    () => (data || []).filter((c) => isClosedStatus(c.status)).length,
    [data],
  );
  const totalCount = (data || []).length;

  const complaints = useMemo(() => {
    const rawData = data || [];

    return rawData.filter((complaint) => {
      const isClosed = isClosedStatus(complaint.status);
      if (lifecycleTab === "remaining" && isClosed) return false;
      if (lifecycleTab === "closed" && !isClosed) return false;

      if (status) {
        const sLower = status.toLowerCase();
        if (sLower === "active" || sLower === "open") {
          if (isClosed) return false;
        } else if (sLower === "pending") {
          if (
            ![
              "Pending",
              "Submitted",
              "Awaiting Coordinator Assignment",
            ].includes(complaint.status)
          ) {
            return false;
          }
        } else if (sLower === "closed") {
          if (!complaint.status?.startsWith("Closed")) return false;
        } else if (sLower === "escalated") {
          const isEscalated =
            complaint.status === "Escalated" ||
            complaint.priority === "Critical" ||
            complaint.is_escalated ||
            (complaint.sla_status &&
              complaint.sla_status.toLowerCase().includes("breached"));
          if (!isEscalated) return false;
        } else if (complaint.status?.toLowerCase() !== sLower) {
          return false;
        }
      }

      if (slaFilter) {
        const slaLower = slaFilter.toLowerCase();
        if (slaLower === "overdue") {
          const isOverdue =
            complaint.is_overdue ||
            complaint.status === "Overdue" ||
            (complaint.sla_status &&
              (complaint.sla_status.toLowerCase().includes("overdue") ||
                complaint.sla_status.toLowerCase().includes("breached")));
          if (!isOverdue) return false;
        } else if (
          !complaint.sla_status ||
          !complaint.sla_status.toLowerCase().includes(slaLower)
        ) {
          return false;
        }
      }

      const locMatch = locations.find(
        (l) =>
          l.location_id === complaint.location_id ||
          l.name === complaint.location_id,
      );
      const locName = locMatch ? locMatch.name : complaint.location_id || "";
      const locId = locMatch
        ? locMatch.location_id
        : complaint.location_id || "";

      if (activeLocationTab !== "all") {
        if (locId !== activeLocationTab && locName !== activeLocationTab) {
          return false;
        }
      }

      const deptMatch = departments.find(
        (d) =>
          d.department_id === complaint.department_id ||
          d.name === complaint.department_id,
      );
      const deptName =
        complaint.department_name ||
        (deptMatch ? deptMatch.name : complaint.department_id || "");

      if (selectedDepartment) {
        if (
          deptName.toLowerCase() !== selectedDepartment.toLowerCase() &&
          complaint.department_id !== selectedDepartment
        ) {
          return false;
        }
      }

      if (query.trim()) {
        const q = query.toLowerCase().trim();
        const idMatch = (complaint.complaint_id || "")
          .toLowerCase()
          .includes(q);
        const titleMatch = (complaint.title || "").toLowerCase().includes(q);
        const typeMatch = (complaint.complaint_type || "")
          .toLowerCase()
          .includes(q);
        const descMatch = (complaint.description || "")
          .toLowerCase()
          .includes(q);
        const statusMatch = (complaint.status || "").toLowerCase().includes(q);
        const slaMatch = (complaint.sla_status || "").toLowerCase().includes(q);
        const locSearchMatch =
          locName.toLowerCase().includes(q) ||
          (complaint.location_id || "").toLowerCase().includes(q);
        const deptSearchMatch =
          deptName.toLowerCase().includes(q) ||
          (complaint.department_id || "").toLowerCase().includes(q);
        const creatorMatch =
          (complaint.created_by || "").toLowerCase().includes(q) ||
          (complaint.user_name || "").toLowerCase().includes(q);
        const coordinatorMatch = (complaint.assigned_coordinator_name || "")
          .toLowerCase()
          .includes(q);

        if (
          !idMatch &&
          !titleMatch &&
          !typeMatch &&
          !descMatch &&
          !statusMatch &&
          !slaMatch &&
          !locSearchMatch &&
          !deptSearchMatch &&
          !creatorMatch &&
          !coordinatorMatch
        ) {
          return false;
        }
      }

      return true;
    });
  }, [
    data,
    query,
    status,
    slaFilter,
    activeLocationTab,
    selectedDepartment,
    locations,
    departments,
    lifecycleTab,
  ]);

  const handleDeleteConfirm = async () => {
    if (!complaintToDelete) return;
    setDeleting(true);
    setActionError("");
    try {
      const deletedId = complaintToDelete.complaint_id;
      await complaintService.delete(deletedId);
      setMessage(`Complaint ${deletedId} was deleted successfully.`);
      setComplaintToDelete(null);
      reload();
    } catch (err) {
      setActionError(getApiError(err, "Failed to delete complaint."));
    } finally {
      setDeleting(false);
    }
  };

  return {
    user,
    query,
    setQuery,
    status,
    setStatus,
    activeLocationTab,
    setActiveLocationTab,
    selectedDepartment,
    setSelectedDepartment,
    slaFilter,
    setSlaFilter,
    lifecycleTab,
    handleTabChange,
    complaintToDelete,
    setComplaintToDelete,
    deleting,
    message,
    setMessage,
    actionError,
    setActionError,
    locations,
    departments,
    availableDepartments,
    getLocationCount,
    getDepartmentCount,
    remainingCount,
    closedCount,
    totalCount,
    complaints,
    loading,
    error,
    reload,
    handleDeleteConfirm,
  };
}
