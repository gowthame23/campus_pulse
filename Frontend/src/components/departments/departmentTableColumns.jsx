import {
  Archive,
  Clock,
  Edit2,
  MessageSquare,
  RefreshCw,
  Shield,
  Trash2,
  UserCheck,
  Users,
} from "lucide-react";
import Button from "../Button.jsx";
import { renderPriorityBadge } from "./departmentPriorityBadge.jsx";

export function createDepartmentTableColumns({
  data,
  categoryPriorityEnabled,
  navigate,
  openEditCategoriesModal,
  openAssignCoordsModal,
  openWorkforceModal,
  openTimingsModal,
  startEdit,
  archiveDepartment,
  restoreDepartment,
  startDelete,
}) {
  // Cell renderers used by both tables (mapping grid and full table).
  const renderComplaintTypes = (row) => {
    const types = row.complaint_types || [];
    return (
      <div className="py-1 space-y-1.5 min-w-[170px] max-w-[260px]">
        {types.length === 0 ? (
          <span className="text-xs text-slate-400 italic">
            None configured
          </span>
        ) : (
          <div className="flex flex-col gap-1 max-h-36 overflow-y-auto pr-1">
            {types.map((cat, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() =>
                  navigate(
                    `/complaints?category=${encodeURIComponent(cat)}&department_id=${encodeURIComponent(row.department_id)}`,
                  )
                }
                className="inline-flex items-center justify-between gap-1.5 px-2.5 py-1 rounded-md text-[11px] font-semibold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 border border-slate-200/90 dark:border-slate-700/60 hover:bg-primary/10 hover:border-primary/40 hover:text-primary transition-all text-left group cursor-pointer shadow-2xs"
                title={`View complaints for category: ${cat}`}
              >
                <div className="flex items-center gap-1.5 min-w-0">
                  <span className="truncate">{cat}</span>
                  {categoryPriorityEnabled &&
                    renderPriorityBadge(
                      row.category_priorities?.[cat] || "Medium",
                    )}
                </div>
                <span className="text-[10px] text-slate-400 group-hover:text-primary shrink-0 opacity-70 group-hover:translate-x-0.5 transition-transform">
                  &rarr;
                </span>
              </button>
            ))}
          </div>
        )}
        <button
          type="button"
          onClick={() => openEditCategoriesModal(row)}
          className="inline-flex items-center gap-1 text-[11px] font-semibold text-primary hover:text-primary/80 transition-colors pt-0.5 cursor-pointer"
          title="Edit covered categories"
        >
          <Edit2 className="h-3 w-3" />
          <span>Edit Categories</span>
        </button>
      </div>
    );
  };

  // labelWidth: width class of the "Coord 1/2" labels (differs per table).
  const renderCoordinators = (row, labelWidth) => {
    const isOther =
      row.department_id === "DEPT_OTHER_GENERAL" ||
      row.department_id === "DEPT_OTHER" ||
      (row.name || "").toLowerCase().includes("other");

    if (isOther) {
      return (
        <div className="py-1">
          <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md text-[11px] font-bold bg-sky-50 dark:bg-sky-950/40 text-sky-800 dark:text-sky-300 border border-sky-200 dark:border-sky-800">
            <Shield className="h-3 w-3" /> Admin Triage
          </span>
          <p className="text-[10px] text-slate-400 mt-0.5">
            Automated to Admin
          </p>
        </div>
      );
    }

    const u1 = (data?.coordinators || []).find(
      (u) => u.user_id === row.coordinator_id,
    );
    const u2 = (data?.coordinators || []).find(
      (u) => u.user_id === row.coordinator_2_id,
    );
    const name1 =
      u1?.name || (row.coordinator_id ? row.coordinator_id : null);
    const name2 =
      u2?.name || (row.coordinator_2_id ? row.coordinator_2_id : null);
    const hasCoordinators = !!(name1 || name2);

    return (
      <div className="space-y-1.5 text-xs py-1 min-w-[170px]">
        <div className="flex items-center gap-1.5">
          <span className={`font-semibold text-slate-500 ${labelWidth} shrink-0`}>
            Coord 1:
          </span>
          {name1 ? (
            <button
              type="button"
              onClick={() =>
                navigate(
                  `/chat?userId=${encodeURIComponent(row.coordinator_id)}&name=${encodeURIComponent(name1)}`,
                )
              }
              className="group inline-flex items-center gap-1 font-semibold text-slate-900 dark:text-slate-100 hover:text-primary transition-colors text-left truncate"
              title={`Open 1-on-1 chat with ${name1}`}
            >
              <span className="group-hover:underline underline-offset-2 truncate">
                {name1}
              </span>
              <MessageSquare className="h-3 w-3 text-slate-400 group-hover:text-primary shrink-0 opacity-60 group-hover:opacity-100 transition-opacity" />
            </button>
          ) : (
            <button
              type="button"
              onClick={() => openAssignCoordsModal(row)}
              className="text-rose-500 italic hover:underline cursor-pointer inline-flex items-center gap-1"
              title="Click to assign Coordinator 1"
            >
              <span>Unassigned</span>
            </button>
          )}
        </div>
        <div className="flex items-center gap-1.5">
          <span className={`font-semibold text-slate-500 ${labelWidth} shrink-0`}>
            Coord 2:
          </span>
          {name2 ? (
            <button
              type="button"
              onClick={() =>
                navigate(
                  `/chat?userId=${encodeURIComponent(row.coordinator_2_id)}&name=${encodeURIComponent(name2)}`,
                )
              }
              className="group inline-flex items-center gap-1 font-medium text-slate-700 dark:text-slate-300 hover:text-primary transition-colors text-left truncate"
              title={`Open 1-on-1 chat with ${name2}`}
            >
              <span className="group-hover:underline underline-offset-2 truncate">
                {name2}
              </span>
              <MessageSquare className="h-3 w-3 text-slate-400 group-hover:text-primary shrink-0 opacity-60 group-hover:opacity-100 transition-opacity" />
            </button>
          ) : (
            <button
              type="button"
              onClick={() => openAssignCoordsModal(row)}
              className="text-amber-500 italic hover:underline cursor-pointer inline-flex items-center gap-1"
              title="Click to assign Coordinator 2"
            >
              <span>Unassigned</span>
            </button>
          )}
        </div>
        <button
          type="button"
          onClick={() => openAssignCoordsModal(row)}
          className="inline-flex items-center gap-1 text-[11px] font-semibold text-primary hover:text-primary/80 transition-colors pt-0.5 cursor-pointer"
          title="Assign or change department coordinators"
        >
          <UserCheck className="h-3.5 w-3.5" />
          <span>
            {hasCoordinators
              ? "Change Coordinators"
              : "Assign Coordinators"}
          </span>
        </button>
      </div>
    );
  };

  const mappingGridColumns = [
    {
      key: "name",
      header: "Department",
      render: (row) => (
        <div>
          <div className="font-bold text-xs text-slate-900 dark:text-slate-100">
            {row.name}
          </div>
          {row.description && row.description !== "Campus-wide department" ? (
            <div
              className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5 line-clamp-1"
              title={row.description}
            >
              {row.description}
            </div>
          ) : null}
        </div>
      ),
    },
    {
      key: "complaint_types",
      header: "Covered Categories",
      render: renderComplaintTypes,
    },
    {
      key: "coordinators",
      header: "Department Coordinators (1 & 2)",
      render: (row) => renderCoordinators(row, "w-16"),
    },
    {
      key: "eligible_workforce",
      header: "Eligible Staff",
      render: (row) => {
        const isOther =
          row.department_id === "DEPT_OTHER_GENERAL" ||
          row.department_id === "DEPT_OTHER" ||
          (row.name || "").toLowerCase().includes("other");
        if (isOther) {
          return (
            <span className="text-xs text-slate-400 italic">Admin Managed</span>
          );
        }
        return (
          <button
            type="button"
            onClick={() => openWorkforceModal(row)}
            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800 hover:bg-blue-100 transition-colors cursor-pointer"
            title="Click to view eligible employees"
          >
            <Users className="h-3.5 w-3.5" />
            <span>{row.eligible_employee_count || 0} Staff</span>
          </button>
        );
      },
    },
    {
      key: "active_complaints",
      header: "Active Complaints",
      render: (row) => (
        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-semibold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
          {row.active_complaints_count || 0}
        </span>
      ),
    },
    {
      key: "sla_days",
      header: "SLA Limit",
      render: (row) => {
        const isOther =
          row.department_id === "DEPT_OTHER_GENERAL" ||
          row.department_id === "DEPT_OTHER" ||
          (row.name || "").toLowerCase().includes("other");
        return isOther ? (
          <span className="text-xs text-slate-400 italic">No SLA (Triage)</span>
        ) : (
          `${row.sla_days} days`
        );
      },
    },
    {
      key: "actions",
      header: "Actions",
      render: (row) => {
        const isOther =
          row.department_id === "DEPT_OTHER_GENERAL" ||
          row.department_id === "DEPT_OTHER" ||
          (row.name || "").toLowerCase().includes("other");
        if (isOther) {
          return (
            <div className="flex items-center gap-1.5">
              <Button
                variant="subtle"
                size="sm"
                onClick={() => openEditCategoriesModal(row)}
                className="!p-1.5 text-primary hover:text-primary/80"
                title="Edit Categories"
              >
                <Edit2 className="h-3.5 w-3.5" />
              </Button>
            </div>
          );
        }
        return (
          <div className="flex items-center gap-1.5">
            {row.archived ? (
              <Button
                variant="subtle"
                size="sm"
                onClick={() => restoreDepartment(row.department_id)}
                className="!p-1.5"
                title="Restore Department"
              >
                <RefreshCw className="h-3.5 w-3.5 text-emerald-600" />
              </Button>
            ) : (
              <>
                <Button
                  variant="subtle"
                  size="sm"
                  onClick={() => openAssignCoordsModal(row)}
                  className="!p-1.5 text-blue-600 hover:text-blue-700 dark:text-blue-400"
                  title="Manage Department Coordinators (Coord 1 & 2)"
                >
                  <UserCheck className="h-3.5 w-3.5" />
                </Button>
                <Button
                  variant="subtle"
                  size="sm"
                  onClick={() => openWorkforceModal(row)}
                  className="!p-1.5 text-sky-600 hover:text-sky-700 dark:text-sky-400"
                  title="View Eligible Workforce"
                >
                  <Users className="h-3.5 w-3.5" />
                </Button>
                <Button
                  variant="subtle"
                  size="sm"
                  onClick={() => openTimingsModal(row)}
                  className="!p-1.5 text-amber-600 hover:text-amber-700 dark:text-amber-400"
                  title="Configure Department Timings & SLA"
                >
                  <Clock className="h-3.5 w-3.5" />
                </Button>
                <Button
                  variant="subtle"
                  size="sm"
                  onClick={() => startEdit(row)}
                  className="!p-1.5"
                  title="Edit Department"
                >
                  <Edit2 className="h-3.5 w-3.5 text-slate-500" />
                </Button>
                <Button
                  variant="subtle"
                  size="sm"
                  onClick={() => archiveDepartment(row.department_id)}
                  className="!p-1.5"
                  title="Archive Department"
                >
                  <Archive className="h-3.5 w-3.5 text-amber-500" />
                </Button>
                <Button
                  variant="subtle"
                  size="sm"
                  onClick={() => startDelete(row)}
                  className="!p-1.5 hover:text-red-600"
                  title="Delete Department"
                >
                  <Trash2 className="h-3.5 w-3.5 text-rose-500" />
                </Button>
              </>
            )}
          </div>
        );
      },
    },
  ];

  const columns = [
    {
      key: "name",
      header: "Department",
      render: (row) => (
        <div>
          <div className="font-bold text-xs text-slate-900 dark:text-slate-100">
            {row.name}
          </div>
          {row.description && (
            <div
              className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5 line-clamp-1"
              title={row.description}
            >
              {row.description}
            </div>
          )}
        </div>
      ),
    },
    {
      key: "sla_days",
      header: "SLA Limit",
      render: (row) => `${row.sla_days} days`,
    },
    {
      key: "complaint_types",
      header: "Complaint Categories",
      render: renderComplaintTypes,
    },
    {
      key: "coordinators",
      header: "Coordinators (1 & 2)",
      render: (row) => renderCoordinators(row, "w-14"),
    },
    {
      key: "eligible_workforce",
      header: "Eligible Staff",
      render: (row) => (
        <button
          type="button"
          onClick={() => openWorkforceModal(row)}
          className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-lg text-xs font-semibold bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800 hover:bg-blue-100 transition-colors cursor-pointer"
          title="Click to view eligible employees"
        >
          <Users className="h-3 w-3" />
          <span>{row.eligible_employee_count || 0} Staff</span>
        </button>
      ),
    },
    {
      key: "active_complaints",
      header: "Active",
      render: (row) => (
        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-lg text-xs font-semibold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
          {row.active_complaints_count || 0}
        </span>
      ),
    },
    {
      key: "actions",
      header: "Actions",
      render: (row) => (
        <div className="flex items-center gap-1.5">
          {row.archived ? (
            <Button
              variant="subtle"
              size="sm"
              onClick={() => restoreDepartment(row.department_id)}
              className="!p-1.5"
              title="Restore"
            >
              <RefreshCw className="h-4 w-4 text-slate-500" />
            </Button>
          ) : (
            <>
              <Button
                variant="subtle"
                size="sm"
                onClick={() => openAssignCoordsModal(row)}
                className="!p-1.5 text-blue-600 hover:text-blue-700 dark:text-blue-400"
                title="Manage Department Coordinators (Coord 1 & 2)"
              >
                <UserCheck className="h-4 w-4" />
              </Button>
              <Button
                variant="subtle"
                size="sm"
                onClick={() => openWorkforceModal(row)}
                className="!p-1.5 text-sky-600 hover:text-sky-700 dark:text-sky-400"
                title="View Eligible Workforce"
              >
                <Users className="h-4 w-4" />
              </Button>
              <Button
                variant="subtle"
                size="sm"
                onClick={() => openTimingsModal(row)}
                className="!p-1.5 text-amber-600 hover:text-amber-700 dark:text-amber-400"
                title="Configure Department Timings & SLA"
              >
                <Clock className="h-4 w-4" />
              </Button>
              <Button
                variant="subtle"
                size="sm"
                onClick={() => startEdit(row)}
                className="!p-1.5"
                title="Edit"
              >
                <Edit2 className="h-4 w-4 text-slate-500" />
              </Button>

              <Button
                variant="subtle"
                size="sm"
                onClick={() => archiveDepartment(row.department_id)}
                className="!p-1.5"
                title="Archive"
              >
                <Archive className="h-4 w-4 text-slate-500" />
              </Button>
              <Button
                variant="subtle"
                size="sm"
                onClick={() => startDelete(row)}
                className="!p-1.5 hover:!bg-red-50 text-red-500"
                title="Delete"
              >
                <Trash2 className="h-4 w-4" />
              </Button>
            </>
          )}
        </div>
      ),
    },
  ];

  return { mappingGridColumns, columns };
}
