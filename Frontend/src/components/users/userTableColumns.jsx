import {
  Building,
  Check,
  Edit2,
  FileText,
  GraduationCap,
  Key,
  MapPin,
  Shield,
  ShieldAlert,
  ShieldX,
  Trash2,
  UserCheck,
  Users,
  Wrench,
} from "lucide-react";
import Button from "../Button.jsx";
import Badge from "../Badge.jsx";
import { setupService } from "../../services/setupService.js";
import { ROLES, getRoleDisplayName } from "../../utils/constants.js";

export function getUserTableColumns({
  activeCategoryTab,
  currentUser,
  data,
  navigate,
  setStatusModalUser,
  setSelectedLifecycleStatus,
  setSlipData,
  setError,
  handleToggleStatus,
  handleResetPassword,
  handleForceDelete,
  setEditLocationUser,
  setSelectedLocationId,
  openManageLocationsModal,
  openEditNameModal,
  openEditResponsibilityModal,
  openManageEmployeeModal,
}) {
  // Shared Actions Renderer
  const renderActions = (row) => {
    const isUserActive = Boolean(row.active);
    const isSelf = row.user_id === currentUser?.user_id;
    const canManage =
      currentUser?.role === ROLES.ADMINISTRATOR ||
      (currentUser?.role === ROLES.APP_MANAGER &&
        ![ROLES.ADMINISTRATOR, ROLES.APP_MANAGER].includes(row.role));

    if (isSelf) {
      return (
        <span
          className="text-slate-400 font-semibold text-xs italic"
          title="You cannot deactivate or delete your own account"
        >
          Current User (Self)
        </span>
      );
    }

    if (!canManage)
      return <span className="text-slate-400 font-semibold text-xs">-</span>;

    const deactRole = (row.deactivated_by_role || "").toLowerCase();
    const myRole = (currentUser?.role || "").toLowerCase();
    const isBlockedReactivation =
      !isUserActive &&
      (deactRole === "administrator" || deactRole === "admin") &&
      myRole === ROLES.APP_MANAGER;

    return (
      <div className="flex items-center gap-1.5">
        {row.role === ROLES.STUDENT && (
          <Button
            variant="subtle"
            size="sm"
            onClick={() => {
              setStatusModalUser(row);
              setSelectedLifecycleStatus(
                row.status || (isUserActive ? "Active" : "Inactive"),
              );
            }}
            className="!h-8 px-2 text-xs font-bold text-sky-600 hover:bg-sky-50 dark:hover:bg-sky-950/40"
            title="Manage Student Lifecycle Status (Graduated, Transferred, etc.)"
          >
            <GraduationCap className="h-4 w-4" />
          </Button>
        )}
        {row.role !== ROLES.STUDENT && (
          <Button
            variant="subtle"
            size="sm"
            onClick={async () => {
              try {
                const res = await setupService.resetWorkerPassword(row.user_id);
                setSlipData(res);
              } catch (err) {
                setError(
                  err?.response?.data?.detail ||
                    "Failed to generate temporary password slip.",
                );
              }
            }}
            className="!h-8 px-2 text-xs font-bold text-amber-600 hover:bg-amber-50 dark:hover:bg-amber-950/40"
            title="Generate Worker Login Slip (CP-XXXX)"
          >
            <FileText className="h-4 w-4" />
          </Button>
        )}
        <Button
          variant="subtle"
          size="sm"
          disabled={isBlockedReactivation}
          onClick={() => handleToggleStatus(row)}
          className={`!h-8 px-2 text-xs font-bold ${isBlockedReactivation ? "opacity-50 cursor-not-allowed" : ""}`}
          title={
            isBlockedReactivation
              ? "Deactivated by Admin - App Manager cannot reactivate"
              : isUserActive
                ? "Disable Account"
                : "Enable Account"
          }
        >
          {isUserActive ? (
            <ShieldX className="h-4 w-4 text-red-500" />
          ) : (
            <Check
              className={`h-4 w-4 ${isBlockedReactivation ? "text-slate-400" : "text-emerald-500"}`}
            />
          )}
        </Button>
        <Button
          variant="subtle"
          size="sm"
          onClick={() => handleResetPassword(row)}
          className="!h-8 px-2 text-xs font-bold text-slate-600 hover:bg-slate-100 dark:hover:bg-slate-800"
          title="Reset Password"
        >
          <Key className="h-4 w-4" />
        </Button>
        {currentUser?.role === ROLES.ADMINISTRATOR && (
          <Button
            variant="subtle"
            size="sm"
            disabled={isUserActive}
            onClick={() => handleForceDelete(row)}
            className={`!h-8 px-2 text-xs font-bold text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40 ${isUserActive ? "opacity-40 cursor-not-allowed" : ""}`}
            title={
              isUserActive
                ? "Deactivate user account before Force Delete"
                : "Force Delete User"
            }
          >
            <Trash2 className="h-4 w-4" />
          </Button>
        )}
      </div>
    );
  };

  const renderStatusBadge = (row) => {
    const isUserActive = Boolean(row.active);
    const st = row.status || (isUserActive ? "Active" : "Disabled");
    let tone = isUserActive ? "success" : "danger";
    if (st === "Graduated") tone = "info";
    else if (st === "Left College" || st === "Transferred") tone = "warning";
    return <Badge tone={tone}>{st}</Badge>;
  };

  // 1. Students tab columns
  if (activeCategoryTab === "students") {
    return [
      {
        key: "name",
        header: "Student",
        render: (row) => (
          <div>
            <div className="font-bold text-slate-900 dark:text-slate-100">
              {row.name}
            </div>
            <div className="text-xs text-slate-500 dark:text-slate-400 font-mono mt-0.5">
              {row.email}
            </div>
          </div>
        ),
      },
      {
        key: "identifier",
        header: "Roll / Student ID",
        render: (row) => (
          <span className="font-mono text-xs font-semibold px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
            {row.roll_number || row.user_id}
          </span>
        ),
      },
      {
        key: "academic",
        header: "Academic Year",
        render: (row) => (
          <div className="text-xs">
            <span className="text-slate-700 dark:text-slate-300 font-semibold">
              Year {row.year || 1}
            </span>
          </div>
        ),
      },
      {
        key: "location",
        header: "Resident Hostel / Location",
        render: (row) => {
          const locObj = (data?.locations || []).find(
            (l) => l.location_id === row.location_id,
          );
          const locName =
            row.location_name || locObj?.name || row.hostel || row.block || "";
          const canEditLoc =
            currentUser?.role === ROLES.ADMINISTRATOR ||
            currentUser?.role === ROLES.APP_MANAGER ||
            currentUser?.role === ROLES.LOCATION_IN_CHARGE;

          return (
            <div className="flex items-center gap-1.5">
              {locName ? (
                <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                  <MapPin className="h-3.5 w-3.5 text-primary shrink-0" />
                  {locName}
                </span>
              ) : (
                <span className="text-slate-400 text-xs font-semibold">
                  Unassigned
                </span>
              )}
              {canEditLoc && (
                <button
                  type="button"
                  onClick={() => {
                    setEditLocationUser(row);
                    setSelectedLocationId(row.location_id || "");
                  }}
                  className="text-slate-400 hover:text-primary p-1 rounded hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                  title="Edit Student Resident Location"
                >
                  <Edit2 className="h-3.5 w-3.5" />
                </button>
              )}
            </div>
          );
        },
      },
      {
        key: "lifecycle",
        header: "Lifecycle Status",
        render: (row) => renderStatusBadge(row),
      },
      {
        key: "actions",
        header: "Action controls",
        render: (row) => renderActions(row),
      },
    ];
  }

  // 2. SUPERVISORS TAB COLUMNS (App Managers & Wardens)
  if (activeCategoryTab === "supervisors") {
    return [
      {
        key: "name",
        header: "Supervisor",
        render: (row) => (
          <div>
            <div className="font-bold text-slate-900 dark:text-slate-100">
              {row.name}
            </div>
            <div className="text-xs text-slate-500 dark:text-slate-400 font-mono mt-0.5">
              {row.email}
            </div>
          </div>
        ),
      },
      {
        key: "role",
        header: "Leadership Role",
        render: (row) => {
          const isAppMgr = (row.role || "").toLowerCase() === "app_manager";
          return (
            <span
              className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-bold ${
                isAppMgr
                  ? "bg-sky-50 dark:bg-sky-950/40 text-sky-800 dark:text-indigo-300 border border-indigo-200/50 dark:border-indigo-800/50"
                  : "bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 border border-amber-200/50 dark:border-amber-800/50"
              }`}
            >
              {isAppMgr ? (
                <UserCheck className="h-3.5 w-3.5" />
              ) : (
                <MapPin className="h-3.5 w-3.5" />
              )}
              {getRoleDisplayName(row.role)}
            </span>
          );
        },
      },
      {
        key: "locations",
        header: "Supervised / Managed Locations",
        render: (row) => {
          const uRole = (row.role || "").toLowerCase();
          const isAppMgr = uRole === "app_manager";
          let locNames = row.assigned_location_names || [];
          if (!locNames.length && (row.assigned_locations || []).length > 0) {
            locNames = row.assigned_locations.map((lid) => {
              const l = (data?.locations || []).find(
                (loc) => loc.location_id === lid,
              );
              return l ? l.name : lid;
            });
          }
          if (!locNames.length) {
            locNames = (data?.locations || [])
              .filter(
                (loc) =>
                  (isAppMgr ? loc.app_manager_id : loc.in_charge_id) ===
                  row.user_id,
              )
              .map((loc) => loc.name);
          }

          const btnTheme = isAppMgr
            ? "bg-sky-50 dark:bg-sky-950/40 text-sky-800 dark:text-indigo-300 hover:bg-indigo-100 border-indigo-200/50 dark:border-indigo-800/50"
            : "bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 hover:bg-amber-100 border-amber-200/50 dark:border-amber-800/50";
          const iconColor = isAppMgr ? "text-sky-600" : "text-amber-500";

          return (
            <button
              type="button"
              onClick={() => openManageLocationsModal(row)}
              className={`group inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all border shadow-xs text-left ${btnTheme}`}
              title="Click to view or edit assigned locations"
            >
              <MapPin
                className={`h-3.5 w-3.5 shrink-0 ${iconColor} group-hover:scale-110 transition-transform`}
              />
              <span>
                {locNames.length > 0
                  ? locNames.length <= 2
                    ? locNames.join(", ")
                    : `${locNames.length} Locations Managed`
                  : "Assign Locations"}
              </span>
              <Edit2 className="h-3 w-3 ml-0.5 opacity-60 group-hover:opacity-100" />
            </button>
          );
        },
      },
      {
        key: "status",
        header: "Account Status",
        render: (row) => renderStatusBadge(row),
      },
      {
        key: "actions",
        header: "Action controls",
        render: (row) => renderActions(row),
      },
    ];
  }

  // 3. STAFF TAB COLUMNS (Coordinators)
  if (activeCategoryTab === "staff") {
    return [
      {
        key: "name",
        header: "Staff Member",
        render: (row) => (
          <div className="flex items-center gap-2">
            <div>
              <div className="font-bold text-slate-900 dark:text-slate-100 flex items-center gap-1.5">
                <span>{row.name}</span>
                <button
                  type="button"
                  onClick={() => openEditNameModal(row)}
                  className="p-1 rounded-md text-slate-400 hover:text-emerald-600 dark:hover:text-emerald-400 hover:bg-emerald-50 dark:hover:bg-emerald-950/40 transition-colors"
                  title={`Edit name for ${row.name}`}
                >
                  <Edit2 className="h-3 w-3" />
                </button>
              </div>
              <div className="text-xs text-slate-500 dark:text-slate-400 font-mono mt-0.5">
                {row.email}
              </div>
            </div>
          </div>
        ),
      },
      {
        key: "responsibility",
        header: "Responsibility / Role",
        render: (row) => {
          const coordPos = row.coordinator_position;
          const isCoord =
            coordPos || (row.role || "").toLowerCase() === "coordinator";
          return (
            <button
              type="button"
              onClick={() => openEditResponsibilityModal(row)}
              className={`group inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl text-xs font-bold transition-all border shadow-xs text-left ${
                isCoord
                  ? "bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border-blue-200/50 dark:border-blue-800/50 hover:bg-blue-100/80 dark:hover:bg-blue-900/50"
                  : "bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border border-emerald-200/50 dark:border-emerald-800/50 hover:bg-emerald-100/80 dark:hover:bg-emerald-900/50"
              }`}
              title="Click to edit employee responsibility and role"
            >
              {isCoord ? (
                <Users className="h-3.5 w-3.5 text-blue-500 shrink-0 group-hover:scale-110 transition-transform" />
              ) : (
                <Wrench className="h-3.5 w-3.5 text-emerald-500 shrink-0 group-hover:scale-110 transition-transform" />
              )}
              <span>
                {coordPos ||
                  (isCoord ? "Department Coordinator" : "Operational Staff")}
              </span>
              <Edit2 className="h-3 w-3 ml-0.5 opacity-60 group-hover:opacity-100" />
            </button>
          );
        },
      },
      {
        key: "departments",
        header: "Eligible Departments",
        render: (row) => {
          const deptNames = Array.from(
            new Set(row.assigned_department_names || []),
          );

          return (
            <button
              type="button"
              onClick={() => openManageEmployeeModal(row)}
              className="group inline-flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs font-semibold bg-emerald-50/70 dark:bg-emerald-950/30 hover:bg-emerald-100/80 dark:hover:bg-emerald-900/50 transition-all border border-emerald-200/50 dark:border-emerald-800/50 shadow-xs text-left"
              title="Click to edit employee eligible departments"
            >
              <Building className="h-3.5 w-3.5 text-emerald-600 shrink-0 group-hover:scale-110 transition-transform" />
              <span className="font-bold text-emerald-800 dark:text-emerald-200">
                {deptNames.length > 0
                  ? deptNames.length <= 2
                    ? deptNames.join(", ")
                    : `${deptNames.length} Departments`
                  : "Assign Departments"}
              </span>
              <Edit2 className="h-3 w-3 ml-0.5 opacity-60 group-hover:opacity-100 text-emerald-700 dark:text-emerald-300" />
            </button>
          );
        },
      },
      {
        key: "status",
        header: "Account Status",
        render: (row) => renderStatusBadge(row),
      },
      {
        key: "actions",
        header: "Action controls",
        render: (row) => (
          <div className="flex items-center gap-1.5">
            <Button
              variant="subtle"
              size="sm"
              onClick={() => navigate("/admin/employee-assignments")}
              className="!h-8 px-2 text-xs font-bold text-emerald-600 hover:bg-emerald-50 dark:hover:bg-emerald-950/40"
              title="Open Department Coordinators Page"
            >
              <Wrench className="h-3.5 w-3.5 mr-1" />
              <span>Assignments</span>
            </Button>
            {renderActions(row)}
          </div>
        ),
      },
    ];
  }

  // 4. All accounts tab
  return [
    {
      key: "name",
      header: "Name",
      render: (row) => (
        <div className="flex items-center gap-1.5 font-bold text-slate-900 dark:text-slate-100">
          <span>{row.name}</span>
          <button
            type="button"
            onClick={() => openEditNameModal(row)}
            className="p-1 rounded-md text-slate-400 hover:text-emerald-600 dark:hover:text-emerald-400 hover:bg-emerald-50 dark:hover:bg-emerald-950/40 transition-colors"
            title={`Edit name for ${row.name}`}
          >
            <Edit2 className="h-3 w-3" />
          </button>
        </div>
      ),
    },
    { key: "email", header: "Email" },
    {
      key: "role",
      header: "Role",
      render: (row) => {
        return (
          <button
            type="button"
            onClick={() => openEditResponsibilityModal(row)}
            className="group inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-800 dark:text-slate-200 transition-all border border-slate-200/50 dark:border-slate-700/50"
            title="Click to edit role and responsibility"
          >
            <span className="capitalize font-medium">
              {getRoleDisplayName(row.role)}
            </span>
            <Edit2 className="h-3 w-3 opacity-60 group-hover:opacity-100" />
          </button>
        );
      },
    },
    {
      key: "location",
      header: "Location / Dept",
      render: (row) => {
        const uRole = (row.role || "").toLowerCase();

        // 1. App Manager: multi-locations
        if (uRole === "app_manager") {
          let locNames = row.assigned_location_names || [];
          if (!locNames.length && (row.assigned_locations || []).length > 0) {
            locNames = row.assigned_locations.map((lid) => {
              const l = (data?.locations || []).find(
                (loc) => loc.location_id === lid,
              );
              return l ? l.name : lid;
            });
          }
          if (!locNames.length) {
            locNames = (data?.locations || [])
              .filter((loc) => loc.app_manager_id === row.user_id)
              .map((loc) => loc.name);
          }
          return (
            <button
              type="button"
              onClick={() => openManageLocationsModal(row)}
              className="group inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold bg-sky-50 dark:bg-sky-950/40 text-sky-800 dark:text-indigo-300 hover:bg-indigo-100 dark:hover:bg-indigo-900/60 transition-all border border-indigo-200/50 dark:border-indigo-800/50 shadow-sm text-left"
              title="Click to view or edit managed locations"
            >
              <MapPin className="h-3.5 w-3.5 text-sky-600 shrink-0 group-hover:scale-110 transition-transform" />
              <span>
                {locNames.length > 0
                  ? locNames.length <= 2
                    ? locNames.join(", ")
                    : `${locNames.length} Locations Managed`
                  : "Assign Locations"}
              </span>
              <Edit2 className="h-3 w-3 ml-0.5 opacity-60 group-hover:opacity-100" />
            </button>
          );
        }

        // 2. Warden / Location In-Charge: multi-locations or single
        if (uRole === "location_in_charge" || uRole === "warden") {
          let locNames = row.assigned_location_names || [];
          if (!locNames.length && (row.assigned_locations || []).length > 0) {
            locNames = row.assigned_locations.map((lid) => {
              const l = (data?.locations || []).find(
                (loc) => loc.location_id === lid,
              );
              return l ? l.name : lid;
            });
          }
          if (!locNames.length) {
            locNames = (data?.locations || [])
              .filter((loc) => loc.in_charge_id === row.user_id)
              .map((loc) => loc.name);
          }
          return (
            <button
              type="button"
              onClick={() => openManageLocationsModal(row)}
              className="group inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 hover:bg-amber-100 dark:hover:bg-amber-900/60 transition-all border border-amber-200/50 dark:border-amber-800/50 shadow-sm text-left"
              title="Click to view or edit assigned locations"
            >
              <MapPin className="h-3.5 w-3.5 text-amber-500 shrink-0 group-hover:scale-110 transition-transform" />
              <span>
                {locNames.length > 0
                  ? locNames.length <= 2
                    ? locNames.join(", ")
                    : `${locNames.length} Locations Assigned`
                  : "Assign Locations"}
              </span>
              <Edit2 className="h-3 w-3 ml-0.5 opacity-60 group-hover:opacity-100" />
            </button>
          );
        }

        // 3. Coordinator: Multi-department staff
        if (uRole === "employee") {
          const coordPos = row.coordinator_position;
          const membershipsCnt = row.work_memberships_count;
          const deptNames = row.assigned_department_names || [];
          return (
            <button
              type="button"
              onClick={() => openManageEmployeeModal(row)}
              className="group inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 hover:bg-emerald-100 dark:hover:bg-emerald-900/60 transition-all border border-emerald-200/50 dark:border-emerald-800/50 shadow-sm text-left"
              title="Click to view employee eligible departments"
            >
              <Building className="h-3.5 w-3.5 text-emerald-500 shrink-0 group-hover:scale-110 transition-transform" />
              <span>
                {coordPos
                  ? coordPos
                  : deptNames.length > 0
                    ? deptNames.length <= 2
                      ? deptNames.join(", ")
                      : `${deptNames.length} Departments`
                    : membershipsCnt && membershipsCnt > 0
                      ? `${membershipsCnt} Departments`
                      : "Assign Departments"}
              </span>
              <Edit2 className="h-3 w-3 ml-0.5 opacity-60 group-hover:opacity-100" />
            </button>
          );
        }

        // 4. Coordinator: assigned departments
        if (uRole === "coordinator") {
          const deptNames = row.assigned_department_names || [];
          if (deptNames.length > 0) {
            return (
              <span
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300"
                title={deptNames.join(", ")}
              >
                <Building className="h-3.5 w-3.5 text-blue-500 shrink-0" />
                {deptNames.length <= 2
                  ? deptNames.join(", ")
                  : `${deptNames.length} Departments`}
              </span>
            );
          }
          const deptObj = (data?.departments || []).find(
            (d) => d.department_id === row.department_id,
          );
          const deptName = row.department_name || deptObj?.name || "";
          if (deptName) {
            return (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300">
                <Building className="h-3.5 w-3.5 text-blue-500 shrink-0" />
                {deptName}
              </span>
            );
          }
          return (
            <span className="text-slate-400 text-xs font-semibold">
              Unassigned
            </span>
          );
        }

        // 5. Administrator: Institution-wide
        if (uRole === "administrator") {
          return (
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold bg-purple-50 dark:bg-purple-950/40 text-purple-700 dark:text-purple-300">
              <Shield className="h-3.5 w-3.5 text-purple-500 shrink-0" />
              Institution-wide
            </span>
          );
        }

        // 6. Super Admin: Platform-wide
        if (uRole === "super_admin") {
          return (
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-300">
              <ShieldAlert className="h-3.5 w-3.5 text-red-500 shrink-0" />
              Platform-wide
            </span>
          );
        }

        // 7. Student / Resident
        const locObj = (data?.locations || []).find(
          (l) => l.location_id === row.location_id,
        );
        const locName =
          row.location_name || locObj?.name || row.hostel || row.block || "";

        const canEditLoc =
          currentUser?.role === ROLES.ADMINISTRATOR ||
          currentUser?.role === ROLES.APP_MANAGER ||
          currentUser?.role === ROLES.LOCATION_IN_CHARGE;

        return (
          <div className="flex items-center gap-1.5">
            {locName ? (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                <MapPin className="h-3.5 w-3.5 text-primary shrink-0" />
                {locName}
              </span>
            ) : (
              <span className="text-slate-400 text-xs font-semibold">
                Unassigned
              </span>
            )}
            {canEditLoc && (
              <button
                type="button"
                onClick={() => {
                  setEditLocationUser(row);
                  setSelectedLocationId(row.location_id || "");
                }}
                className="text-slate-400 hover:text-primary p-1 rounded hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                title="Edit Student Resident Location"
              >
                <Edit2 className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
        );
      },
    },
    {
      key: "active",
      header: "Status",
      render: (row) => renderStatusBadge(row),
    },
    {
      key: "actions",
      header: "Action controls",
      render: (row) => renderActions(row),
    },
  ];
}
