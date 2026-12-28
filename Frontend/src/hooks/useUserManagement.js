import { useMemo, useState, useEffect } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { useForm } from "react-hook-form";
import {
  GraduationCap,
  MapPin,
  Shield,
  ShieldCheck,
  User,
  UserCheck,
  Users,
  Wrench,
} from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";
import { useAsyncData } from "./useAsyncData.js";
import { departmentService } from "../services/departmentService.js";
import { locationService } from "../services/locationService.js";
import { userService } from "../services/userService.js";
import { ROLES } from "../utils/constants.js";
import { getApiError } from "../api/axios.js";
import { useUserAssignmentsAndImport } from "./useUserAssignmentsAndImport.js";

export function useUserManagement() {
  const navigate = useNavigate();
  const { user: currentUser } = useAuth();
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [roleFilter, setRoleFilter] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [isRegisterOpen, setIsRegisterOpen] = useState(false);

  // Additional Multi-filter engine states
  const [locationFilter, setLocationFilter] = useState("");
  const [deptFilter, setDeptFilter] = useState("");
  const [yearFilter, setYearFilter] = useState("");

  // Dynamic Location Editing modal
  const [editLocationUser, setEditLocationUser] = useState(null);
  const [selectedLocationId, setSelectedLocationId] = useState("");
  const [savingLocation, setSavingLocation] = useState(false);

  // User Recycle Bin states
  const [showRecycleBin, setShowRecycleBin] = useState(false);
  const [recycleBinUsers, setRecycleBinUsers] = useState([]);
  const [loadingRecycleBin, setLoadingRecycleBin] = useState(false);

  // Password visibility toggles
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  // Student Lifecycle Status modal
  const [statusModalUser, setStatusModalUser] = useState(null);
  const [selectedLifecycleStatus, setSelectedLifecycleStatus] =
    useState("Active");
  const [savingStatus, setSavingStatus] = useState(false);

  // Edit Staff Name Modal
  const [editNameUser, setEditNameUser] = useState(null);
  const [editNameValue, setEditNameValue] = useState("");
  const [nameModalError, setNameModalError] = useState("");
  const [savingName, setSavingName] = useState(false);

  // Edit Responsibility & Role Modal
  const [editRespUser, setEditRespUser] = useState(null);
  const [selectedRespRole, setSelectedRespRole] = useState("employee");
  const [selectedCoordType, setSelectedCoordType] = useState("none"); // "none", "coordinator_1", "coordinator_2"
  const [selectedCoordDeptId, setSelectedCoordDeptId] = useState("");
  const [savingResp, setSavingResp] = useState(false);
  const [respModalError, setRespModalError] = useState("");

  // Status/Password toggle action states
  const [confirmAction, setConfirmAction] = useState(null);

  const {
    data,
    loading,
    error: fetchError,
    reload,
  } = useAsyncData(async () => {
    const [users, departments, locations] = await Promise.all([
      userService.list(),
      departmentService.list().catch(() => ({ data: [] })),
      locationService.list().catch(() => ({ data: [] })),
    ]);
    return {
      users: users.data || [],
      departments: departments.data || [],
      locations: locations.data || [],
    };
  }, []);

  const [searchParams, setSearchParams] = useSearchParams();
  const activeCategoryTab = searchParams.get("tab") || "students";

  const defaultRole =
    currentUser?.role === ROLES.APP_MANAGER
      ? ROLES.COORDINATOR
      : ROLES.APP_MANAGER;

  const {
    register,
    handleSubmit,
    reset,
    watch,
    formState: { errors, isSubmitting },
  } = useForm({
    defaultValues: { role: defaultRole, password: "", confirmPassword: "" },
  });

  // Top-level Category Tabs (Students, App Managers & Wardens, Employees & Coordinators, All)
  const CATEGORY_TABS = useMemo(
    () => [
      {
        key: "students",
        label: "Students",
        subLabel: "Resident & Day Students",
        icon: GraduationCap,
      },
      {
        key: "supervisors",
        label: "App Managers & Wardens",
        subLabel: "Location Leadership & Supervisors",
        icon: ShieldCheck,
      },
      {
        key: "staff",
        label: "Coordinators",
        subLabel: "Department Coordinators",
        icon: Wrench,
      },
      {
        key: "all",
        label: "All Accounts",
        subLabel: "Complete Institutional Directory",
        icon: Users,
      },
    ],
    [],
  );

  const categoryCounts = useMemo(() => {
    const all = data?.users || [];
    return {
      students: all.filter(
        (u) => (u.role || "").toLowerCase() === ROLES.STUDENT,
      ).length,
      supervisors: all.filter((u) => {
        const r = (u.role || "").toLowerCase();
        return (
          r === ROLES.APP_MANAGER ||
          r === ROLES.LOCATION_IN_CHARGE ||
          r === "warden"
        );
      }).length,
      staff: all.filter((u) => {
        const r = (u.role || "").toLowerCase();
        return (
          r === ROLES.EMPLOYEE ||
          r === ROLES.COORDINATOR ||
          Boolean(u.coordinator_position)
        );
      }).length,
      all: all.length,
    };
  }, [data?.users]);

  const handleCategoryTabChange = (newTab) => {
    setSearchParams({ tab: newTab });
    setQuery("");
    setStatusFilter("");
    setRoleFilter("");
    setActiveRoleTab("all");
    setLocationFilter("");
    setDeptFilter("");
    setYearFilter("");
  };

  // Role options available based on creator hierarchy and active category tab
  const allowedRoles = useMemo(() => {
    const isAppMgr = currentUser?.role === ROLES.APP_MANAGER;

    if (activeCategoryTab === "students") {
      return [{ value: ROLES.STUDENT, label: "Student" }];
    }
    if (activeCategoryTab === "supervisors") {
      const opts = [{ value: ROLES.LOCATION_IN_CHARGE, label: "Warden" }];
      if (!isAppMgr) {
        opts.unshift({ value: ROLES.APP_MANAGER, label: "App Manager" });
      }
      return opts;
    }
    if (activeCategoryTab === "staff") {
      return [{ value: ROLES.COORDINATOR, label: "Coordinator" }];
    }

    if (!isAppMgr) {
      return [
        { value: ROLES.APP_MANAGER, label: "App Manager" },
        { value: ROLES.COORDINATOR, label: "Coordinator" },
        { value: ROLES.LOCATION_IN_CHARGE, label: "Warden" },
        { value: ROLES.STUDENT, label: "Student" },
      ];
    }
    return [
      { value: ROLES.COORDINATOR, label: "Coordinator" },
      { value: ROLES.LOCATION_IN_CHARGE, label: "Warden" },
      { value: ROLES.STUDENT, label: "Student" },
    ];
  }, [currentUser, activeCategoryTab]);

  // Sync role in creation form when active tab or allowed roles change
  useEffect(() => {
    if (allowedRoles.length > 0) {
      reset((prev) => ({
        ...prev,
        role: allowedRoles[0].value,
      }));
    }
  }, [activeCategoryTab, allowedRoles, reset]);

  const yearOptions = ["1", "2", "3", "4"];

  const [activeRoleTab, setActiveRoleTab] = useState("all");

  const roleTabs = useMemo(
    () => [
      { id: "all", label: "All Roles", icon: Users },
      { id: ROLES.ADMINISTRATOR, label: "Admin", icon: Shield },
      { id: ROLES.APP_MANAGER, label: "App Manager", icon: UserCheck },
      { id: ROLES.COORDINATOR, label: "Coordinator", icon: Users },
      { id: ROLES.LOCATION_IN_CHARGE, label: "Warden", icon: MapPin },
      { id: ROLES.STUDENT, label: "Student", icon: User },
    ],
    [],
  );

  const getRoleCount = (tabId) => {
    const all = data?.users || [];
    if (tabId === "all") return all.length;
    return all.filter((u) => {
      const r = (u.role || "").toLowerCase();
      if (tabId === ROLES.LOCATION_IN_CHARGE) {
        return r === ROLES.LOCATION_IN_CHARGE || r === "warden";
      }
      return r === tabId.toLowerCase();
    }).length;
  };

  // Status/Role/Program/Location/Dept/Year filters & multi-field search run against filtered category
  const users = useMemo(() => {
    const rawUsers = data?.users || [];
    const rawLocations = data?.locations || [];
    const rawDepts = data?.departments || [];

    return rawUsers.filter((u) => {
      const uRole = (u.role || "").toLowerCase();

      // 1. Primary Category separation
      if (activeCategoryTab === "students") {
        if (uRole !== ROLES.STUDENT) return false;
      } else if (activeCategoryTab === "supervisors") {
        if (
          uRole !== ROLES.APP_MANAGER &&
          uRole !== ROLES.LOCATION_IN_CHARGE &&
          uRole !== "warden"
        ) {
          return false;
        }
      } else if (activeCategoryTab === "staff") {
        if (
          uRole !== ROLES.EMPLOYEE &&
          uRole !== ROLES.COORDINATOR &&
          !u.coordinator_position
        ) {
          return false;
        }
      }

      // 2. Location filter
      if (locationFilter) {
        const matchesSingle = u.location_id === locationFilter;
        const matchesMulti = (u.assigned_locations || []).includes(
          locationFilter,
        );
        if (!matchesSingle && !matchesMulti) return false;
      }

      // 4. Dept filter (chiefly staff/coordinators)
      if (deptFilter) {
        const matchesSingle = u.department_id === deptFilter;
        const matchesMulti = (u.assigned_departments || []).includes(
          deptFilter,
        );
        if (!matchesSingle && !matchesMulti) return false;
      }

      // 5. Year filter
      if (yearFilter && String(u.year || "") !== String(yearFilter))
        return false;

      // 6. Status filter
      if (statusFilter === "active" && !u.active && u.status !== "Active")
        return false;
      if (statusFilter === "disabled" && (u.active || u.status === "Active"))
        return false;
      if (
        statusFilter === "graduated" &&
        (u.status || "").toLowerCase() !== "graduated"
      )
        return false;
      if (
        statusFilter === "left_college" &&
        (u.status || "").toLowerCase() !== "left college"
      )
        return false;
      if (
        statusFilter === "transferred" &&
        (u.status || "").toLowerCase() !== "transferred"
      )
        return false;

      // 7. Granular Sub-Role filter
      const effectiveRole =
        roleFilter || (activeRoleTab !== "all" ? activeRoleTab : "");
      if (effectiveRole && effectiveRole !== "all") {
        const targetRole = effectiveRole.toLowerCase();
        if (
          targetRole === "warden" ||
          targetRole === ROLES.LOCATION_IN_CHARGE
        ) {
          if (uRole !== ROLES.LOCATION_IN_CHARGE && uRole !== "warden")
            return false;
        } else if (targetRole === "coordinator") {
          if (uRole !== ROLES.COORDINATOR && !u.coordinator_position)
            return false;
        } else if (targetRole === "employee_only") {
          if (uRole !== ROLES.EMPLOYEE || u.coordinator_position) return false;
        } else if (uRole !== targetRole) {
          return false;
        }
      }

      // 8. Query Search (matches Name, Email, Role, User ID, Roll Number, Location, Department)
      if (query.trim()) {
        const q = query.toLowerCase().trim();
        const nameMatch = (u.name || "").toLowerCase().includes(q);
        const emailMatch = (u.email || "").toLowerCase().includes(q);
        const roleMatch = (u.role || "")
          .replace(/_/g, " ")
          .toLowerCase()
          .includes(q);
        const idMatch =
          (u.user_id || "").toLowerCase().includes(q) ||
          (u.roll_number || "").toLowerCase().includes(q);

        if (nameMatch || emailMatch || roleMatch || idMatch) return true;

        // Location lookup
        const locObj = rawLocations.find(
          (l) => l.location_id === u.location_id,
        );
        const locName =
          u.location_name ||
          locObj?.name ||
          u.hostel ||
          u.block ||
          u.location_id ||
          "";
        const locMatch = locName.toLowerCase().includes(q);

        // Department lookup
        const deptObj = rawDepts.find(
          (d) => d.department_id === u.department_id,
        );
        const deptName =
          u.department_name || deptObj?.name || u.department_id || "";
        const deptMatch = deptName.toLowerCase().includes(q);

        if (!locMatch && !deptMatch) {
          return false;
        }
      }

      return true;
    });
  }, [
    data,
    activeCategoryTab,
    query,
    statusFilter,
    roleFilter,
    activeRoleTab,
    locationFilter,
    deptFilter,
    yearFilter,
  ]);

  const handleClearFilters = () => {
    setQuery("");
    setStatusFilter("");
    setRoleFilter("");
    setActiveRoleTab("all");
    setLocationFilter("");
    setDeptFilter("");
    setYearFilter("");
  };

  const loadRecycleBin = async () => {
    setLoadingRecycleBin(true);
    try {
      const res = await userService.listRecycleBin();
      setRecycleBinUsers(res.data?.users || []);
    } catch (err) {
      setError(getApiError(err, "Failed to load recycle bin users."));
    } finally {
      setLoadingRecycleBin(false);
    }
  };

  const handleRestoreUser = async (userId, name) => {
    setError("");
    try {
      await userService.restoreUser(userId);
      setMessage(`Restored user account for ${name}.`);
      loadRecycleBin();
      reload();
    } catch (err) {
      setError(getApiError(err, "Failed to restore user account."));
    }
  };

  const handleSaveLocation = async () => {
    if (!editLocationUser) return;
    setSavingLocation(true);
    setError("");
    try {
      await userService.update(editLocationUser.user_id, {
        location_id: selectedLocationId || null,
      });
      setMessage(`Updated operational location for ${editLocationUser.name}.`);
      setEditLocationUser(null);
      reload();
    } catch (err) {
      setError(getApiError(err, "Failed to update user location."));
    } finally {
      setSavingLocation(false);
    }
  };

  const handleExportUsers = async (format = "csv") => {
    setError("");
    try {
      const response = await userService.exportUsers({
        format,
        search: query || undefined,
        role:
          roleFilter || (activeRoleTab !== "all" ? activeRoleTab : undefined),
        status: statusFilter || undefined,
        department_id: deptFilter || undefined,
        location_id: locationFilter || undefined,
      });
      const blob = new Blob([response.data], {
        type:
          format === "csv"
            ? "text/csv"
            : "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `users_export_${new Date().toISOString().slice(0, 10)}.${format}`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } catch (err) {
      setError(
        getApiError(err, `Failed to export users as ${format.toUpperCase()}.`),
      );
    }
  };

  const onSubmit = async (values) => {
    setMessage("");
    setError("");

    if (values.password !== values.confirmPassword) {
      setError("Confirm Password does not match Temporary Password.");
      return;
    }

    const payload = {
      name: values.name,
      email: values.email,
      password: values.password,
      role: values.role,
      department_id: null,
      location_id: null,
    };
    try {
      const res = await userService.create(payload);
      const createdUser = res?.data;
      reset({ role: defaultRole, password: "", confirmPassword: "" });
      if (createdUser?.activation_link) {
        setMessage(
          `User account created successfully! Welcome & activation email dispatched to ${payload.email}.`,
        );
      } else {
        setMessage("User account created successfully.");
      }
      reload();
    } catch (err) {
      setError(getApiError(err, "Unable to create user."));
    }
  };

  // Student Lifecycle Status Update
  const handleUpdateStudentStatus = async () => {
    if (!statusModalUser) return;
    setSavingStatus(true);
    setError("");
    try {
      await userService.updateStatus(
        statusModalUser.user_id,
        selectedLifecycleStatus,
      );
      setMessage(
        `Updated ${statusModalUser.name}'s lifecycle status to "${selectedLifecycleStatus}".`,
      );
      setStatusModalUser(null);
      reload();
    } catch (err) {
      setError(getApiError(err, "Failed to update student lifecycle status."));
    } finally {
      setSavingStatus(false);
    }
  };

  // Edit Staff Name Handlers
  const openEditNameModal = (user) => {
    setEditNameUser(user);
    setEditNameValue(user.name || "");
    setNameModalError("");
  };

  const handleSaveName = async () => {
    if (!editNameUser || !editNameValue.trim()) return;
    setSavingName(true);
    setNameModalError("");
    try {
      await userService.updateResponsibilityAndRole(editNameUser.user_id, {
        name: editNameValue.trim(),
      });
      setMessage(
        `Staff member name updated to "${editNameValue.trim()}" successfully.`,
      );
      setEditNameUser(null);
      reload();
    } catch (err) {
      setNameModalError(
        err?.response?.data?.detail || "Failed to update staff member name.",
      );
    } finally {
      setSavingName(false);
    }
  };

  // Edit Responsibility & Role Handlers
  const openEditResponsibilityModal = (user) => {
    setEditRespUser(user);
    setSelectedRespRole((user.role || "employee").toLowerCase());

    const cPos = user.coordinator_position || "";
    if (user.coordinator_slot === 1 || cPos.startsWith("Coordinator 1")) {
      setSelectedCoordType("coordinator_1");
    } else if (
      user.coordinator_slot === 2 ||
      cPos.startsWith("Coordinator 2")
    ) {
      setSelectedCoordType("coordinator_2");
    } else if ((user.role || "").toLowerCase() === "coordinator") {
      setSelectedCoordType("coordinator_1");
    } else {
      setSelectedCoordType("none");
    }

    const initialDeptId =
      user.coordinator_department_id ||
      user.department_id ||
      (user.assigned_departments && user.assigned_departments[0]) ||
      (data?.departments && data.departments[0]?.department_id) ||
      "";
    setSelectedCoordDeptId(initialDeptId);
    setRespModalError("");
  };

  const handleSaveResponsibility = async () => {
    if (!editRespUser) return;
    setSavingResp(true);
    setRespModalError("");
    try {
      const payload = {
        role: selectedRespRole,
        coordinator_type: ["employee", "coordinator"].includes(selectedRespRole)
          ? selectedCoordType
          : "none",
        department_id:
          selectedCoordType !== "none" ? selectedCoordDeptId : null,
      };
      await userService.updateResponsibilityAndRole(
        editRespUser.user_id,
        payload,
      );
      setMessage(
        `Updated responsibility and role for ${editRespUser.name} successfully.`,
      );
      setEditRespUser(null);
      reload();
    } catch (err) {
      setRespModalError(
        err?.response?.data?.detail ||
          "Failed to update responsibility and role.",
      );
    } finally {
      setSavingResp(false);
    }
  };

  // User Actions (Status Toggle / Password Reset)
  const handleToggleStatus = (targetUser) => {
    const nextActive = !targetUser.active;

    // Reactivation Hierarchy Rule
    if (nextActive && !targetUser.active) {
      const deactRole = (targetUser.deactivated_by_role || "").toLowerCase();
      const currentRole = (currentUser?.role || "").toLowerCase();
      if (
        (deactRole === "administrator" || deactRole === "admin") &&
        currentRole === ROLES.APP_MANAGER
      ) {
        setError(
          "This account was deactivated by an Admin and cannot be reactivated by an App Manager.",
        );
        return;
      }
    }

    setConfirmAction({
      title: `${nextActive ? "Enable" : "Disable"} User`,
      message: `Are you sure you want to mark ${targetUser.name} as ${nextActive ? "active" : "inactive"}?`,
      confirmLabel: nextActive ? "Enable" : "Disable",
      tone: nextActive ? "success" : "danger",
      action: async () => {
        try {
          await userService.toggleStatus(targetUser.user_id, nextActive);
          setMessage(`User status updated.`);
          reload();
        } catch (err) {
          setError(getApiError(err, "Failed to update user status."));
        }
      },
    });
  };

  const handleResetPassword = (targetUser) => {
    setConfirmAction({
      title: "Reset Password",
      message: `Reset temporary password for ${targetUser.name}? Complexity requirements will be enforced on their next login.`,
      confirmLabel: "Reset Password",
      tone: "primary",
      action: async () => {
        try {
          await userService.resetPassword(targetUser.user_id, "tempPass123!");
          setMessage(`Password reset to 'tempPass123!' successfully.`);
        } catch (err) {
          setError(getApiError(err, "Failed to reset password."));
        }
      },
    });
  };

  const handleForceDelete = async (targetUser) => {
    setError("");
    if (targetUser.active) {
      setError(
        `Cannot force delete ${targetUser.name} while active. Please deactivate/disable the user account first.`,
      );
      return;
    }
    let impactMessage = `Are you sure you want to permanently remove ${targetUser.name}'s account?`;
    try {
      const impact = await userService.getDeletionImpact(targetUser.user_id);
      const bySource = impact.data?.by_source || {};
      const entries = Object.entries(bySource);
      if (entries.length > 0) {
        const summary = entries
          .map(([label, count]) => `${count} ${label.replace(/_/g, " ")}`)
          .join(", ");
        impactMessage = `${targetUser.name} has existing historical records (${summary}). These will be preserved — the account will be soft-deleted (not physically removed) so this history stays valid and viewable.`;
      } else {
        impactMessage = `${targetUser.name} has no historical records referencing it. The account will be soft-deleted and hidden from active lists.`;
      }
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          "Unable to check the account's historical records before deletion.",
      );
      return;
    }
    setConfirmAction({
      title: "Force Delete User",
      message: impactMessage,
      confirmLabel: "Force Delete User",
      tone: "danger",
      action: async () => {
        try {
          await userService.forceDelete(targetUser.user_id);
          setMessage(`${targetUser.name} was force-deleted successfully.`);
          reload();
        } catch (err) {
          setError(
            err?.response?.data?.detail || "Failed to force delete user.",
          );
        }
      },
    });
  };

  const assignImport = useUserAssignmentsAndImport({
    data,
    reload,
    setMessage,
    setError,
  });

  return {
    navigate,
    currentUser,
    data,
    loading,
    fetchError,
    reload,
    query,
    setQuery,
    statusFilter,
    setStatusFilter,
    roleFilter,
    setRoleFilter,
    message,
    setMessage,
    error,
    setError,
    isRegisterOpen,
    setIsRegisterOpen,
    locationFilter,
    setLocationFilter,
    deptFilter,
    setDeptFilter,
    yearFilter,
    setYearFilter,
    editLocationUser,
    setEditLocationUser,
    selectedLocationId,
    setSelectedLocationId,
    savingLocation,
    handleSaveLocation,
    showRecycleBin,
    setShowRecycleBin,
    recycleBinUsers,
    loadingRecycleBin,
    loadRecycleBin,
    handleRestoreUser,
    showPassword,
    setShowPassword,
    showConfirmPassword,
    setShowConfirmPassword,
    statusModalUser,
    setStatusModalUser,
    selectedLifecycleStatus,
    setSelectedLifecycleStatus,
    savingStatus,
    handleUpdateStudentStatus,
    editNameUser,
    setEditNameUser,
    editNameValue,
    setEditNameValue,
    nameModalError,
    savingName,
    openEditNameModal,
    handleSaveName,
    editRespUser,
    setEditRespUser,
    selectedRespRole,
    setSelectedRespRole,
    selectedCoordType,
    setSelectedCoordType,
    selectedCoordDeptId,
    setSelectedCoordDeptId,
    savingResp,
    respModalError,
    openEditResponsibilityModal,
    handleSaveResponsibility,
    confirmAction,
    setConfirmAction,
    activeCategoryTab,
    register,
    handleSubmit,
    watch,
    errors,
    isSubmitting,
    CATEGORY_TABS,
    categoryCounts,
    handleCategoryTabChange,
    allowedRoles,
    yearOptions,
    activeRoleTab,
    setActiveRoleTab,
    roleTabs,
    getRoleCount,
    users,
    handleClearFilters,
    handleExportUsers,
    onSubmit,
    handleToggleStatus,
    handleResetPassword,
    handleForceDelete,
    ...assignImport,
  };
}
