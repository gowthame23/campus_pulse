import { Archive, Edit2, RefreshCw, Shield, Trash2 } from "lucide-react";
import Button from "../Button.jsx";
import Select from "../Select.jsx";
import { locationService } from "../../services/locationService.js";

export function getLocationColumns({
  data,
  assignAppManager,
  assignInCharge,
  startEdit,
  archiveLocation,
  startDelete,
  setMessage,
  setError,
  reload,
}) {
  return [
    {
      header: "Location Name",
      accessor: "name",
      render: (row) => (
        <div>
          <span className="font-bold text-slate-900 dark:text-slate-100 text-xs">
            {row.name}
          </span>
          {row.archived && (
            <span className="ml-2 px-1.5 py-0.5 text-[10px] font-bold rounded bg-amber-100 dark:bg-amber-900/40 text-amber-700 dark:text-amber-300">
              Archived
            </span>
          )}
        </div>
      ),
    },
    {
      header: "Submission Policy",
      accessor: "complaint_submission_policy",
      render: (row) => {
        const policy =
          row.complaint_submission_policy ||
          row.public_complaint_access ||
          ((row.location_type || "").toLowerCase().includes("hostel")
            ? "location_only"
            : "everyone");
        const isLocOnly = policy === "location_only";
        return isLocOnly ? (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 border border-amber-200 dark:border-amber-800">
            Location Only
          </span>
        ) : (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800">
            Everyone
          </span>
        );
      },
    },
    {
      header: "Operating Departments",
      accessor: "departments",
      render: (row) => {
        const depts = row.departments || [];
        if (depts.length === 0) {
          return (
            <span className="text-[11px] text-slate-400 italic">
              None assigned
            </span>
          );
        }
        return (
          <div className="flex flex-wrap gap-1 max-w-[220px]">
            {depts.slice(0, 3).map((d) => (
              <span
                key={d.department_id}
                className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-semibold bg-indigo-50 dark:bg-indigo-950/40 text-indigo-700 dark:text-indigo-300 border border-indigo-100 dark:border-indigo-900/50"
              >
                {d.name}
              </span>
            ))}
            {depts.length > 3 && (
              <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-bold bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400">
                +{depts.length - 3} more
              </span>
            )}
          </div>
        );
      },
    },
    {
      header: "App Manager",
      accessor: "app_manager_id",
      render: (row) => {
        const isOther =
          row.location_id === "LOC_OTHER" ||
          (row.name || "").toLowerCase().includes("other");
        if (isOther) {
          return (
            <div className="py-1">
              <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md text-[11px] font-bold bg-purple-50 dark:bg-purple-950/40 text-purple-700 dark:text-purple-300 border border-purple-200 dark:border-purple-800">
                <Shield className="h-3 w-3" /> Admin Triage
              </span>
              <p className="text-[10px] text-slate-400 mt-0.5">
                Automated to Admin
              </p>
            </div>
          );
        }
        return (
          <Select
            value={row.app_manager_id || ""}
            onChange={(e) => assignAppManager(row.location_id, e.target.value)}
            className="!py-1 !px-2 !text-xs font-semibold"
          >
            <option value="">Unassigned</option>
            {(data?.appManagers || []).map((u) => (
              <option key={u.user_id} value={u.user_id}>
                {u.name} ({u.email})
              </option>
            ))}
          </Select>
        );
      },
    },
    {
      header: "In-Charge Warden",
      accessor: "in_charge_id",
      render: (row) => {
        const isOther =
          row.location_id === "LOC_OTHER" ||
          (row.name || "").toLowerCase().includes("other");
        if (isOther) {
          return (
            <span className="text-xs text-slate-400 italic">Admin Managed</span>
          );
        }
        return (
          <Select
            value={row.in_charge_id || ""}
            onChange={(e) => assignInCharge(row.location_id, e.target.value)}
            className="!py-1 !px-2 !text-xs font-semibold"
          >
            <option value="">Unassigned</option>
            {(data?.inCharges || []).map((u) => (
              <option key={u.user_id} value={u.user_id}>
                {u.name} ({u.email})
              </option>
            ))}
          </Select>
        );
      },
    },
    {
      header: "Actions",
      accessor: "location_id",
      render: (row) => {
        const isOther =
          row.location_id === "LOC_OTHER" ||
          (row.name || "").toLowerCase().includes("other");
        if (isOther) {
          return (
            <div className="flex items-center gap-1.5">
              <Button
                variant="subtle"
                size="sm"
                onClick={() => startEdit(row)}
                className="!p-1.5 text-primary hover:text-primary/80"
                title="Edit Operating Departments"
              >
                <Edit2 className="h-4 w-4" />
              </Button>
              <span className="text-[11px] text-slate-400 italic">
                System Protected
              </span>
            </div>
          );
        }
        return (
          <div className="flex items-center gap-1.5">
            {row.archived ? (
              <Button
                variant="subtle"
                size="sm"
                onClick={async () => {
                  try {
                    await locationService.update(row.location_id, {
                      archived: false,
                    });
                    setMessage(`Location "${row.name}" restored successfully.`);
                    reload();
                  } catch (err) {
                    setError(
                      err?.response?.data?.detail ||
                        "Unable to restore location.",
                    );
                  }
                }}
                className="!p-1.5 text-emerald-600 hover:text-emerald-700"
                title="Restore"
              >
                <RefreshCw className="h-4 w-4" />
              </Button>
            ) : (
              <>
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
                  onClick={() => archiveLocation(row.location_id)}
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
        );
      },
    },
  ];
}
