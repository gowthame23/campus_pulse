import { useMemo, useState } from "react";
import { userService } from "../services/userService.js";
import apiClient, { getApiError } from "../api/axios.js";

export function useUserAssignmentsAndImport({
  data,
  reload,
  setMessage,
  setError,
}) {
  // Multi-Location Management Modal (for App Managers & Wardens)
  const [manageLocationsUser, setManageLocationsUser] = useState(null);
  const [selectedLocationsList, setSelectedLocationsList] = useState([]);
  const [savingAssignedLocations, setSavingAssignedLocations] = useState(false);
  const [modalLocationQuery, setModalLocationQuery] = useState("");
  const [modalFilterStatus, setModalFilterStatus] = useState("all"); // 'all', 'self', 'other', 'unassigned'

  // Employee Department Modal
  const [manageEmployeeUser, setManageEmployeeUser] = useState(null);
  const [selectedDeptIdsList, setSelectedDeptIdsList] = useState([]);
  const [savingEmployeeDepts, setSavingEmployeeDepts] = useState(false);
  const [deptSearchQuery, setDeptSearchQuery] = useState("");
  const [deptFilterTab, setDeptFilterTab] = useState("all"); // 'all', 'eligible', 'available'
  const [modalError, setModalError] = useState("");

  // Bulk Import states
  const [csvFile, setCsvFile] = useState(null);
  const [importReport, setImportReport] = useState(null);
  const [importing, setImporting] = useState(false);
  const [importAcademicYear, setImportAcademicYear] = useState(
    `${new Date().getFullYear()}-${new Date().getFullYear() + 1}`,
  );
  const [importYear, setImportYear] = useState("1");
  const [importLocationId, setImportLocationId] = useState("");
  const [updateExisting, setUpdateExisting] = useState(false);
  const [showStaffImportModal, setShowStaffImportModal] = useState(false);
  const [slipData, setSlipData] = useState(null);

  // Copy activation link tracker
  const [copiedLinkIndex, setCopiedLinkIndex] = useState(null);

  const openManageLocationsModal = (user) => {
    setManageLocationsUser(user);
    setModalLocationQuery("");
    setModalFilterStatus("all");
    const uRole = (user.role || "").toLowerCase();
    let initialLocs = user.assigned_locations || [];
    if (!initialLocs.length) {
      if (uRole === "app_manager") {
        initialLocs = (data?.locations || [])
          .filter((l) => l.app_manager_id === user.user_id)
          .map((l) => l.location_id);
      } else if (uRole === "location_in_charge" || uRole === "warden") {
        initialLocs = (data?.locations || [])
          .filter((l) => l.in_charge_id === user.user_id)
          .map((l) => l.location_id);
      }
    }
    setSelectedLocationsList(initialLocs);
  };

  // Which locations each role can be given:
  // App Managers vs App Managers, OR Wardens vs Wardens
  const locationAllotmentInfo = useMemo(() => {
    if (!manageLocationsUser) return {};
    const uRole = (manageLocationsUser.role || "").toLowerCase();
    const isAppMgr = uRole === "app_manager";

    // Only compare with people in the same role
    const peerUsers = (data?.users || []).filter((u) => {
      const r = (u.role || "").toLowerCase();
      if (isAppMgr) {
        return r === "app_manager";
      } else {
        return r === "location_in_charge" || r === "warden";
      }
    });

    const infoMap = {};

    (data?.locations || []).forEach((loc) => {
      // Direct assignment field check on location
      let assignedUserId = isAppMgr ? loc.app_manager_id : loc.in_charge_id;

      // Also check peer profiles' assigned_locations list
      if (!assignedUserId) {
        const peerWithLoc = peerUsers.find(
          (p) =>
            (p.assigned_locations || []).includes(loc.location_id) ||
            p.location_id === loc.location_id,
        );
        if (peerWithLoc) {
          assignedUserId = peerWithLoc.user_id;
        }
      }

      const assignedUser = peerUsers.find((p) => p.user_id === assignedUserId);

      if (!assignedUser) {
        infoMap[loc.location_id] = {
          status: "unassigned",
          assignedUser: null,
          isSelf: false,
        };
      } else if (assignedUser.user_id === manageLocationsUser.user_id) {
        infoMap[loc.location_id] = {
          status: "self",
          assignedUser,
          isSelf: true,
        };
      } else {
        infoMap[loc.location_id] = {
          status: "other",
          assignedUser,
          isSelf: false,
        };
      }
    });

    return infoMap;
  }, [manageLocationsUser, data?.locations, data?.users]);

  // Track locations currently selected that are already allotted to other peers
  const reallocatedFromOthers = useMemo(() => {
    if (!manageLocationsUser) return [];
    return selectedLocationsList
      .map((lid) => ({
        locationId: lid,
        locationName:
          (data?.locations || []).find((l) => l.location_id === lid)?.name ||
          lid,
        info: locationAllotmentInfo[lid],
      }))
      .filter((item) => item.info?.status === "other");
  }, [
    manageLocationsUser,
    selectedLocationsList,
    locationAllotmentInfo,
    data?.locations,
  ]);

  const countSelf = useMemo(() => {
    return (data?.locations || []).filter(
      (l) => locationAllotmentInfo[l.location_id]?.status === "self",
    ).length;
  }, [data?.locations, locationAllotmentInfo]);

  const countOther = useMemo(() => {
    return (data?.locations || []).filter(
      (l) => locationAllotmentInfo[l.location_id]?.status === "other",
    ).length;
  }, [data?.locations, locationAllotmentInfo]);

  const countUnassigned = useMemo(() => {
    return (data?.locations || []).filter(
      (l) => locationAllotmentInfo[l.location_id]?.status === "unassigned",
    ).length;
  }, [data?.locations, locationAllotmentInfo]);

  const displayedModalLocations = useMemo(() => {
    return (data?.locations || []).filter((loc) => {
      const info = locationAllotmentInfo[loc.location_id] || {
        status: "unassigned",
      };

      if (modalFilterStatus === "self" && info.status !== "self") return false;
      if (modalFilterStatus === "other" && info.status !== "other")
        return false;
      if (modalFilterStatus === "unassigned" && info.status !== "unassigned")
        return false;

      if (modalLocationQuery.trim()) {
        const q = modalLocationQuery.toLowerCase().trim();
        const nameMatch = (loc.name || "").toLowerCase().includes(q);
        const idMatch = (loc.location_id || "").toLowerCase().includes(q);
        const typeMatch = (loc.location_type || "").toLowerCase().includes(q);
        const peerMatch =
          info.assignedUser?.name?.toLowerCase().includes(q) || false;
        if (!nameMatch && !idMatch && !typeMatch && !peerMatch) return false;
      }

      return true;
    });
  }, [
    data?.locations,
    locationAllotmentInfo,
    modalFilterStatus,
    modalLocationQuery,
  ]);

  const handleToggleLocationItem = (locationId) => {
    setSelectedLocationsList((prev) =>
      prev.includes(locationId)
        ? prev.filter((id) => id !== locationId)
        : [...prev, locationId],
    );
  };

  const handleSelectAllLocations = () => {
    setSelectedLocationsList((data?.locations || []).map((l) => l.location_id));
  };

  const handleSelectUnallottedOnly = () => {
    const unallottedOrMine = (data?.locations || [])
      .filter((loc) => {
        const info = locationAllotmentInfo[loc.location_id];
        return info?.status === "unassigned" || info?.status === "self";
      })
      .map((loc) => loc.location_id);
    setSelectedLocationsList(unallottedOrMine);
  };

  const handleClearAllLocations = () => {
    setSelectedLocationsList([]);
  };

  const handleSaveAssignedLocations = async () => {
    if (!manageLocationsUser) return;
    setSavingAssignedLocations(true);
    setError("");
    try {
      await userService.assignLocations(
        manageLocationsUser.user_id,
        selectedLocationsList,
      );
      if (reallocatedFromOthers.length > 0) {
        setMessage(
          `Updated assigned locations for ${manageLocationsUser.name}. Reassigned ${reallocatedFromOthers.length} ${
            reallocatedFromOthers.length === 1 ? "location" : "locations"
          } from previous assignments.`,
        );
      } else {
        setMessage(
          `Updated assigned locations for ${manageLocationsUser.name} successfully.`,
        );
      }
      setManageLocationsUser(null);
      reload();
    } catch (err) {
      setError(
        err?.response?.data?.detail || "Failed to update assigned locations.",
      );
    } finally {
      setSavingAssignedLocations(false);
    }
  };

  const openManageEmployeeModal = (user) => {
    setManageEmployeeUser(user);
    setDeptSearchQuery("");
    setDeptFilterTab("all");
    setModalError("");

    let initialDepts = [];
    if (
      Array.isArray(user.assigned_departments) &&
      user.assigned_departments.length > 0
    ) {
      initialDepts = [...user.assigned_departments];
    } else if (user.department_id) {
      initialDepts = [user.department_id];
    }

    // Always ensure active coordinator department is preserved
    const coordDept = (data?.departments || []).find(
      (d) =>
        d.coordinator_id === user.user_id ||
        d.coordinator_2_id === user.user_id,
    );
    if (coordDept && !initialDepts.includes(coordDept.department_id)) {
      initialDepts.push(coordDept.department_id);
    }
    setSelectedDeptIdsList(Array.from(new Set(initialDepts)));
  };

  const handleToggleDeptItem = (deptId) => {
    setSelectedDeptIdsList((prev) =>
      prev.includes(deptId)
        ? prev.filter((id) => id !== deptId)
        : [...prev, deptId],
    );
  };

  const handleSelectAllDepts = () => {
    setSelectedDeptIdsList(
      (data?.departments || []).map((d) => d.department_id),
    );
  };

  const handleClearAllDepts = () => {
    if (manageEmployeeUser?.coordinator_position) {
      const coordDepts = (data?.departments || [])
        .filter(
          (d) =>
            d.coordinator_id === manageEmployeeUser.user_id ||
            d.coordinator_2_id === manageEmployeeUser.user_id,
        )
        .map((d) => d.department_id);
      setSelectedDeptIdsList(coordDepts);
    } else {
      setSelectedDeptIdsList([]);
    }
  };

  const handleSaveEmployeeDepartments = async () => {
    if (!manageEmployeeUser) return;
    setSavingEmployeeDepts(true);
    setModalError("");
    setError("");
    try {
      await userService.assignDepartments(
        manageEmployeeUser.user_id,
        selectedDeptIdsList,
      );
      setMessage(
        `Updated eligible departments for ${manageEmployeeUser.name} successfully.`,
      );
      setManageEmployeeUser(null);
      reload();
    } catch (err) {
      const errMsg = getApiError(err, "Failed to update employee departments.");
      setModalError(errMsg);
      setError(errMsg);
    } finally {
      setSavingEmployeeDepts(false);
    }
  };

  const displayedDepartments = useMemo(() => {
    const all = data?.departments || [];
    return all.filter((d) => {
      const isEligible = selectedDeptIdsList.includes(d.department_id);
      if (deptFilterTab === "eligible" && !isEligible) return false;
      if (deptFilterTab === "available" && isEligible) return false;

      if (deptSearchQuery.trim()) {
        const q = deptSearchQuery.toLowerCase().trim();
        const nameMatch = (d.name || "").toLowerCase().includes(q);
        const idMatch = (d.department_id || "").toLowerCase().includes(q);
        const locMatch = (d.location_id || "").toLowerCase().includes(q);
        if (!nameMatch && !idMatch && !locMatch) return false;
      }
      return true;
    });
  }, [data?.departments, selectedDeptIdsList, deptFilterTab, deptSearchQuery]);

  // CSV/Excel Template download helper
  const handleDownloadTemplate = async () => {
    setError("");
    try {
      const response = await apiClient.get("/users/import/template", {
        responseType: "text",
      });
      const blob = new Blob([response.data], { type: "text/csv" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "user_import_template.csv";
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } catch {
      setError("Failed to download CSV template.");
    }
  };

  // Bulk Import execution
  const handleCsvImport = async (e) => {
    e.preventDefault();
    if (!csvFile) return;
    setImporting(true);
    setImportReport(null);
    setMessage("");
    setError("");
    try {
      const response = await userService.importUsers(csvFile, {
        default_academic_year: importAcademicYear || undefined,
        default_year: importYear || undefined,
        default_location_id: importLocationId || undefined,
        update_existing: updateExisting,
      });
      setImportReport(response.data);
      setMessage(
        `Bulk Import Completed: ${response.data.success_count} accounts processed successfully!`,
      );
      setCsvFile(null);
      reload();
    } catch (err) {
      setError(
        getApiError(
          err,
          "Bulk Import failed. Please verify format (.xlsx, .xls, .csv).",
        ),
      );
    } finally {
      setImporting(false);
    }
  };

  // Export Import Report Credentials to CSV
  const handleExportImportCredentials = (reportData) => {
    if (!reportData || !reportData.report) return;
    const successfulRows = reportData.report.filter(
      (r) => r.status === "Success",
    );
    if (successfulRows.length === 0) return;

    let csvContent =
      "Name,Email,Role,Identifier,Action,Temporary Password,Activation Link\n";
    successfulRows.forEach((r) => {
      const name = `"${(r.name || "").replace(/"/g, '""')}"`;
      const email = `"${(r.email || "").replace(/"/g, '""')}"`;
      const role = `"${(r.role || "").replace(/"/g, '""')}"`;
      const id = `"${(r.identifier || "").replace(/"/g, '""')}"`;
      const action = `"${(r.action || "created").replace(/"/g, '""')}"`;
      const pwd = `"${(r.temporary_password || "").replace(/"/g, '""')}"`;
      const link = `"${(r.activation_link || "").replace(/"/g, '""')}"`;
      csvContent += `${name},${email},${role},${id},${action},${pwd},${link}\n`;
    });

    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `imported_user_credentials_${new Date().toISOString().slice(0, 10)}.csv`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return {
    manageLocationsUser,
    setManageLocationsUser,
    selectedLocationsList,
    savingAssignedLocations,
    modalLocationQuery,
    setModalLocationQuery,
    modalFilterStatus,
    setModalFilterStatus,
    openManageLocationsModal,
    locationAllotmentInfo,
    reallocatedFromOthers,
    countSelf,
    countOther,
    countUnassigned,
    displayedModalLocations,
    handleToggleLocationItem,
    handleSelectAllLocations,
    handleSelectUnallottedOnly,
    handleClearAllLocations,
    handleSaveAssignedLocations,
    manageEmployeeUser,
    setManageEmployeeUser,
    selectedDeptIdsList,
    savingEmployeeDepts,
    deptSearchQuery,
    setDeptSearchQuery,
    deptFilterTab,
    setDeptFilterTab,
    modalError,
    setModalError,
    openManageEmployeeModal,
    handleToggleDeptItem,
    handleSelectAllDepts,
    handleClearAllDepts,
    handleSaveEmployeeDepartments,
    displayedDepartments,
    csvFile,
    setCsvFile,
    importReport,
    importing,
    importAcademicYear,
    setImportAcademicYear,
    importYear,
    setImportYear,
    importLocationId,
    setImportLocationId,
    updateExisting,
    setUpdateExisting,
    showStaffImportModal,
    setShowStaffImportModal,
    slipData,
    setSlipData,
    copiedLinkIndex,
    setCopiedLinkIndex,
    handleDownloadTemplate,
    handleCsvImport,
    handleExportImportCredentials,
  };
}
