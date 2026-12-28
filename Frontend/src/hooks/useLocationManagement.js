import { useMemo, useState } from "react";
import {
  getInitialDepts,
  getLocationType,
} from "../constants/locationTemplates.js";
import { useAsyncData } from "./useAsyncData.js";
import { departmentService } from "../services/departmentService.js";
import { locationService } from "../services/locationService.js";
import { userService } from "../services/userService.js";
import { ROLES } from "../utils/constants.js";

export function useLocationManagement() {
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [showArchived, setShowArchived] = useState(false);
  const [query, setQuery] = useState("");
  const [selectedTypeFilter, setSelectedTypeFilter] = useState("");
  const [showBulkImport, setShowBulkImport] = useState(false);

  const [createModalType, setCreateModalType] = useState(null);
  const [newLocationName, setNewLocationName] = useState("");
  const [newPublicComplaintAccess, setNewPublicComplaintAccess] =
    useState("everyone");
  const [selectedDeptIds, setSelectedDeptIds] = useState([]);
  const [locDeptsConfig, setLocDeptsConfig] = useState([]);

  const [showNewTypeModal, setShowNewTypeModal] = useState(false);
  const [newTypeName, setNewTypeName] = useState("");
  const [newTypeDescription, setNewTypeDescription] = useState("");
  const [typeDeptsConfig, setTypeDeptsConfig] = useState([]);

  const [editTarget, setEditTarget] = useState(null);
  const [editName, setEditName] = useState("");
  const [editType, setEditType] = useState("");
  const [editPublicComplaintAccess, setEditPublicComplaintAccess] =
    useState("everyone");
  const [editDeptIds, setEditDeptIds] = useState([]);

  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleteInput, setDeleteInput] = useState("");
  const [deleteDependencyError, setDeleteDependencyError] = useState("");

  const { data, loading, reload } = useAsyncData(async () => {
    const [typesRes, locationsRes, inChargesRes, appManagersRes, deptsRes] =
      await Promise.all([
        locationService
          .listTypes({ include_archived: showArchived })
          .catch(() => ({ data: [] })),
        locationService.list({ include_archived: showArchived }),
        userService.list(ROLES.LOCATION_IN_CHARGE).catch(() => ({ data: [] })),
        userService.list(ROLES.APP_MANAGER).catch(() => ({ data: [] })),
        departmentService
          .list({ include_archived: false })
          .catch(() => ({ data: [] })),
      ]);
    return {
      locationTypes: typesRes.data || [],
      locations: locationsRes.data || [],
      inCharges: inChargesRes.data || [],
      appManagers: appManagersRes.data || [],
      departments: deptsRes.data || [],
    };
  }, [showArchived]);

  const openCreateLocationModal = (type_name) => {
    setCreateModalType(type_name);
    setNewLocationName("");
    const allDeptIds = (data?.departments || []).map((d) => d.department_id);
    setSelectedDeptIds(allDeptIds);
    setLocDeptsConfig(getInitialDepts(type_name));
    setNewPublicComplaintAccess(
      (type_name || "").toLowerCase().includes("hostel")
        ? "location_only"
        : "everyone",
    );
  };

  const openCreateTypeModal = () => {
    setNewTypeName("");
    setNewTypeDescription("");
    setTypeDeptsConfig(getInitialDepts("Other / Not Sure"));
    setShowNewTypeModal(true);
  };

  const handleCreateSubmit = async (e) => {
    e.preventDefault();
    setMessage("");
    setError("");

    if (!newLocationName.trim()) {
      setError("Location name is required.");
      return;
    }

    const normalized = newLocationName.trim().toLowerCase();
    const duplicate = (data?.locations || []).some(
      (l) => l.name.trim().toLowerCase() === normalized,
    );
    if (duplicate) {
      setError(
        `Location "${newLocationName.trim()}" already exists. Please choose another name.`,
      );
      return;
    }

    try {
      await locationService.create({
        name: newLocationName.trim(),
        location_type: createModalType,
        department_ids: selectedDeptIds,
        complaint_submission_policy: newPublicComplaintAccess,
        public_complaint_access: newPublicComplaintAccess,
      });
      setCreateModalType(null);
      setNewLocationName("");
      setMessage(
        `New location "${newLocationName.trim()}" created successfully with ${selectedDeptIds.length} operating department(s).`,
      );
      reload();
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to create location.");
    }
  };

  const handleCreateTypeSubmit = async (e) => {
    e.preventDefault();
    setMessage("");
    setError("");

    if (!newTypeName.trim()) {
      setError("Location Type name is required.");
      return;
    }

    const enabledDepts = typeDeptsConfig
      .filter((d) => d.enabled && d.name.trim())
      .map((d) => ({
        name: d.name.trim(),
        sla_days: Number(d.sla_days) || 2,
        complaint_types: d.complaint_types || [],
      }));

    try {
      await locationService.createType({
        name: newTypeName.trim(),
        description: newTypeDescription.trim(),
        departments: enabledDepts,
      });
      setShowNewTypeModal(false);
      setNewTypeName("");
      setNewTypeDescription("");
      setMessage(
        `Location Type "${newTypeName.trim()}" created successfully with ${enabledDepts.length} default department template(s).`,
      );
      reload();
    } catch (err) {
      setError(
        err?.response?.data?.detail || "Unable to create Location Type.",
      );
    }
  };

  const assignAppManager = async (locationId, appManagerId) => {
    setMessage("");
    setError("");
    try {
      if (!appManagerId) {
        await locationService.unassignAppManager(locationId);
        setMessage("Location App Manager unassigned successfully.");
      } else {
        await locationService.assignAppManager(locationId, appManagerId);
        setMessage("Location App Manager assigned successfully.");
      }
      reload();
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to assign App Manager.");
    }
  };

  const assignInCharge = async (locationId, inChargeId) => {
    setMessage("");
    setError("");
    try {
      if (!inChargeId) {
        await locationService.unassignInCharge(locationId);
        setMessage("Warden unassigned successfully.");
      } else {
        await locationService.assignInCharge(locationId, inChargeId);
        setMessage("Warden assigned successfully.");
      }
      reload();
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to assign warden.");
    }
  };

  const startEdit = (location) => {
    setEditTarget(location);
    setEditName(location.name);
    setEditType(location.location_type || getLocationType(location));
    setEditPublicComplaintAccess(
      location.complaint_submission_policy ||
        location.public_complaint_access ||
        ((location.location_type || "").toLowerCase().includes("hostel")
          ? "location_only"
          : "everyone"),
    );
    setEditDeptIds(
      location.department_ids ||
        (location.departments || []).map((d) => d.department_id) ||
        [],
    );
  };

  const handleEditSubmit = async (e) => {
    e.preventDefault();
    setMessage("");
    setError("");

    if (!editName.trim()) {
      setError("Location name is required.");
      return;
    }

    try {
      await locationService.update(editTarget.location_id, {
        name: editName.trim(),
        location_type: editType,
        complaint_submission_policy: editPublicComplaintAccess,
        public_complaint_access: editPublicComplaintAccess,
        department_ids: editDeptIds,
      });
      setEditTarget(null);
      setMessage(`Location "${editName.trim()}" updated successfully.`);
      reload();
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to update location.");
    }
  };

  const archiveLocation = async (locationId) => {
    if (locationId === "LOC_OTHER") {
      setError(
        "The default 'Other / Not Sure' location is required by system triage and cannot be archived.",
      );
      return;
    }
    setMessage("");
    setError("");
    try {
      await locationService.update(locationId, { archived: true });
      setMessage("Location archived successfully.");
      reload();
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to archive location.");
    }
  };

  const startDelete = (location) => {
    if (location?.location_id === "LOC_OTHER") {
      setError(
        "The default 'Other / Not Sure' location is required by system triage and cannot be deleted.",
      );
      return;
    }
    setDeleteTarget(location);
    setDeleteInput("");
    setDeleteDependencyError("");
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setMessage("");
    setError("");
    setDeleteDependencyError("");

    try {
      await locationService.delete(deleteTarget.location_id);
      setMessage(`Location "${deleteTarget.name}" deleted permanently.`);
      setDeleteTarget(null);
      reload();
    } catch (err) {
      const errMsg =
        err?.response?.data?.detail || "Unable to delete location.";
      if (
        errMsg.toLowerCase().includes("cannot delete") ||
        errMsg.toLowerCase().includes("active complaints") ||
        errMsg.toLowerCase().includes("assigned users")
      ) {
        setDeleteDependencyError(errMsg);
      } else {
        setError(errMsg);
        setDeleteTarget(null);
      }
    }
  };

  const handleArchiveFromError = async () => {
    if (!deleteTarget) return;
    await archiveLocation(deleteTarget.location_id);
    setDeleteDependencyError("");
    setDeleteTarget(null);
  };

  const filteredLocations = useMemo(() => {
    let rawLocs = data?.locations || [];
    if (showArchived) {
      rawLocs = rawLocs.filter((loc) => loc.archived === true);
    } else {
      rawLocs = rawLocs.filter((loc) => !loc.archived);
    }
    if (!query.trim() && !selectedTypeFilter) return rawLocs;

    return rawLocs.filter((loc) => {
      const type = loc.location_type || getLocationType(loc);
      if (selectedTypeFilter && type !== selectedTypeFilter) return false;

      if (query.trim()) {
        const q = query.toLowerCase().trim();
        const nameMatch = (loc.name || "").toLowerCase().includes(q);
        const typeMatch = (type || "").toLowerCase().includes(q);

        const appMgr = (data?.appManagers || []).find(
          (u) => u.user_id === loc.app_manager_id,
        );
        const appMgrMatch = (appMgr?.name || "").toLowerCase().includes(q);

        const inCharge = (data?.inCharges || []).find(
          (u) => u.user_id === loc.in_charge_id,
        );
        const inChargeMatch = (inCharge?.name || "").toLowerCase().includes(q);

        if (!nameMatch && !typeMatch && !appMgrMatch && !inChargeMatch) {
          return false;
        }
      }

      return true;
    });
  }, [data, query, selectedTypeFilter, showArchived]);

  return {
    message,
    setMessage,
    error,
    setError,
    showArchived,
    setShowArchived,
    query,
    setQuery,
    selectedTypeFilter,
    setSelectedTypeFilter,
    showBulkImport,
    setShowBulkImport,
    createModalType,
    setCreateModalType,
    newLocationName,
    setNewLocationName,
    newPublicComplaintAccess,
    setNewPublicComplaintAccess,
    selectedDeptIds,
    setSelectedDeptIds,
    locDeptsConfig,
    showNewTypeModal,
    setShowNewTypeModal,
    newTypeName,
    setNewTypeName,
    newTypeDescription,
    setNewTypeDescription,
    typeDeptsConfig,
    setTypeDeptsConfig,
    editTarget,
    setEditTarget,
    editName,
    setEditName,
    editType,
    setEditType,
    editPublicComplaintAccess,
    setEditPublicComplaintAccess,
    editDeptIds,
    setEditDeptIds,
    deleteTarget,
    setDeleteTarget,
    deleteInput,
    setDeleteInput,
    deleteDependencyError,
    setDeleteDependencyError,
    data,
    loading,
    reload,
    openCreateLocationModal,
    openCreateTypeModal,
    handleCreateSubmit,
    handleCreateTypeSubmit,
    assignAppManager,
    assignInCharge,
    startEdit,
    handleEditSubmit,
    archiveLocation,
    startDelete,
    handleDelete,
    handleArchiveFromError,
    filteredLocations,
  };
}
