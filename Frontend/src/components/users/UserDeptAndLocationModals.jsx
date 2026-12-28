import {
  AlertTriangle,
  Building,
  Check,
  MapPin,
  Search,
  Users,
  X,
} from "lucide-react";
import Button from "../Button.jsx";

export default function UserDeptAndLocationModals({
  data,
  editLocationUser,
  setEditLocationUser,
  selectedLocationId,
  setSelectedLocationId,
  handleSaveLocation,
  savingLocation,
  manageEmployeeUser,
  setManageEmployeeUser,
  modalError,
  setModalError,
  selectedDeptIdsList,
  deptSearchQuery,
  setDeptSearchQuery,
  deptFilterTab,
  setDeptFilterTab,
  handleSelectAllDepts,
  handleClearAllDepts,
  displayedDepartments,
  handleToggleDeptItem,
  handleSaveEmployeeDepartments,
  savingEmployeeDepts,
}) {
  return (
    <>
      {editLocationUser && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="w-full max-w-md rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
              <h3 className="text-base font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                <MapPin className="h-5 w-5 text-primary" />
                Edit Operational Location
              </h3>
              <button
                type="button"
                onClick={() => setEditLocationUser(null)}
                className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-100 dark:border-slate-800 text-xs space-y-1">
              <p className="font-bold text-slate-800 dark:text-slate-200">
                {editLocationUser.name}
              </p>
              <p className="text-slate-500">
                {editLocationUser.email} &bull; {editLocationUser.user_id}
              </p>
            </div>

            <div className="space-y-2">
              <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block">
                Assign Current Operational Location / Hostel / Block
              </label>
              <select
                value={selectedLocationId}
                onChange={(e) => setSelectedLocationId(e.target.value)}
                className="h-10 w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary"
              >
                <option value="">-- Select Location --</option>
                {(data?.locations || []).map((loc) => (
                  <option key={loc.location_id} value={loc.location_id}>
                    {loc.name}
                  </option>
                ))}
              </select>
              <p className="text-[11px] text-slate-400 leading-relaxed">
                Updating location immediately changes complaint routing, warden
                visibility, and operational context for this account without
                re-importing.
              </p>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                variant="subtle"
                size="sm"
                type="button"
                onClick={() => setEditLocationUser(null)}
              >
                Cancel
              </Button>
              <Button
                variant="primary"
                size="sm"
                onClick={handleSaveLocation}
                disabled={savingLocation}
              >
                {savingLocation ? "Saving Location..." : "Update Location"}
              </Button>
            </div>
          </div>
        </div>
      )}

      {manageEmployeeUser &&
        (() => {
          const coordDept = (data?.departments || []).find(
            (d) =>
              d.coordinator_id === manageEmployeeUser.user_id ||
              d.coordinator_2_id === manageEmployeeUser.user_id,
          );
          const countEligible = selectedDeptIdsList.length;
          const countAvailable =
            (data?.departments || []).length - countEligible;

          return (
            <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-sm animate-in fade-in duration-200">
              <div className="w-full max-w-2xl rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-2xl space-y-4 max-h-[90vh] flex flex-col">
                {/* Header */}
                <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800 shrink-0">
                  <div>
                    <h3 className="text-base font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                      <Building className="h-5 w-5 text-emerald-500" />
                      Edit Eligible Departments
                    </h3>
                    <p className="text-[11px] text-slate-500 mt-0.5">
                      Select all technical departments this employee is eligible
                      to coordinate or service across campus.
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => setManageEmployeeUser(null)}
                    className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 p-1 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                  >
                    <X className="h-5 w-5" />
                  </button>
                </div>

                {/* Modal Error Alert */}
                {modalError && (
                  <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-xs flex items-center justify-between shrink-0 shadow-xs">
                    <div className="flex items-center gap-2">
                      <AlertTriangle className="h-4 w-4 text-rose-500 shrink-0" />
                      <span className="font-medium">{modalError}</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => setModalError("")}
                      className="text-rose-400 hover:text-rose-600 dark:hover:text-rose-200 p-0.5 rounded"
                    >
                      <X className="h-4 w-4" />
                    </button>
                  </div>
                )}

                {/* Coordinator Summary Card */}
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-100 dark:border-slate-800 text-xs space-y-1.5 shrink-0">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <p className="font-bold text-slate-800 dark:text-slate-200">
                        {manageEmployeeUser.name}
                      </p>
                      <span className="px-2 py-0.5 rounded text-[10px] font-semibold uppercase bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300">
                        {manageEmployeeUser.role}
                      </span>
                    </div>
                    <span className="text-[11px] font-semibold text-slate-600 dark:text-slate-400">
                      {selectedDeptIdsList.length} of{" "}
                      {(data?.departments || []).length} departments selected
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-slate-500 text-[11px]">
                    <span>
                      {manageEmployeeUser.email} &bull;{" "}
                      {manageEmployeeUser.user_id}
                    </span>
                    {manageEmployeeUser.coordinator_position && (
                      <span className="inline-flex items-center gap-1 font-semibold text-blue-600 dark:text-blue-400">
                        <Users className="h-3 w-3" />
                        {manageEmployeeUser.coordinator_position}
                      </span>
                    )}
                  </div>
                  {coordDept && (
                    <p className="text-[11px] text-blue-600 dark:text-blue-400 bg-blue-50/50 dark:bg-blue-950/30 p-1.5 rounded-lg border border-blue-200/50 dark:border-blue-800/50">
                      Note: <strong>{manageEmployeeUser.name}</strong> holds
                      active coordinator responsibilities in{" "}
                      <strong>{coordDept.name}</strong>. Eligibility for this
                      department is locked to preserve coordinator routing.
                    </p>
                  )}
                </div>

                {/* Department Cards List */}
                <div className="space-y-3 flex-1 flex flex-col min-h-0">
                  {/* Search and Filters */}
                  <div className="space-y-2 shrink-0">
                    <div className="relative">
                      <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                      <input
                        type="text"
                        value={deptSearchQuery}
                        onChange={(e) => setDeptSearchQuery(e.target.value)}
                        placeholder="Search departments by name, area, or ID..."
                        className="h-9 w-full pl-9 pr-3 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-xs text-slate-800 dark:text-slate-200 placeholder-slate-400 focus:outline-none focus:border-emerald-500"
                      />
                      {deptSearchQuery && (
                        <button
                          type="button"
                          onClick={() => setDeptSearchQuery("")}
                          className="absolute right-2.5 top-2.5 text-slate-400 hover:text-slate-600"
                        >
                          <X className="h-4 w-4" />
                        </button>
                      )}
                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                      {/* Status Pills */}
                      <div className="flex flex-wrap gap-1">
                        <button
                          type="button"
                          onClick={() => setDeptFilterTab("all")}
                          className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold transition-all ${
                            deptFilterTab === "all"
                              ? "bg-slate-900 text-white dark:bg-slate-100 dark:text-slate-900"
                              : "bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-700"
                          }`}
                        >
                          All ({(data?.departments || []).length})
                        </button>
                        <button
                          type="button"
                          onClick={() => setDeptFilterTab("eligible")}
                          className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold transition-all ${
                            deptFilterTab === "eligible"
                              ? "bg-emerald-600 text-white"
                              : "bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 hover:bg-emerald-100 border border-emerald-200/50"
                          }`}
                        >
                          Eligible ({countEligible})
                        </button>
                        <button
                          type="button"
                          onClick={() => setDeptFilterTab("available")}
                          className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold transition-all ${
                            deptFilterTab === "available"
                              ? "bg-slate-700 text-white"
                              : "bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-700"
                          }`}
                        >
                          Available to Add ({countAvailable})
                        </button>
                      </div>

                      {/* Batch Actions */}
                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          onClick={handleSelectAllDepts}
                          className="text-xs text-emerald-600 dark:text-emerald-400 hover:underline font-semibold"
                        >
                          Select All
                        </button>
                        <span className="text-slate-300">&bull;</span>
                        <button
                          type="button"
                          onClick={handleClearAllDepts}
                          className="text-xs text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 font-semibold"
                        >
                          Clear All
                        </button>
                      </div>
                    </div>
                  </div>

                  {/* Department Cards List */}
                  <div className="overflow-y-auto pr-1 space-y-2 flex-1 min-h-[220px]">
                    {displayedDepartments.length === 0 ? (
                      <div className="py-8 text-center text-xs text-slate-400">
                        No departments found matching your filter or search
                        query.
                      </div>
                    ) : (
                      displayedDepartments.map((dept) => {
                        const isSelected = selectedDeptIdsList.includes(
                          dept.department_id,
                        );
                        const isCoordinatorDept =
                          coordDept &&
                          coordDept.department_id === dept.department_id;

                        let cardBorder =
                          "border-slate-100 dark:border-slate-800 bg-white dark:bg-slate-900";
                        if (isCoordinatorDept) {
                          cardBorder =
                            "border-blue-300/80 bg-blue-50/40 dark:bg-blue-950/20";
                        } else if (isSelected) {
                          cardBorder =
                            "border-emerald-500/50 bg-emerald-50/5 dark:bg-emerald-950/20";
                        }

                        return (
                          <label
                            key={dept.department_id}
                            className={`flex items-center justify-between p-3 rounded-xl border text-xs transition-all ${cardBorder} ${
                              isCoordinatorDept
                                ? "cursor-default"
                                : "cursor-pointer hover:shadow-xs"
                            }`}
                          >
                            <div className="flex items-center gap-3">
                              <input
                                type="checkbox"
                                checked={isSelected}
                                disabled={isCoordinatorDept}
                                onChange={() =>
                                  handleToggleDeptItem(dept.department_id)
                                }
                                className="h-4 w-4 rounded border-slate-300 text-emerald-600 focus:ring-emerald-500 cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed shrink-0"
                              />
                              <div>
                                <div className="flex items-center gap-2">
                                  <p className="font-bold text-slate-800 dark:text-slate-200">
                                    {dept.name}
                                  </p>
                                </div>
                                <p className="text-[11px] text-slate-400 font-mono">
                                  ID: {dept.department_id}
                                </p>
                              </div>
                            </div>

                            {/* Badges */}
                            <div className="flex items-center gap-1.5">
                              {isCoordinatorDept && (
                                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border border-blue-200/60 dark:border-blue-800/60">
                                  <Users className="h-3 w-3" />
                                  Active Coordinator
                                </span>
                              )}
                              {isSelected ? (
                                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border border-emerald-200/60 dark:border-emerald-800/60">
                                  <Check className="h-3 w-3" />
                                  Eligible (Campus-wide)
                                </span>
                              ) : (
                                <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-slate-100 dark:bg-slate-800 text-slate-500">
                                  Available to Add
                                </span>
                              )}
                            </div>
                          </label>
                        );
                      })
                    )}
                  </div>
                </div>

                {/* Footer */}
                <div className="flex items-center justify-between pt-3 border-t border-slate-100 dark:border-slate-800 shrink-0">
                  <div className="text-[11px] text-slate-500">
                    <span className="font-semibold text-slate-700 dark:text-slate-300">
                      {selectedDeptIdsList.length} of{" "}
                      {(data?.departments || []).length} departments selected
                      &bull; Campus-wide coverage
                    </span>
                  </div>
                  <div className="flex items-center justify-end gap-2 shrink-0">
                    <Button
                      variant="subtle"
                      size="md"
                      type="button"
                      onClick={() => setManageEmployeeUser(null)}
                    >
                      Cancel
                    </Button>
                    <Button
                      variant="primary"
                      size="md"
                      onClick={handleSaveEmployeeDepartments}
                      disabled={savingEmployeeDepts}
                      className="min-w-[190px] px-4 font-semibold text-xs whitespace-nowrap shadow-sm hover:shadow"
                    >
                      {savingEmployeeDepts
                        ? "Saving Departments..."
                        : `Save Eligible Departments (${selectedDeptIdsList.length})`}
                    </Button>
                  </div>
                </div>
              </div>
            </div>
          );
        })()}
    </>
  );
}
