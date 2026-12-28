import {
  Archive,
  Download,
  FileSpreadsheet,
  RotateCcw,
  Search,
  Upload,
  Wrench,
  X,
} from "lucide-react";
import Button from "../Button.jsx";
import { ROLES } from "../../utils/constants.js";

export default function UserFilterToolbar({
  currentUser,
  data,
  navigate,
  activeCategoryTab,
  query,
  setQuery,
  yearFilter,
  setYearFilter,
  locationFilter,
  setLocationFilter,
  statusFilter,
  setStatusFilter,
  roleFilter,
  setRoleFilter,
  deptFilter,
  setDeptFilter,
  activeRoleTab,
  setActiveRoleTab,
  roleTabs,
  getRoleCount,
  setShowStaffImportModal,
  handleClearFilters,
  handleExportUsers,
  loadRecycleBin,
  setShowRecycleBin,
}) {
  return (
    <div className="flex flex-wrap items-center gap-2.5 my-2">
      {/* Search Box */}
      <div className="relative flex-1 min-w-[200px]">
        <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={
            activeCategoryTab === "students"
              ? "Search students by name, email, roll number, hostel..."
              : activeCategoryTab === "supervisors"
                ? "Search managers and wardens by name, email, location..."
                : activeCategoryTab === "staff"
                  ? "Search employees and coordinators by name, department..."
                  : "Search all users by name, email, role, location..."
          }
          className="h-10 w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 pl-10 pr-9 text-xs font-medium text-slate-800 dark:text-slate-100 placeholder:text-slate-400 outline-none focus:border-primary transition-colors"
        />
        {query && (
          <button
            type="button"
            onClick={() => setQuery("")}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 text-xs font-bold"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      {/* 1. STUDENTS FILTERS */}
      {activeCategoryTab === "students" && (
        <>
          <select
            value={yearFilter}
            onChange={(e) => setYearFilter(e.target.value)}
            className="h-10 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary shrink-0"
          >
            <option value="">All Years</option>
            <option value="1">Year 1</option>
            <option value="2">Year 2</option>
            <option value="3">Year 3</option>
            <option value="4">Year 4</option>
            <option value="5">Year 5</option>
          </select>

          <select
            value={locationFilter}
            onChange={(e) => setLocationFilter(e.target.value)}
            className="h-10 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary shrink-0"
          >
            <option value="">All Hostels / Locations</option>
            {(data?.locations || []).map((loc) => (
              <option key={loc.location_id} value={loc.location_id}>
                {loc.name}
              </option>
            ))}
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="h-10 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary shrink-0"
          >
            <option value="">All Lifecycle Statuses</option>
            <option value="active">Active Only</option>
            <option value="graduated">Graduated</option>
            <option value="left_college">Left College</option>
            <option value="transferred">Transferred</option>
            <option value="disabled">Disabled / Inactive</option>
          </select>
        </>
      )}

      {/* 2. SUPERVISORS FILTERS */}
      {activeCategoryTab === "supervisors" && (
        <>
          <select
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
            className="h-10 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary shrink-0"
          >
            <option value="">All Supervisors</option>
            <option value={ROLES.APP_MANAGER}>App Managers</option>
            <option value={ROLES.LOCATION_IN_CHARGE}>Wardens</option>
          </select>

          <select
            value={locationFilter}
            onChange={(e) => setLocationFilter(e.target.value)}
            className="h-10 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary shrink-0"
          >
            <option value="">All Supervised Locations</option>
            {(data?.locations || []).map((loc) => (
              <option key={loc.location_id} value={loc.location_id}>
                {loc.name}
              </option>
            ))}
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="h-10 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary shrink-0"
          >
            <option value="">All Statuses</option>
            <option value="active">Active Only</option>
            <option value="disabled">Disabled / Inactive</option>
          </select>
        </>
      )}

      {/* 3. STAFF FILTERS */}
      {activeCategoryTab === "staff" && (
        <>
          <select
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
            className="h-10 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary shrink-0"
          >
            <option value="">All Staff & Responsibilities</option>
            <option value="coordinator">
              Department Coordinators (Coord 1 / Coord 2)
            </option>
            <option value="employee_only">Operational Field Staff</option>
          </select>

          <select
            value={deptFilter}
            onChange={(e) => setDeptFilter(e.target.value)}
            className="h-10 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary shrink-0"
          >
            <option value="">All Departments</option>
            {(data?.departments || []).map((d) => (
              <option key={d.department_id} value={d.department_id}>
                {d.name}
              </option>
            ))}
          </select>

          <select
            value={locationFilter}
            onChange={(e) => setLocationFilter(e.target.value)}
            className="h-10 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary shrink-0"
          >
            <option value="">All Work Locations</option>
            {(data?.locations || []).map((loc) => (
              <option key={loc.location_id} value={loc.location_id}>
                {loc.name}
              </option>
            ))}
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="h-10 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary shrink-0"
          >
            <option value="">All Statuses</option>
            <option value="active">Active Only</option>
            <option value="disabled">Disabled / Inactive</option>
          </select>

          <Button
            variant="subtle"
            size="sm"
            onClick={() => navigate("/admin/employee-assignments")}
            className="h-10 text-xs font-bold text-emerald-600 dark:text-emerald-400 flex items-center gap-1 shrink-0"
            title="Open Department Coordinators Matrix"
          >
            <Wrench className="h-3.5 w-3.5" /> Department Assignments
          </Button>

          <Button
            variant="subtle"
            size="sm"
            onClick={() => setShowStaffImportModal(true)}
            className="h-10 text-xs font-bold text-sky-600 dark:text-indigo-400 flex items-center gap-1 shrink-0"
            title="Bulk Import Staff"
          >
            <Upload className="h-3.5 w-3.5" /> Import Staff
          </Button>
        </>
      )}

      {/* 4. ALL ACCOUNTS FILTERS */}
      {activeCategoryTab === "all" && (
        <>
          <select
            value={activeRoleTab}
            onChange={(e) => setActiveRoleTab(e.target.value)}
            className="h-10 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary shrink-0"
          >
            {roleTabs.map((tab) => {
              const count = getRoleCount(tab.id);
              return (
                <option key={tab.id} value={tab.id}>
                  {tab.label} ({count})
                </option>
              );
            })}
          </select>

          <select
            value={deptFilter}
            onChange={(e) => setDeptFilter(e.target.value)}
            className="h-10 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary shrink-0"
          >
            <option value="">All Departments</option>
            {(data?.departments || []).map((d) => (
              <option key={d.department_id} value={d.department_id}>
                {d.name}
              </option>
            ))}
          </select>

          <select
            value={locationFilter}
            onChange={(e) => setLocationFilter(e.target.value)}
            className="h-10 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary shrink-0"
          >
            <option value="">All Locations</option>
            {(data?.locations || []).map((loc) => (
              <option key={loc.location_id} value={loc.location_id}>
                {loc.name}
              </option>
            ))}
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="h-10 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary shrink-0"
          >
            <option value="">All Statuses</option>
            <option value="active">Active Only</option>
            <option value="disabled">Disabled / Inactive</option>
          </select>
        </>
      )}

      {/* Clear Filters Button */}
      {(query ||
        statusFilter ||
        roleFilter ||
        (activeCategoryTab === "all" && activeRoleTab !== "all") ||
        locationFilter ||
        deptFilter ||
        yearFilter) && (
        <Button
          variant="subtle"
          size="sm"
          onClick={handleClearFilters}
          className="h-10 text-xs font-bold text-slate-500 hover:text-slate-800 dark:hover:text-slate-200 flex items-center gap-1 shrink-0"
          title="Reset all filters"
        >
          <RotateCcw className="h-3.5 w-3.5" /> Clear Filters
        </Button>
      )}

      {/* Export Filtered Users */}
      <div className="flex items-center gap-1 shrink-0">
        <Button
          variant="subtle"
          size="sm"
          onClick={() => handleExportUsers("csv")}
          className="h-10 text-xs font-bold text-primary flex items-center gap-1"
          title="Export filtered list to CSV"
        >
          <Download className="h-3.5 w-3.5" /> CSV
        </Button>
        <Button
          variant="subtle"
          size="sm"
          onClick={() => handleExportUsers("xlsx")}
          className="h-10 text-xs font-bold text-emerald-600 dark:text-emerald-400 flex items-center gap-1"
          title="Export filtered list to Excel (XLSX)"
        >
          <FileSpreadsheet className="h-3.5 w-3.5" /> Excel
        </Button>
      </div>

      {/* User Recycle Bin Button */}
      {(currentUser?.role === ROLES.ADMINISTRATOR ||
        currentUser?.role === ROLES.APP_MANAGER) && (
        <Button
          variant="subtle"
          size="sm"
          onClick={() => {
            loadRecycleBin();
            setShowRecycleBin(true);
          }}
          className="h-10 text-xs font-bold text-rose-600 dark:text-rose-400 flex items-center gap-1.5 shrink-0"
          title="View & restore soft-deleted user accounts"
        >
          <Archive className="h-4 w-4" /> Recycle Bin
        </Button>
      )}
    </div>
  );
}
