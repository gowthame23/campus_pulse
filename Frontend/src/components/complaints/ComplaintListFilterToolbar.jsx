import { CheckCircle2, Clock, Layers, Search, X } from "lucide-react";
import { COMPLAINT_STATUS } from "../../utils/constants.js";

export default function ComplaintListFilterToolbar({
  lifecycleTab,
  handleTabChange,
  remainingCount,
  closedCount,
  totalCount,
  query,
  setQuery,
  activeLocationTab,
  setActiveLocationTab,
  locations,
  getLocationCount,
  selectedDepartment,
  setSelectedDepartment,
  availableDepartments,
  getDepartmentCount,
  status,
  setStatus,
  slaFilter,
  setSlaFilter,
}) {
  return (
    <>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-2 sm:pb-3 mb-1.5 border-b border-slate-100 dark:border-slate-800 w-full min-w-0 max-w-full">
        <div className="w-full overflow-x-auto scrollbar-none pb-0.5">
          <div className="inline-flex items-center p-0.5 sm:p-1 bg-slate-100 dark:bg-slate-800/80 rounded-xl gap-1 shrink-0">
            <button
              type="button"
              onClick={() => handleTabChange("remaining")}
              className={`flex items-center gap-1.5 px-2.5 sm:px-3 py-1 sm:py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer whitespace-nowrap shrink-0 ${
                lifecycleTab === "remaining"
                  ? "bg-white dark:bg-slate-900 text-primary shadow-2xs font-bold"
                  : "text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100"
              }`}
            >
              <Clock className="h-3.5 w-3.5 text-amber-500" />
              <span>Active</span>
              <span
                className={`px-1.5 py-0.5 rounded-full text-[10px] font-medium ${
                  lifecycleTab === "remaining"
                    ? "bg-primary/10 text-primary"
                    : "bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300"
                }`}
              >
                {remainingCount}
              </span>
            </button>

            <button
              type="button"
              onClick={() => handleTabChange("closed")}
              className={`flex items-center gap-1.5 px-2.5 sm:px-3 py-1 sm:py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer whitespace-nowrap shrink-0 ${
                lifecycleTab === "closed"
                  ? "bg-white dark:bg-slate-900 text-emerald-600 dark:text-emerald-400 shadow-2xs font-bold"
                  : "text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100"
              }`}
            >
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" />
              <span>Closed</span>
              <span
                className={`px-1.5 py-0.5 rounded-full text-[10px] font-medium ${
                  lifecycleTab === "closed"
                    ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400"
                    : "bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300"
                }`}
              >
                {closedCount}
              </span>
            </button>

            <button
              type="button"
              onClick={() => handleTabChange("all")}
              className={`flex items-center gap-1.5 px-2.5 sm:px-3 py-1 sm:py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer whitespace-nowrap shrink-0 ${
                lifecycleTab === "all"
                  ? "bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 shadow-2xs font-bold"
                  : "text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100"
              }`}
            >
              <Layers className="h-3.5 w-3.5 text-slate-400" />
              <span>All ({totalCount})</span>
            </button>
          </div>
        </div>
      </div>

      <div className="flex flex-col gap-1.5 sm:gap-2.5 my-1.5 w-full min-w-0 max-w-full">
        <div className="relative w-full min-w-0 max-w-full">
          <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-slate-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search complaints..."
            className="h-8 sm:h-9 w-full min-w-0 max-w-full rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 pl-8 pr-7 text-xs font-medium text-slate-800 dark:text-slate-100 placeholder:text-slate-400 outline-none focus:border-primary transition-colors"
          />
          {query && (
            <button
              type="button"
              onClick={() => setQuery("")}
              className="absolute right-2 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 text-xs font-bold"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          )}
        </div>

        <div className="flex flex-col sm:flex-row sm:items-center gap-1.5 sm:gap-2.5 w-full min-w-0 max-w-full">
          <select
            value={activeLocationTab}
            onChange={(e) => setActiveLocationTab(e.target.value)}
            className="h-8 sm:h-9 w-full sm:w-auto min-w-0 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-2.5 text-xs font-medium text-slate-800 dark:text-slate-100 outline-none focus:border-primary truncate cursor-pointer"
          >
            <option value="all">
              📍 All Locations ({getLocationCount("all")})
            </option>
            {locations.map((loc) => {
              const cnt = getLocationCount(loc.location_id);
              return (
                <option key={loc.location_id} value={loc.location_id}>
                  📍 {loc.name} ({cnt})
                </option>
              );
            })}
          </select>

          <select
            value={selectedDepartment}
            onChange={(e) => setSelectedDepartment(e.target.value)}
            className="h-8 sm:h-9 w-full sm:w-auto min-w-0 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-2.5 text-xs font-medium text-slate-800 dark:text-slate-100 outline-none focus:border-primary truncate cursor-pointer"
          >
            <option value="">🏢 All Depts ({getDepartmentCount("")})</option>
            {availableDepartments.map((deptName) => {
              const cnt = getDepartmentCount(deptName);
              return (
                <option key={deptName} value={deptName}>
                  🏢 {deptName} ({cnt})
                </option>
              );
            })}
          </select>

          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            className="h-8 sm:h-9 w-full sm:w-auto min-w-0 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-2.5 text-xs font-medium text-slate-800 dark:text-slate-100 outline-none focus:border-primary truncate cursor-pointer"
          >
            {lifecycleTab === "remaining" && (
              <>
                <option value="">All Remaining ({remainingCount})</option>
                <option value="Escalated">🚨 Escalated</option>
                <option value="Submitted">Submitted</option>
                <option value="Assigned">Assigned</option>
                <option value="In Progress">In Progress</option>
                <option value="Waiting for Verification">Verification</option>
                <option value="Reopened">Reopened</option>
              </>
            )}
            {lifecycleTab === "closed" && (
              <>
                <option value="">All Closed ({closedCount})</option>
                <option value="Closed">Closed</option>
                <option value="Closed (Auto Closed)">Auto Closed</option>
                <option value="Rejected">Rejected</option>
              </>
            )}
            {lifecycleTab === "all" && (
              <>
                <option value="">All Statuses ({totalCount})</option>
                <option value="active">📂 Active</option>
                <option value="Escalated">🚨 Escalated</option>
                {Object.values(COMPLAINT_STATUS).map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </>
            )}
          </select>

          <select
            value={slaFilter}
            onChange={(e) => setSlaFilter(e.target.value)}
            className="h-8 sm:h-9 w-full sm:w-auto min-w-0 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-2.5 text-xs font-medium text-slate-800 dark:text-slate-100 outline-none focus:border-primary truncate cursor-pointer"
          >
            <option value="">All SLA</option>
            <option value="On Time">🟢 On Time</option>
            <option value="Due Today">🟡 Due Today</option>
            <option value="Overdue">🔴 Overdue</option>
          </select>
        </div>
      </div>
    </>
  );
}
