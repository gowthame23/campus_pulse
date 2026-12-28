import { useMemo, useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { useAsyncData } from "../hooks/useAsyncData.js";
import { departmentService } from "../services/departmentService.js";
import { userService } from "../services/userService.js";
import { locationService } from "../services/locationService.js";
import { useAuth } from "../context/AuthContext.jsx";
import { ROLES } from "../utils/constants.js";
import { getApiError } from "../api/axios.js";

export function useDepartmentManagement() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const isAdmin = ["administrator", "super_admin"].includes(
    (user?.role || "").toLowerCase(),
  );
  const isAppManager = (user?.role || "").toLowerCase() === "app_manager";

  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [showArchived, setShowArchived] = useState(false);
  const [selectedLocation, setSelectedLocation] = useState("");
  const [viewMode, setViewMode] = useState("grid"); // "grid" | "hierarchy"
  const [expandedLocations, setExpandedLocations] = useState({});

  const toggleLocationExpand = (locId) => {
    setExpandedLocations((prev) => ({
      ...prev,
      [locId]: !prev[locId],
    }));
  };

  const expandAllLocations = (locList) => {
    const next = {};
    (locList || []).forEach((l) => {
      next[l.location_id] = true;
    });
    setExpandedLocations(next);
  };

  const collapseAllLocations = () => {
    setExpandedLocations({});
  };

  useEffect(() => {
    if (selectedLocation) {
      setExpandedLocations((prev) => ({
        ...prev,
        [selectedLocation]: true,
      }));
    }
  }, [selectedLocation]);

  // Department SLA Config State
  const [slaDeptId, setSlaDeptId] = useState("");
  const [slaLoading, setSlaLoading] = useState(false);
  const [slaSaving, setSlaSaving] = useState(false);
  const [isEscalationOpen, setIsEscalationOpen] = useState(false);
  const [slaConfig, setSlaConfig] = useState({
    normal_start_time: "10:00",
    normal_end_time: "16:00",
    normal_duration_hours: 72,
    medium_start_time: "10:00",
    medium_end_time: "16:00",
    medium_duration_hours: 48,
    high_start_time: "10:00",
    high_end_time: "18:00",
    high_duration_hours: 24,
    critical_start_time: "00:00",
    critical_end_time: "23:59",
    critical_duration_hours: 4,
    app_manager_escalation_hours: 24,
    admin_escalation_hours: 48,
  });

  // Create Department State
  const [createLocationIds, setCreateLocationIds] = useState([]);

  // Edit State
  const [editTarget, setEditTarget] = useState(null);
  const [editName, setEditName] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [editSla, setEditSla] = useState("");
  const [editComplaintTypes, setEditComplaintTypes] = useState("");
  const [editLocationIds, setEditLocationIds] = useState([]);

  // Operating Locations Modal State
  const [viewLocationsTarget, setViewLocationsTarget] = useState(null);
  const [modalLocationIds, setModalLocationIds] = useState([]);
  const [locModalSaving, setLocModalSaving] = useState(false);

  // Eligible Workforce Modal State
  const [viewWorkforceTarget, setViewWorkforceTarget] = useState(null);
  const [eligibleStaff, setEligibleStaff] = useState([]);
  const [eligibleStaffLoading, setEligibleStaffLoading] = useState(false);

  // Delete Confirmation State
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleteInput, setDeleteInput] = useState("");
  const [deleteDependencyError, setDeleteDependencyError] = useState("");

  // Categories Modal State
  const [viewCategoriesTarget, setViewCategoriesTarget] = useState(null);
  const [categoryModalDept, setCategoryModalDept] = useState(null);
  const [categoryList, setCategoryList] = useState([]);
  const [newCategoryInput, setNewCategoryInput] = useState("");
  const [categoryPriorities, setCategoryPriorities] = useState({});
  const [modalLocationId, setModalLocationId] = useState("ALL");
  const [categoryModalSaving, setCategoryModalSaving] = useState(false);
  const [categoryPriorityEnabled, setCategoryPriorityEnabled] = useState(false);

  useEffect(() => {
    let isMounted = true;
    departmentService
      .getCategoryPrioritiesStatus()
      .then((res) => {
        if (isMounted) setCategoryPriorityEnabled(Boolean(res?.data?.enabled));
      })
      .catch(() => {
        if (isMounted) setCategoryPriorityEnabled(false);
      });
    return () => {
      isMounted = false;
    };
  }, []);

  // Manage Department Coordinators Modal State
  const [assignCoordsTarget, setAssignCoordsTarget] = useState(null);
  const [eligibleCoords, setEligibleCoords] = useState([]);
  const [eligibleCoordsLoading, setEligibleCoordsLoading] = useState(false);
  const [c1Selected, setC1Selected] = useState("");
  const [c2Selected, setC2Selected] = useState("");
  const [coordsModalError, setCoordsModalError] = useState("");
  const [savingCoords, setSavingCoords] = useState(false);

  // Edit Timings & SLA Modal State
  const [timingModalDept, setTimingModalDept] = useState(null);
  const [timingModalConfig, setTimingModalConfig] = useState(null);
  const [timingModalLoading, setTimingModalLoading] = useState(false);
  const [timingModalSaving, setTimingModalSaving] = useState(false);
  const [timingModalError, setTimingModalError] = useState("");

  const { data, loading, reload } = useAsyncData(async () => {
    const [locationsRes, coordinatorsRes, coverageGapsRes] = await Promise.all([
      locationService.list().catch(() => ({ data: [] })),
      userService.list().catch(() => ({ data: [] })),
      departmentService.getCoverageGaps().catch(() => ({
        data: { unassigned_pairs: [], unassigned_warden_locations: [] },
      })),
    ]);

    const departmentsRes = await departmentService.list({
      include_archived: showArchived,
      location_id: selectedLocation || undefined,
    });

    return {
      locations: locationsRes.data || [],
      departments: departmentsRes.data || [],
      coordinators: coordinatorsRes.data || [],
      coverageGaps: coverageGapsRes.data || {
        unassigned_pairs: [],
        unassigned_warden_locations: [],
      },
    };
  }, [showArchived, selectedLocation]);

  useEffect(() => {
    if (data?.departments?.length > 0 && !slaDeptId) {
      setSlaDeptId(data.departments[0].department_id);
    }
  }, [data?.departments, slaDeptId]);

  useEffect(() => {
    if (!slaDeptId) return;
    let isSubscribed = true;
    const fetchSla = async () => {
      try {
        setSlaLoading(true);
        const res = await departmentService.getSlaConfig(slaDeptId);
        if (isSubscribed && res?.data) {
          setSlaConfig(res.data);
        }
      } catch (err) {
        console.error("Failed to load SLA config:", err);
      } finally {
        if (isSubscribed) setSlaLoading(false);
      }
    };
    fetchSla();
    return () => {
      isSubscribed = false;
    };
  }, [slaDeptId]);

  const handleSaveSlaConfig = async (e) => {
    e.preventDefault();
    setMessage("");
    setError("");

    const appMgrHours = Number(slaConfig.app_manager_escalation_hours);
    const adminHours = Number(slaConfig.admin_escalation_hours);

    // Mandatory Escalation Ordering Rule:
    // app_manager_escalation_hours < admin_escalation_hours
    if (appMgrHours >= adminHours) {
      setError(
        "App Manager escalation time must be less than Admin escalation time.",
      );
      return;
    }

    try {
      setSlaSaving(true);
      const payload = {
        normal_start_time: slaConfig.normal_start_time,
        normal_end_time: slaConfig.normal_end_time,
        normal_duration_hours: Number(slaConfig.normal_duration_hours),
        medium_start_time: slaConfig.medium_start_time,
        medium_end_time: slaConfig.medium_end_time,
        medium_duration_hours: Number(slaConfig.medium_duration_hours),
        high_start_time: slaConfig.high_start_time,
        high_end_time: slaConfig.high_end_time,
        high_duration_hours: Number(slaConfig.high_duration_hours),
        critical_start_time: slaConfig.critical_start_time,
        critical_end_time: slaConfig.critical_end_time,
        critical_duration_hours: Number(slaConfig.critical_duration_hours),
        app_manager_escalation_hours: appMgrHours,
        ...(isAdmin ? { admin_escalation_hours: adminHours } : {}),
      };

      const res = await departmentService.updateSlaConfig(slaDeptId, payload);
      if (res?.data) {
        setSlaConfig(res.data);
      }
      setMessage("Department SLA and Escalation Settings saved successfully.");
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          "Unable to save department SLA settings.",
      );
    } finally {
      setSlaSaving(false);
    }
  };

  const {
    register,
    handleSubmit,
    reset,
    watch,
    formState: { errors, isSubmitting },
  } = useForm();

  const createDepartment = async (values) => {
    setMessage("");
    setError("");

    if (!values.name || !values.name.trim()) {
      setError("Department name is required.");
      return;
    }

    // Check duplicate campus-wide across all central departments
    const normalized = values.name.trim().toLowerCase();
    const duplicate = (data?.departments || []).some(
      (d) => d.name.trim().toLowerCase() === normalized,
    );
    if (duplicate) {
      setError(
        `Department "${values.name.trim()}" already exists. Departments are campus-wide entities; you can associate it with locations rather than creating a duplicate.`,
      );
      return;
    }

    try {
      await departmentService.create({
        name: values.name.trim(),
        description: values.description ? values.description.trim() : "",
        sla_days: Number(values.sla_days),
        complaint_types: values.complaint_types
          .split(",")
          .map((item) => item.trim())
          .filter(Boolean),
        location_ids: createLocationIds,
      });
      reset();
      setCreateLocationIds([]);
      setMessage("Central department created successfully.");
      reload();
    } catch (err) {
      setError(getApiError(err, "Unable to create department."));
    }
  };

  const assignCoordinator = async (departmentId, coordinatorId) => {
    setMessage("");
    setError("");
    try {
      await departmentService.assignCoordinator(departmentId, coordinatorId);
      setMessage("Coordinator assigned successfully.");
      reload();
    } catch (err) {
      setError(getApiError(err, "Unable to assign coordinator."));
    }
  };

  const openAssignCoordsModal = async (department) => {
    setAssignCoordsTarget(department);
    setC1Selected(department.coordinator_id || "");
    setC2Selected(department.coordinator_2_id || "");
    setCoordsModalError("");
    setEligibleCoordsLoading(true);
    try {
      const res = await departmentService.getEligibleCoordinators(
        department.department_id,
      );
      setEligibleCoords(res.data || res || []);
    } catch (err) {
      console.error("Failed to load eligible coordinators:", err);
      setCoordsModalError("Failed to load eligible coordinators.");
    } finally {
      setEligibleCoordsLoading(false);
    }
  };

  const handleSaveCoordinators = async (e) => {
    if (e) e.preventDefault();
    if (!assignCoordsTarget) return;

    if (c1Selected && c2Selected && c1Selected === c2Selected) {
      setCoordsModalError(
        "Coordinator 1 and Coordinator 2 cannot be the same employee.",
      );
      return;
    }

    setSavingCoords(true);
    setCoordsModalError("");
    try {
      await departmentService.assignDepartmentCoordinators(
        assignCoordsTarget.department_id,
        {
          coordinator_1_id: c1Selected || null,
          coordinator_2_id: c2Selected || null,
        },
      );
      setMessage(`Department coordinators updated successfully.`);
      setAssignCoordsTarget(null);
      reload();
    } catch (err) {
      setCoordsModalError(
        getApiError(err, "Unable to update department coordinators."),
      );
    } finally {
      setSavingCoords(false);
    }
  };

  const openOperatingLocationsModal = (department) => {
    setViewLocationsTarget(department);
    setModalLocationIds(department.location_ids || []);
  };

  const handleSaveLocationsModal = async () => {
    if (!viewLocationsTarget) return;
    setLocModalSaving(true);
    try {
      await departmentService.assignLocations(
        viewLocationsTarget.department_id,
        modalLocationIds,
      );
      setMessage(
        `Operating locations updated for ${viewLocationsTarget.name}.`,
      );
      setViewLocationsTarget(null);
      reload();
    } catch (err) {
      setError(getApiError(err, "Unable to update operating locations."));
    } finally {
      setLocModalSaving(false);
    }
  };

  const openWorkforceModal = async (department) => {
    setViewWorkforceTarget(department);
    setEligibleStaffLoading(true);
    try {
      const res = await departmentService.getEligibleEmployees(
        department.department_id,
      );
      setEligibleStaff(res.data || res || []);
    } catch (err) {
      console.error("Failed to load eligible workforce:", err);
      setEligibleStaff([]);
    } finally {
      setEligibleStaffLoading(false);
    }
  };

  const openTimingsModal = async (department) => {
    setTimingModalDept(department);
    setTimingModalError("");
    setTimingModalLoading(true);
    try {
      const res = await departmentService.getSlaConfig(
        department.department_id,
      );
      if (res?.data) {
        setTimingModalConfig({
          ...res.data,
          sla_days: department.sla_days || 3,
        });
      } else {
        setTimingModalConfig({
          normal_start_time: "10:00",
          normal_end_time: "16:00",
          normal_duration_hours: 72,
          medium_start_time: "10:00",
          medium_end_time: "16:00",
          medium_duration_hours: 48,
          high_start_time: "10:00",
          high_end_time: "18:00",
          high_duration_hours: 24,
          critical_start_time: "00:00",
          critical_end_time: "23:59",
          critical_duration_hours: 4,
          app_manager_escalation_hours: 24,
          admin_escalation_hours: 48,
          sla_days: department.sla_days || 3,
        });
      }
    } catch (err) {
      console.error("Failed to load department timings config:", err);
      setTimingModalConfig({
        normal_start_time: "10:00",
        normal_end_time: "16:00",
        normal_duration_hours: 72,
        medium_start_time: "10:00",
        medium_end_time: "16:00",
        medium_duration_hours: 48,
        high_start_time: "10:00",
        high_end_time: "18:00",
        high_duration_hours: 24,
        critical_start_time: "00:00",
        critical_end_time: "23:59",
        critical_duration_hours: 4,
        app_manager_escalation_hours: 24,
        admin_escalation_hours: 48,
        sla_days: department.sla_days || 3,
      });
    } finally {
      setTimingModalLoading(false);
    }
  };

  const handleSaveTimingModal = async (e) => {
    if (e) e.preventDefault();
    if (!timingModalDept || !timingModalConfig) return;
    setTimingModalError("");

    const appMgrHours = Number(timingModalConfig.app_manager_escalation_hours);
    const adminHours = Number(timingModalConfig.admin_escalation_hours);

    if (appMgrHours >= adminHours) {
      setTimingModalError(
        "App Manager escalation time must be strictly less than Admin escalation time.",
      );
      return;
    }

    setTimingModalSaving(true);
    try {
      const payload = {
        normal_start_time: timingModalConfig.normal_start_time,
        normal_end_time: timingModalConfig.normal_end_time,
        normal_duration_hours: Number(timingModalConfig.normal_duration_hours),
        medium_start_time: timingModalConfig.medium_start_time,
        medium_end_time: timingModalConfig.medium_end_time,
        medium_duration_hours: Number(timingModalConfig.medium_duration_hours),
        high_start_time: timingModalConfig.high_start_time,
        high_end_time: timingModalConfig.high_end_time,
        high_duration_hours: Number(timingModalConfig.high_duration_hours),
        critical_start_time: timingModalConfig.critical_start_time,
        critical_end_time: timingModalConfig.critical_end_time,
        critical_duration_hours: Number(
          timingModalConfig.critical_duration_hours,
        ),
        app_manager_escalation_hours: appMgrHours,
        ...(isAdmin ? { admin_escalation_hours: adminHours } : {}),
      };

      await departmentService.updateSlaConfig(
        timingModalDept.department_id,
        payload,
      );

      // If sla_days changed, also update the main department record
      if (
        timingModalConfig.sla_days &&
        Number(timingModalConfig.sla_days) !== Number(timingModalDept.sla_days)
      ) {
        await departmentService.update(timingModalDept.department_id, {
          sla_days: Number(timingModalConfig.sla_days),
        });
      }

      setMessage(
        `Timings & SLA configured successfully for ${timingModalDept.name}.`,
      );
      setTimingModalDept(null);
      reload();
    } catch (err) {
      setTimingModalError(
        getApiError(err, "Unable to save department timings."),
      );
    } finally {
      setTimingModalSaving(false);
    }
  };

  const startEdit = (department) => {
    setEditTarget(department);
    setEditName(department.name || "");
    setEditDescription(department.description || "");
    setEditSla(department.sla_days || 3);
    setEditComplaintTypes((department.complaint_types || []).join(", "));
    setEditLocationIds(department.location_ids || []);
  };

  const handleEditSubmit = async (e) => {
    e.preventDefault();
    setMessage("");
    setError("");

    if (!editName.trim()) {
      setError("Department name is required.");
      return;
    }

    // Campus-wide duplicate check
    const normalized = editName.trim().toLowerCase();
    const duplicate = (data?.departments || []).some(
      (d) =>
        d.department_id !== editTarget.department_id &&
        d.name.trim().toLowerCase() === normalized,
    );
    if (duplicate) {
      setError(
        `Department "${editName.trim()}" already exists. Please choose another name.`,
      );
      return;
    }

    try {
      await departmentService.update(editTarget.department_id, {
        name: editName.trim(),
        description: editDescription.trim(),
        sla_days: Number(editSla),
        complaint_types: editComplaintTypes
          .split(",")
          .map((item) => item.trim())
          .filter(Boolean),
        location_ids: editLocationIds,
      });
      setEditTarget(null);
      setMessage("Department updated successfully.");
      reload();
    } catch (err) {
      setError(getApiError(err, "Unable to update department."));
    }
  };

  const archiveDepartment = async (departmentId) => {
    setMessage("");
    setError("");
    try {
      await departmentService.update(departmentId, { archived: true });
      setMessage("Department archived successfully.");
      reload();
    } catch (err) {
      setError(getApiError(err, "Unable to archive department."));
    }
  };

  const restoreDepartment = async (departmentId) => {
    setMessage("");
    setError("");
    try {
      await departmentService.update(departmentId, { archived: false });
      setMessage("Department restored successfully.");
      reload();
    } catch (err) {
      setError(getApiError(err, "Unable to restore department."));
    }
  };

  const startDelete = (department) => {
    setDeleteTarget(department);
    setDeleteInput("");
  };

  const handleDelete = async () => {
    if (!deleteTarget || deleteInput !== "DELETE") return;
    const targetId = deleteTarget.department_id;
    setDeleteTarget(null);
    setMessage("");
    setError("");

    try {
      await departmentService.delete(targetId);
      setMessage("Department deleted successfully.");
      reload();
    } catch (err) {
      const errMsg = getApiError(err, "Unable to delete department.");
      if (errMsg.includes("Cannot delete department.")) {
        setDeleteDependencyError(errMsg);
      } else {
        setError(errMsg);
      }
    }
  };

  const handleArchiveFromError = async () => {
    const targetId =
      deleteDependencyError.match(/DEPT-[A-F0-9]+/i)?.[0] ||
      deleteTarget?.department_id;
    setDeleteDependencyError("");
    if (!targetId) return;

    try {
      await departmentService.update(targetId, { archived: true });
      setMessage("Department archived successfully.");
      reload();
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to archive department.");
    }
  };

  const openEditCategoriesModal = async (dept) => {
    setCategoryModalDept(dept);
    const types = Array.isArray(dept.complaint_types)
      ? [...dept.complaint_types]
      : [];
    setCategoryList(types);
    setNewCategoryInput("");
    setCategoryPriorities(
      dept.category_priorities ? { ...dept.category_priorities } : {},
    );

    const locId =
      selectedLocation ||
      (isAppManager ? data?.locations?.[0]?.location_id || "" : "ALL");
    setModalLocationId(locId);

    if (locId && locId !== "ALL") {
      try {
        const res = await departmentService.getCategoryPriorities(
          dept.department_id,
          locId,
        );
        if (res?.data?.priorities) {
          setCategoryPriorities((prev) => ({
            ...prev,
            ...res.data.priorities,
          }));
        }
      } catch (e) {
        console.error("Failed to load category priorities for location:", e);
      }
    }
  };

  const handleLocationChangeInModal = async (newLocId) => {
    setModalLocationId(newLocId);
    if (!categoryModalDept) return;
    try {
      const res = await departmentService.getCategoryPriorities(
        categoryModalDept.department_id,
        newLocId === "ALL" ? undefined : newLocId,
      );
      if (res?.data?.priorities) {
        setCategoryPriorities((prev) => ({
          ...(categoryModalDept.category_priorities || {}),
          ...res.data.priorities,
        }));
      }
    } catch (e) {
      console.error("Failed to load category priorities for location:", e);
    }
  };

  const handleAddCategoryItem = () => {
    const trimmed = newCategoryInput.trim();
    if (!trimmed) return;
    const items = trimmed
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    const updated = [...categoryList];
    for (const item of items) {
      if (!updated.includes(item)) {
        updated.push(item);
      }
    }
    setCategoryList(updated);
    setNewCategoryInput("");
  };

  const handleRemoveCategoryItem = (catToRemove) => {
    setCategoryList((prev) => prev.filter((c) => c !== catToRemove));
  };

  const handleSaveCategories = async () => {
    if (!categoryModalDept) return;
    setCategoryModalSaving(true);
    try {
      await departmentService.update(categoryModalDept.department_id, {
        complaint_types: categoryList,
      });

      if (categoryPriorityEnabled) {
        const targetLoc = isAppManager
          ? modalLocationId || selectedLocation || "ALL"
          : modalLocationId || selectedLocation || "ALL";

        for (const cat of categoryList) {
          const p = categoryPriorities[cat] || "Medium";
          await departmentService.updateCategoryPriority(
            categoryModalDept.department_id,
            {
              category_name: cat,
              priority: p,
              location_id: targetLoc,
            },
          );
        }
      }

      setMessage(
        `Updated covered categories and priorities for ${categoryModalDept.name}.`,
      );
      setCategoryModalDept(null);
      reload();
    } catch (err) {
      setError(getApiError(err, "Failed to update department categories."));
    } finally {
      setCategoryModalSaving(false);
    }
  };

  // Loaded departments filtered by location API
  const filteredDepartments = useMemo(() => {
    const list = data?.departments || [];
    if (!selectedLocation) return list;
    return list.filter(
      (d) =>
        (d.location_ids || []).includes(selectedLocation) ||
        d.location_id === selectedLocation,
    );
  }, [data, selectedLocation]);

  return {
    navigate,
    isAdmin,
    isAppManager,
    data,
    loading,
    reload,
    message,
    setMessage,
    error,
    setError,
    showArchived,
    setShowArchived,
    selectedLocation,
    setSelectedLocation,
    viewMode,
    setViewMode,
    expandedLocations,
    setExpandedLocations,
    toggleLocationExpand,
    expandAllLocations,
    collapseAllLocations,
    slaDeptId,
    setSlaDeptId,
    slaLoading,
    slaSaving,
    isEscalationOpen,
    setIsEscalationOpen,
    slaConfig,
    setSlaConfig,
    handleSaveSlaConfig,
    register,
    handleSubmit,
    errors,
    isSubmitting,
    createDepartment,
    editTarget,
    setEditTarget,
    editName,
    setEditName,
    editDescription,
    setEditDescription,
    editSla,
    setEditSla,
    editComplaintTypes,
    setEditComplaintTypes,
    startEdit,
    handleEditSubmit,
    viewLocationsTarget,
    setViewLocationsTarget,
    modalLocationIds,
    setModalLocationIds,
    locModalSaving,
    openOperatingLocationsModal,
    handleSaveLocationsModal,
    viewWorkforceTarget,
    setViewWorkforceTarget,
    eligibleStaff,
    eligibleStaffLoading,
    openWorkforceModal,
    deleteTarget,
    setDeleteTarget,
    deleteInput,
    setDeleteInput,
    deleteDependencyError,
    setDeleteDependencyError,
    startDelete,
    handleDelete,
    handleArchiveFromError,
    assignCoordsTarget,
    setAssignCoordsTarget,
    eligibleCoords,
    eligibleCoordsLoading,
    c1Selected,
    setC1Selected,
    c2Selected,
    setC2Selected,
    savingCoords,
    coordsModalError,
    openAssignCoordsModal,
    handleSaveCoordinators,
    viewCategoriesTarget,
    setViewCategoriesTarget,
    categoryModalDept,
    setCategoryModalDept,
    categoryList,
    newCategoryInput,
    setNewCategoryInput,
    categoryPriorities,
    setCategoryPriorities,
    modalLocationId,
    categoryModalSaving,
    categoryPriorityEnabled,
    openEditCategoriesModal,
    handleLocationChangeInModal,
    handleAddCategoryItem,
    handleRemoveCategoryItem,
    handleSaveCategories,
    timingModalDept,
    setTimingModalDept,
    timingModalLoading,
    timingModalSaving,
    timingModalError,
    timingModalConfig,
    setTimingModalConfig,
    openTimingsModal,
    handleSaveTimingModal,
    archiveDepartment,
    restoreDepartment,
    filteredDepartments,
  };
}
