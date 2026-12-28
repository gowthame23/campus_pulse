import {  RefreshCw, Trash2 } from "lucide-react";
import Button from "../Button.jsx";
import Input from "../Input.jsx";
import Modal from "../Modal.jsx";
import Select from "../Select.jsx";
import LocationSelectorBox from "./LocationSelectorBox.jsx";
import { renderPriorityBadge } from "./departmentPriorityBadge.jsx";

export default function DepartmentManagementModals({
  data,
  isAdmin,
  isAppManager,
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
  handleEditSubmit,
  viewLocationsTarget,
  setViewLocationsTarget,
  modalLocationIds,
  setModalLocationIds,
  locModalSaving,
  handleSaveLocationsModal,
  viewWorkforceTarget,
  setViewWorkforceTarget,
  eligibleStaff,
  eligibleStaffLoading,
  deleteTarget,
  setDeleteTarget,
  deleteInput,
  setDeleteInput,
  deleteDependencyError,
  setDeleteDependencyError,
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
  handleLocationChangeInModal,
  handleAddCategoryItem,
  handleRemoveCategoryItem,
  handleSaveCategories,
}) {
  return (
    <>
      <Modal
        open={!!editTarget}
        title="Edit Department"
        onClose={() => setEditTarget(null)}
      >
        <form onSubmit={handleEditSubmit} className="grid gap-5">
          <Input
            label="Department Name"
            value={editName}
            onChange={(e) => setEditName(e.target.value)}
            required
          />
          <Input
            label="Description"
            value={editDescription}
            onChange={(e) => setEditDescription(e.target.value)}
            placeholder="Department role and scope"
          />
          <Input
            label="SLA Resolution Days"
            type="number"
            min="1"
            value={editSla}
            onChange={(e) => setEditSla(e.target.value)}
            required
          />
          <Input
            label="Complaint Types (comma separated)"
            value={editComplaintTypes}
            onChange={(e) => setEditComplaintTypes(e.target.value)}
            required
          />

          <div className="mt-6 flex justify-end gap-3">
            <Button variant="subtle" onClick={() => setEditTarget(null)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary">
              Save Changes
            </Button>
          </div>
        </form>
      </Modal>

      {/* Operating Locations Modal */}
      <Modal
        open={!!viewLocationsTarget}
        title={`Operating Locations — ${viewLocationsTarget?.name || ""}`}
        onClose={() => setViewLocationsTarget(null)}
      >
        <div className="space-y-4">
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Configure which campus locations{" "}
            <strong>{viewLocationsTarget?.name}</strong> operates in. Students
            at selected locations will be able to file complaints to this
            department.
          </p>

          <LocationSelectorBox
            locations={data?.locations || []}
            selectedIds={modalLocationIds}
            setSelectedIds={setModalLocationIds}
          />

          <div className="mt-6 flex justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
            <Button
              variant="subtle"
              onClick={() => setViewLocationsTarget(null)}
              disabled={locModalSaving}
            >
              Cancel
            </Button>
            <Button
              variant="primary"
              onClick={handleSaveLocationsModal}
              disabled={locModalSaving}
            >
              {locModalSaving ? "Saving..." : "Save Locations"}
            </Button>
          </div>
        </div>
      </Modal>

      {/* Eligible Workforce Modal */}
      <Modal
        open={!!viewWorkforceTarget}
        title={`Eligible Staff — ${viewWorkforceTarget?.name || ""}`}
        onClose={() => setViewWorkforceTarget(null)}
      >
        <div className="space-y-4">
          <div className="p-3 bg-blue-50 dark:bg-blue-950/40 rounded-xl border border-blue-200 dark:border-blue-800 text-xs text-blue-900 dark:text-blue-200 leading-relaxed">
            <strong>Department Workforce:</strong> Coordinators eligible to
            resolve complaints in {viewWorkforceTarget?.name}.
          </div>

          {eligibleStaffLoading ? (
            <div className="flex items-center justify-center p-6 text-sm text-slate-500">
              <RefreshCw className="h-4 w-4 animate-spin mr-2" />
              Loading eligible workforce...
            </div>
          ) : eligibleStaff.length === 0 ? (
            <div className="py-6 text-center text-xs text-slate-500">
              No staff members currently registered or eligible for this
              department.
            </div>
          ) : (
            <div className="max-h-80 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800">
              {eligibleStaff.map((staff) => (
                <div
                  key={staff.user_id}
                  className="py-2.5 flex items-center justify-between text-xs"
                >
                  <div>
                    <div className="font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                      {staff.name}
                      <span className="capitalize px-1.5 py-0.5 rounded text-[10px] font-semibold bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400">
                        {staff.role}
                      </span>
                      {staff.is_on_leave && (
                        <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-amber-100 dark:bg-amber-900/60 text-amber-800 dark:text-amber-200">
                          On Leave
                        </span>
                      )}
                    </div>
                    <div className="text-slate-500 text-[11px] mt-0.5">
                      {staff.email}{" "}
                      {staff.phone_number ? `• ${staff.phone_number}` : ""}
                    </div>
                  </div>
                  <div className="text-right">
                    <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-primary/10 text-primary">
                      {staff.active_workload || 0} active tickets
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}

          <div className="mt-6 flex justify-end">
            <Button
              variant="subtle"
              onClick={() => setViewWorkforceTarget(null)}
            >
              Close
            </Button>
          </div>
        </div>
      </Modal>

      {/* Delete Confirmation Modal */}
      <Modal
        open={!!deleteTarget}
        title="Delete Department?"
        onClose={() => setDeleteTarget(null)}
      >
        <div className="text-sm text-slate-600 dark:text-slate-300 leading-normal">
          This action cannot be undone. To permanently delete the department{" "}
          <strong>{deleteTarget?.name}</strong>, type <strong>DELETE</strong> in
          the box below:
        </div>
        <input
          type="text"
          className="mt-4 h-11 w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs outline-none focus:border-red-500 text-slate-800 dark:text-slate-100"
          placeholder="Type DELETE to confirm"
          value={deleteInput}
          onChange={(e) => setDeleteInput(e.target.value)}
        />
        <div className="mt-6 flex justify-end gap-3">
          <Button variant="subtle" onClick={() => setDeleteTarget(null)}>
            Cancel
          </Button>
          <Button
            variant="danger"
            disabled={deleteInput !== "DELETE"}
            onClick={handleDelete}
          >
            Delete permanently
          </Button>
        </div>
      </Modal>

      {/* Delete Dependency Warning Modal */}
      <Modal
        open={!!deleteDependencyError}
        title="Cannot Delete Department"
        onClose={() => setDeleteDependencyError("")}
      >
        <div className="text-sm text-slate-600 dark:text-slate-300 leading-normal">
          {deleteDependencyError}
        </div>
        <div className="mt-6 flex justify-end gap-3">
          <Button variant="subtle" onClick={() => setDeleteDependencyError("")}>
            Cancel
          </Button>
          <Button variant="primary" onClick={handleArchiveFromError}>
            Archive Department Instead
          </Button>
        </div>
      </Modal>

      {/* Assign Department Coordinators Modal */}
      <Modal
        open={!!assignCoordsTarget}
        title={`Campus Coordinators — ${assignCoordsTarget?.name || ""}`}
        onClose={() => setAssignCoordsTarget(null)}
      >
        <div className="space-y-4">
          <div className="p-3 bg-blue-50 dark:bg-blue-950/40 rounded-xl border border-blue-200 dark:border-blue-800 text-xs text-blue-900 dark:text-blue-200 leading-relaxed">
            <strong>Campus-Wide Coordination Policy:</strong>
            <p className="mt-1">
              Each department has exactly two coordinator positions:{" "}
              <strong>Coordinator 1</strong> (Primary) and{" "}
              <strong>Coordinator 2</strong> (Backup). Coordinators supervise
              department complaints campus-wide and can coordinate multiple
              departments simultaneously, but cannot hold both positions within
              the same department.
            </p>
          </div>

          {coordsModalError && (
            <div className="p-3 bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 rounded-xl text-xs text-rose-700 dark:text-rose-300">
              {coordsModalError}
            </div>
          )}

          {eligibleCoordsLoading ? (
            <div className="flex items-center justify-center p-6 text-sm text-slate-500">
              <RefreshCw className="h-4 w-4 animate-spin mr-2" />
              Loading eligible workforce...
            </div>
          ) : (
            <form onSubmit={handleSaveCoordinators} className="space-y-4">
              <div>
                <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                  Coordinator 1 (Primary Coordinator)
                </label>
                <Select
                  value={c1Selected}
                  onChange={(e) => setC1Selected(e.target.value)}
                  className="w-full text-xs"
                >
                  <option value="">Unassigned</option>
                  {eligibleCoords.map((emp) => {
                    const isDisabled =
                      !emp.is_eligible && emp.user_id !== c1Selected;
                    const assignmentsLabel =
                      emp.current_assignments &&
                      emp.current_assignments.length > 0
                        ? ` [Coords: ${emp.current_assignments.map((a) => `${a.department_name} (${a.position})`).join(", ")}]`
                        : "";
                    return (
                      <option
                        key={emp.user_id}
                        value={emp.user_id}
                        disabled={isDisabled}
                      >
                        {emp.name} ({emp.email}){assignmentsLabel}
                        {emp.is_on_leave ? " — On Leave" : ""}
                        {isDisabled && emp.ineligible_reason
                          ? ` — Ineligible: ${emp.ineligible_reason}`
                          : ""}
                      </option>
                    );
                  })}
                </Select>
                <p className="text-[11px] text-slate-400 mt-0.5">
                  Primary intake coordinator who receives and assigns new
                  department complaints.
                </p>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                  Coordinator 2 (Backup Coordinator)
                </label>
                <Select
                  value={c2Selected}
                  onChange={(e) => setC2Selected(e.target.value)}
                  className="w-full text-xs"
                >
                  <option value="">Unassigned</option>
                  {eligibleCoords.map((emp) => {
                    const isDisabled =
                      !emp.is_eligible && emp.user_id !== c2Selected;
                    const assignmentsLabel =
                      emp.current_assignments &&
                      emp.current_assignments.length > 0
                        ? ` [Coords: ${emp.current_assignments.map((a) => `${a.department_name} (${a.position})`).join(", ")}]`
                        : "";
                    return (
                      <option
                        key={emp.user_id}
                        value={emp.user_id}
                        disabled={isDisabled}
                      >
                        {emp.name} ({emp.email}){assignmentsLabel}
                        {emp.is_on_leave ? " — On Leave" : ""}
                        {isDisabled && emp.ineligible_reason
                          ? ` — Ineligible: ${emp.ineligible_reason}`
                          : ""}
                      </option>
                    );
                  })}
                </Select>
                <p className="text-[11px] text-slate-400 mt-0.5">
                  Backup coordinator who takes over when Coordinator 1 is on
                  leave or unavailable.
                </p>
              </div>

              <div className="mt-6 flex justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
                <Button
                  variant="subtle"
                  onClick={() => setAssignCoordsTarget(null)}
                  disabled={savingCoords}
                >
                  Cancel
                </Button>
                <Button type="submit" variant="primary" disabled={savingCoords}>
                  {savingCoords
                    ? "Saving Coordinators..."
                    : "Save Coordinators"}
                </Button>
              </div>
            </form>
          )}
        </div>
      </Modal>

      {/* View All Categories Modal */}

      <Modal
        open={!!viewCategoriesTarget}
        title={`Categories — ${viewCategoriesTarget?.name || ""}`}
        onClose={() => setViewCategoriesTarget(null)}
      >
        <div className="space-y-4">
          <p className="text-xs text-slate-500 dark:text-slate-400">
            All complaint categories registered for this department:
          </p>
          <div className="flex flex-wrap gap-2 max-h-60 overflow-y-auto p-1">
            {(viewCategoriesTarget?.complaint_types || []).map((cat, idx) => (
              <span
                key={idx}
                className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 border border-slate-200/90 dark:border-slate-700"
              >
                <span>{cat}</span>
                {categoryPriorityEnabled &&
                  renderPriorityBadge(
                    viewCategoriesTarget?.category_priorities?.[cat] ||
                      "Medium",
                  )}
              </span>
            ))}
          </div>
          <div className="mt-6 flex justify-end">
            <Button
              variant="subtle"
              onClick={() => setViewCategoriesTarget(null)}
            >
              Close
            </Button>
          </div>
        </div>
      </Modal>

      {/* Edit Covered Categories Modal */}
      <Modal
        open={!!categoryModalDept}
        title={
          categoryPriorityEnabled
            ? `Edit Covered Categories & Priorities — ${categoryModalDept?.name || ""}`
            : `Edit Covered Categories — ${categoryModalDept?.name || ""}`
        }
        onClose={() => setCategoryModalDept(null)}
        className="max-w-lg"
      >
        <div className="space-y-4">
          <p className="text-xs text-slate-500 dark:text-slate-400">
            {categoryPriorityEnabled
              ? `Configure covered complaint categories and their default priorities.${
                  isAppManager
                    ? " Priority changes apply to your assigned location(s)."
                    : " Set campus-wide defaults or override for a specific location."
                }`
              : "Configure covered complaint categories for this department."}
          </p>

          {/* Location Scope Selector (only when category priorities enabled) */}
          {categoryPriorityEnabled && (
            <div className="flex items-center justify-between gap-3 p-2.5 rounded-lg bg-slate-100/70 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
              <span className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                Priority Scope:
              </span>
              <select
                value={modalLocationId}
                onChange={(e) => handleLocationChangeInModal(e.target.value)}
                className="text-xs font-medium py-1 px-2.5 rounded-md border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-900 text-slate-800 dark:text-slate-200 cursor-pointer focus:outline-none focus:border-primary"
              >
                {isAdmin && (
                  <option value="ALL">
                    All Locations (Campus-Wide Default)
                  </option>
                )}
                {(data?.locations || []).map((loc) => (
                  <option key={loc.location_id} value={loc.location_id}>
                    {loc.name}
                  </option>
                ))}
              </select>
            </div>
          )}

          {/* Quick Add input */}
          <div className="flex items-center gap-2">
            <input
              type="text"
              value={newCategoryInput}
              onChange={(e) => setNewCategoryInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  handleAddCategoryItem();
                }
              }}
              placeholder="Enter category name (e.g. Door, Window, Chair)..."
              className="flex-1 h-9 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs text-slate-800 dark:text-slate-200 placeholder-slate-400 focus:outline-none focus:border-primary"
            />
            <Button
              type="button"
              variant="primary"
              size="sm"
              onClick={handleAddCategoryItem}
              className="shrink-0 font-semibold"
            >
              + Add
            </Button>
          </div>

          {/* Line by line category items list */}
          <div className="border border-slate-200 dark:border-slate-800 rounded-xl p-3 bg-slate-50/50 dark:bg-slate-900/50 max-h-72 overflow-y-auto space-y-2">
            {categoryList.length === 0 ? (
              <p className="text-xs text-slate-400 italic text-center py-4">
                No categories registered yet. Add at least one category above.
              </p>
            ) : (
              categoryList.map((cat, idx) => (
                <div
                  key={idx}
                  className="flex items-center justify-between gap-2 px-3 py-2 rounded-lg bg-white dark:bg-slate-800 border border-slate-200/80 dark:border-slate-700 shadow-2xs group"
                >
                  <span className="text-xs font-semibold text-slate-800 dark:text-slate-200 truncate flex-1">
                    {cat}
                  </span>

                  {/* Compact Priority Selector (only when category priorities enabled) */}
                  {categoryPriorityEnabled && (
                    <div className="flex items-center gap-1.5 shrink-0">
                      <select
                        value={categoryPriorities[cat] || "Medium"}
                        onChange={(e) => {
                          const val = e.target.value;
                          setCategoryPriorities((prev) => ({
                            ...prev,
                            [cat]: val,
                          }));
                        }}
                        className={`text-[11px] font-bold py-1 px-2 rounded-md border cursor-pointer focus:outline-none ${
                          (categoryPriorities[cat] || "Medium") === "Critical"
                            ? "bg-red-50 text-red-700 dark:bg-red-950/40 dark:text-red-300 border-red-300 dark:border-red-800"
                            : (categoryPriorities[cat] || "Medium") === "High"
                              ? "bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-300 border-amber-300 dark:border-amber-800"
                              : (categoryPriorities[cat] || "Medium") === "Low"
                                ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-300 border-emerald-300 dark:border-emerald-800"
                                : "bg-yellow-50 text-yellow-700 dark:bg-yellow-950/40 dark:text-yellow-300 border-yellow-300 dark:border-yellow-800"
                        }`}
                        title={`Configure default priority for ${cat}`}
                      >
                        <option value="Critical">🔴 Critical</option>
                        <option value="High">🟠 High</option>
                        <option value="Medium">🟡 Medium</option>
                        <option value="Low">🟢 Low</option>
                      </select>
                    </div>
                  )}

                  <button
                    type="button"
                    onClick={() => handleRemoveCategoryItem(cat)}
                    className="p-1 rounded text-slate-400 hover:text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/40 transition-colors cursor-pointer"
                    title={`Remove ${cat}`}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>

          <div className="flex items-center justify-between pt-2">
            <span className="text-xs text-slate-500 font-medium">
              {categoryList.length} categorie
              {categoryList.length === 1 ? "" : "s"} configured
            </span>
            <div className="flex items-center gap-2">
              <Button
                variant="subtle"
                type="button"
                onClick={() => setCategoryModalDept(null)}
              >
                Cancel
              </Button>
              <Button
                variant="primary"
                type="button"
                disabled={categoryModalSaving || categoryList.length === 0}
                onClick={handleSaveCategories}
                className="font-semibold px-4"
              >
                {categoryModalSaving ? "Saving..." : "Save Categories"}
              </Button>
            </div>
          </div>
        </div>
      </Modal>
    </>
  );
}
