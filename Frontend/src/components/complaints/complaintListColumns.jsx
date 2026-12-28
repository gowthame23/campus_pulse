import { Link } from "react-router-dom";
import { ArrowRight, Building, Eye, MapPin, Trash2, User } from "lucide-react";
import Badge from "../Badge.jsx";
import { getStudentStageText } from "../../pages/student/StudentDashboard.jsx";
import { formatDate } from "../../utils/dateFormatter.js";
import { getSlaTone, getStatusTone } from "../../utils/statusColor.js";

export function getComplaintListColumns({
  locations,
  departments,
  user,
  setComplaintToDelete,
}) {
  return [
    {
      key: "complaint_id",
      header: "ID",
      render: (row) => (
        <Link
          className="font-semibold text-primary hover:underline flex items-center gap-1"
          to={`/complaints/${row.complaint_id}`}
        >
          {row.complaint_id}
          <ArrowRight className="h-3.5 w-3.5 shrink-0 text-primary" />
        </Link>
      ),
    },
    {
      key: "location",
      header: "Location",
      render: (row) => {
        const matched = locations.find(
          (l) =>
            l.location_id === row.location_id || l.name === row.location_id,
        );
        const locName = matched ? matched.name : row.location_id;
        return locName ? (
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-700 dark:text-slate-300">
            <MapPin className="h-3.5 w-3.5 text-primary shrink-0" />
            {locName}
          </span>
        ) : (
          "-"
        );
      },
    },
    {
      key: "department",
      header: "Department",
      render: (row) => {
        const matched = departments.find(
          (d) =>
            d.department_id === row.department_id ||
            d.name === row.department_id,
        );
        const deptName =
          row.department_name || (matched ? matched.name : row.department_id);
        return deptName ? (
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-700 dark:text-slate-300">
            <Building className="h-3.5 w-3.5 text-primary shrink-0" />
            {deptName}
          </span>
        ) : (
          "-"
        );
      },
    },
    { key: "complaint_type", header: "Type / Category" },
    {
      key: "status",
      header: "Status & Stage",
      render: (row) => (
        <div className="flex flex-col gap-1 items-start">
          <Badge tone={getStatusTone(row.status)}>{row.status}</Badge>
          <span className="text-[11px] text-slate-500 dark:text-slate-400 font-medium leading-tight">
            {getStudentStageText(row)}
          </span>
        </div>
      ),
    },
    {
      key: "assigned_to",
      header: "Assigned To",
      render: (row) => {
        const empName = row.assigned_employee_name || row.assigned_to_name;
        const isUnassigned =
          !empName || empName === "Awaiting assignment" || !row.assigned_to;
        return isUnassigned ? (
          <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-amber-700 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/40 border border-amber-200/80 dark:border-amber-800/60 px-2 py-0.5 rounded-md">
            Awaiting assignment
          </span>
        ) : (
          <div className="flex flex-col gap-0.5">
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-800 dark:text-slate-200">
              <User className="h-3 w-3 text-primary shrink-0" />
              {empName}
            </span>
            {row.team_name && (
              <span className="text-[10px] text-slate-500 dark:text-slate-400 pl-4 truncate max-w-[120px]">
                {row.team_name}
              </span>
            )}
          </div>
        );
      },
    },
    {
      key: "sla_status",
      header: "SLA Status",
      render: (row) =>
        row.sla_status ? (
          <Badge tone={getSlaTone(row.sla_status)}>{row.sla_status}</Badge>
        ) : (
          "-"
        ),
    },
    {
      key: "created_at",
      header: "Date Filed",
      render: (row) => formatDate(row.created_at),
    },
    {
      key: "actions",
      header: "Actions",
      render: (row) => {
        const userRole = (user?.role || "").toLowerCase();
        const isOwner =
          user &&
          (user.user_id === row.created_by ||
            user.id === row.created_by ||
            user.email === row.created_by);
        const canDirectDelete = ["administrator", "app_manager"].includes(
          userRole,
        );
        const canStudentDelete = userRole === "student" && isOwner;

        return (
          <div className="flex items-center gap-1.5">
            <Link
              to={`/complaints/${row.complaint_id}`}
              className="p-1.5 text-slate-500 hover:text-primary hover:bg-slate-100 dark:hover:bg-slate-800 rounded-lg transition-colors"
              title="View Details"
            >
              <Eye className="h-4 w-4" />
            </Link>

            {canDirectDelete && (
              <button
                type="button"
                onClick={() => setComplaintToDelete(row)}
                className="p-1.5 text-rose-600 hover:text-rose-700 hover:bg-rose-50 dark:hover:bg-rose-950/30 rounded-lg transition-colors cursor-pointer"
                title="Delete Complaint"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            )}

            {!canDirectDelete &&
              canStudentDelete &&
              row.status === "Submitted" && (
                <button
                  type="button"
                  onClick={() => setComplaintToDelete(row)}
                  className="p-1.5 text-rose-600 hover:text-rose-700 hover:bg-rose-50 dark:hover:bg-rose-950/30 rounded-lg transition-colors cursor-pointer"
                  title="Delete Complaint"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              )}
          </div>
        );
      },
    },
  ];
}
