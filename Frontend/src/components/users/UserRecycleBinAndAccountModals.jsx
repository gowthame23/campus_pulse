import {
  AlertTriangle,
  Archive,
  Edit2,
  GraduationCap,
  RotateCcw,
  Shield,
  Users,
  Wrench,
  X,
} from "lucide-react";
import Button from "../Button.jsx";
import Loader from "../Loader.jsx";
import ConfirmDialog from "../ConfirmDialog.jsx";
import BulkImportModal from "../BulkImportModal.jsx";
import CredentialSlipModal from "../CredentialSlipModal.jsx";

export default function UserRecycleBinAndAccountModals({
  data,
  reload,
  setMessage,
  showRecycleBin,
  setShowRecycleBin,
  loadingRecycleBin,
  recycleBinUsers,
  handleRestoreUser,
  statusModalUser,
  setStatusModalUser,
  selectedLifecycleStatus,
  setSelectedLifecycleStatus,
  handleUpdateStudentStatus,
  savingStatus,
  confirmAction,
  setConfirmAction,
  showStaffImportModal,
  setShowStaffImportModal,
  slipData,
  setSlipData,
  editNameUser,
  setEditNameUser,
  nameModalError,
  editNameValue,
  setEditNameValue,
  handleSaveName,
  savingName,
  editRespUser,
  setEditRespUser,
  respModalError,
  selectedRespRole,
  setSelectedRespRole,
  selectedCoordType,
  setSelectedCoordType,
  selectedCoordDeptId,
  setSelectedCoordDeptId,
  handleSaveResponsibility,
  savingResp,
}) {
  return (
    <>
      {/* User Recycle Bin Modal */}
      {showRecycleBin && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="w-full max-w-3xl rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-2xl space-y-4 max-h-[85vh] flex flex-col">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800 shrink-0">
              <h3 className="text-base font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                <Archive className="h-5 w-5 text-rose-500" />
                User Account Recycle Bin (Restorable within 30 days)
              </h3>
              <button
                type="button"
                onClick={() => setShowRecycleBin(false)}
                className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {loadingRecycleBin ? (
              <Loader label="Loading soft-deleted user accounts..." />
            ) : recycleBinUsers.length === 0 ? (
              <div className="py-8 text-center text-xs text-slate-500 font-medium">
                No soft-deleted user accounts currently in the Recycle Bin.
              </div>
            ) : (
              <div className="overflow-y-auto flex-1 border border-slate-200 dark:border-slate-800 rounded-xl">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/50 font-bold text-slate-600 dark:text-slate-300">
                      <th className="p-3">User</th>
                      <th className="p-3">Role</th>
                      <th className="p-3">Deleted Date</th>
                      <th className="p-3">Deleted By</th>
                      <th className="p-3 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800 font-medium text-slate-700 dark:text-slate-300">
                    {recycleBinUsers.map((u) => (
                      <tr
                        key={u.user_id}
                        className="hover:bg-slate-50/50 dark:hover:bg-slate-800/30"
                      >
                        <td className="p-3">
                          <p className="font-bold text-slate-900 dark:text-slate-100">
                            {u.name}
                          </p>
                          <p className="text-[11px] text-slate-500">
                            {u.email}
                          </p>
                        </td>
                        <td className="p-3 capitalize">
                          {u.role?.replace("_", " ")}
                        </td>
                        <td className="p-3 text-slate-500">
                          {u.deleted_at
                            ? new Date(u.deleted_at).toLocaleString()
                            : "-"}
                        </td>
                        <td className="p-3 text-slate-500">
                          {u.deleted_by || "System Admin"}
                        </td>
                        <td className="p-3 text-right">
                          <Button
                            variant="subtle"
                            size="sm"
                            onClick={() => handleRestoreUser(u.user_id, u.name)}
                            className="!h-8 px-3 text-xs font-bold text-emerald-600 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-900 bg-emerald-50/50 dark:bg-emerald-950/30 hover:bg-emerald-100"
                          >
                            <RotateCcw className="h-3.5 w-3.5 mr-1" /> Restore
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <div className="flex justify-end pt-2 border-t border-slate-100 dark:border-slate-800 shrink-0">
              <Button
                variant="subtle"
                size="sm"
                type="button"
                onClick={() => setShowRecycleBin(false)}
              >
                Close
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Student Lifecycle Status Modal */}
      {statusModalUser && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="w-full max-w-md rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
              <h3 className="text-base font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                <GraduationCap className="h-5 w-5 text-sky-600" />
                Student Lifecycle Status
              </h3>
              <button
                type="button"
                onClick={() => setStatusModalUser(null)}
                className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-100 dark:border-slate-800 text-xs space-y-1">
              <p className="font-bold text-slate-800 dark:text-slate-200">
                {statusModalUser.name}
              </p>
              <p className="text-slate-500">
                {statusModalUser.email} &bull;{" "}
                {statusModalUser.roll_number || statusModalUser.user_id}
              </p>
              {statusModalUser.year && (
                <p className="text-slate-500">Year {statusModalUser.year}</p>
              )}
            </div>

            <div className="space-y-2">
              <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block">
                Select Lifecycle Status
              </label>
              <select
                value={selectedLifecycleStatus}
                onChange={(e) => setSelectedLifecycleStatus(e.target.value)}
                className="h-10 w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary"
              >
                <option value="Active">Active (Current Student)</option>
                <option value="Graduated">
                  Graduated (Completed Degree - Read Only History)
                </option>
                <option value="Left College">
                  Left College (Withdrawn / Discontinued)
                </option>
                <option value="Transferred">
                  Transferred (Moved to another institution)
                </option>
                <option value="Inactive">Inactive / Suspended</option>
              </select>
              <p className="text-[11px] text-slate-400 leading-relaxed">
                Non-active statuses prevent login and complaint filing, but
                preserve complete historical complaints, audit logs, and
                analytics.
              </p>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                variant="subtle"
                size="sm"
                type="button"
                onClick={() => setStatusModalUser(null)}
              >
                Cancel
              </Button>
              <Button
                variant="primary"
                size="sm"
                onClick={handleUpdateStudentStatus}
                disabled={savingStatus}
              >
                {savingStatus ? "Saving..." : "Update Status"}
              </Button>
            </div>
          </div>
        </div>
      )}

      {confirmAction && (
        <ConfirmDialog
          open={!!confirmAction}
          title={confirmAction.title}
          message={confirmAction.message}
          confirmLabel={confirmAction.confirmLabel}
          tone={confirmAction.tone}
          onCancel={() => setConfirmAction(null)}
          onConfirm={async () => {
            await confirmAction.action();
            setConfirmAction(null);
          }}
        />
      )}

      {/* Bulk Import Staff Modal (Part 3.2b) */}
      <BulkImportModal
        isOpen={showStaffImportModal}
        onClose={() => setShowStaffImportModal(false)}
        type="staff"
        onSuccess={() => {
          reload();
          setMessage("Staff imported successfully.");
        }}
      />

      {/* Credential Slip Modal for Worker Login Slip (Part 3.5c) */}
      <CredentialSlipModal
        isOpen={Boolean(slipData)}
        onClose={() => setSlipData(null)}
        credentialData={slipData}
      />

      {/* Edit Staff Member Name Modal */}
      {editNameUser && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="w-full max-w-md rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
              <h3 className="text-base font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                <Edit2 className="h-4 w-4 text-emerald-500" />
                Edit Staff Member Name
              </h3>
              <button
                type="button"
                onClick={() => setEditNameUser(null)}
                className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 p-1 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {nameModalError && (
              <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-xs flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 text-rose-500 shrink-0" />
                <span>{nameModalError}</span>
              </div>
            )}

            <div className="space-y-3">
              <div>
                <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                  Staff Member Name
                </label>
                <input
                  type="text"
                  value={editNameValue}
                  onChange={(e) => setEditNameValue(e.target.value)}
                  placeholder="e.g. Coordinator 1"
                  className="w-full px-3 py-2 text-sm rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100 focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800 text-xs text-slate-500 space-y-1 font-mono">
                <div>
                  Email:{" "}
                  <span className="font-semibold text-slate-700 dark:text-slate-300">
                    {editNameUser.email}
                  </span>
                </div>
                <div>
                  User ID:{" "}
                  <span className="font-semibold text-slate-700 dark:text-slate-300">
                    {editNameUser.user_id}
                  </span>
                </div>
              </div>
            </div>

            <div className="flex items-center justify-end gap-2 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                variant="subtle"
                size="sm"
                type="button"
                onClick={() => setEditNameUser(null)}
              >
                Cancel
              </Button>
              <Button
                variant="primary"
                size="sm"
                onClick={handleSaveName}
                disabled={savingName || !editNameValue.trim()}
              >
                {savingName ? "Saving..." : "Save Name"}
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Edit Responsibility and Role Modal */}
      {editRespUser && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="w-full max-w-lg rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                  <Shield className="h-5 w-5 text-sky-600" />
                  Edit Responsibility & Role
                </h3>
                <p className="text-[11px] text-slate-500 mt-0.5">
                  Update system role or assign department coordinator
                  responsibility.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setEditRespUser(null)}
                className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 p-1 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {respModalError && (
              <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-xs flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 text-rose-500 shrink-0" />
                <span>{respModalError}</span>
              </div>
            )}

            {/* Target User Info */}
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800 text-xs space-y-1">
              <div className="font-bold text-slate-800 dark:text-slate-200 flex items-center justify-between">
                <span>{editRespUser.name}</span>
                <span className="font-mono text-slate-400">
                  {editRespUser.user_id}
                </span>
              </div>
              <div className="text-slate-500">{editRespUser.email}</div>
            </div>

            <div className="space-y-4 text-xs">
              {/* Field 1: System Role */}
              <div>
                <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1.5">
                  System Role
                </label>
                <select
                  value={selectedRespRole}
                  onChange={(e) => setSelectedRespRole(e.target.value)}
                  className="w-full px-3 py-2 text-xs rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100 focus:outline-none focus:border-indigo-500 font-semibold"
                >
                  <option value="coordinator">
                    Coordinator (Department Coordinator)
                  </option>
                  <option value="location_in_charge">
                    Location In-Charge / Warden
                  </option>
                  <option value="app_manager">App Manager</option>
                  <option value="student">Student</option>
                </select>
                <p className="text-[11px] text-slate-400 mt-1">
                  Change role to convert user into an employee or remove them
                  from the staff role.
                </p>
              </div>

              {/* Field 2: Coordinator Position (Only for employee/coordinator) */}
              {["employee", "coordinator"].includes(selectedRespRole) && (
                <div className="space-y-3 p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/30">
                  <label className="block text-xs font-bold text-slate-700 dark:text-slate-300">
                    Department Responsibility
                  </label>
                  <div className="grid grid-cols-1 gap-2">
                    <label
                      className={`flex items-center gap-2 p-2.5 rounded-xl border cursor-pointer transition-all ${selectedCoordType === "none" ? "border-emerald-500 bg-emerald-50/50 dark:bg-emerald-950/30 text-emerald-900 dark:text-emerald-100" : "border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-300"}`}
                    >
                      <input
                        type="radio"
                        name="coordType"
                        value="none"
                        checked={selectedCoordType === "none"}
                        onChange={() => setSelectedCoordType("none")}
                        className="text-emerald-600 focus:ring-emerald-500"
                      />
                      <div>
                        <div className="font-bold flex items-center gap-1.5">
                          <Wrench className="h-3.5 w-3.5 text-emerald-500" />
                          Operational Staff (No Coordinator Position)
                        </div>
                        <div className="text-[11px] text-slate-500">
                          Regular technical employee resolving assigned
                          complaints across campus.
                        </div>
                      </div>
                    </label>

                    <label
                      className={`flex items-center gap-2 p-2.5 rounded-xl border cursor-pointer transition-all ${selectedCoordType === "coordinator_1" ? "border-blue-500 bg-blue-50/50 dark:bg-blue-950/30 text-blue-900 dark:text-blue-100" : "border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-300"}`}
                    >
                      <input
                        type="radio"
                        name="coordType"
                        value="coordinator_1"
                        checked={selectedCoordType === "coordinator_1"}
                        onChange={() => setSelectedCoordType("coordinator_1")}
                        className="text-blue-600 focus:ring-blue-500"
                      />
                      <div>
                        <div className="font-bold flex items-center gap-1.5">
                          <Users className="h-3.5 w-3.5 text-blue-500" />
                          Coordinator 1 (Primary Coordinator)
                        </div>
                        <div className="text-[11px] text-slate-500">
                          First responder intake coordinator for the selected
                          department.
                        </div>
                      </div>
                    </label>

                    <label
                      className={`flex items-center gap-2 p-2.5 rounded-xl border cursor-pointer transition-all ${selectedCoordType === "coordinator_2" ? "border-blue-500 bg-blue-50/50 dark:bg-blue-950/30 text-blue-900 dark:text-blue-100" : "border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-300"}`}
                    >
                      <input
                        type="radio"
                        name="coordType"
                        value="coordinator_2"
                        checked={selectedCoordType === "coordinator_2"}
                        onChange={() => setSelectedCoordType("coordinator_2")}
                        className="text-blue-600 focus:ring-blue-500"
                      />
                      <div>
                        <div className="font-bold flex items-center gap-1.5">
                          <Users className="h-3.5 w-3.5 text-blue-500" />
                          Coordinator 2 (Backup Coordinator)
                        </div>
                        <div className="text-[11px] text-slate-500">
                          Backup coordinator taking over when Coordinator 1 is
                          unavailable.
                        </div>
                      </div>
                    </label>
                  </div>

                  {selectedCoordType !== "none" && (
                    <div className="pt-2">
                      <label className="block text-[11px] font-bold text-slate-700 dark:text-slate-300 mb-1">
                        Select Department to Coordinate
                      </label>
                      <select
                        value={selectedCoordDeptId}
                        onChange={(e) => setSelectedCoordDeptId(e.target.value)}
                        className="w-full px-3 py-2 text-xs rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100 focus:outline-none focus:border-blue-500 font-semibold"
                      >
                        {(data?.departments || []).map((d) => (
                          <option key={d.department_id} value={d.department_id}>
                            {d.name} ({d.department_id})
                          </option>
                        ))}
                      </select>
                      <p className="text-[10px] text-blue-600 dark:text-blue-400 mt-1">
                        Coordinator will manage this department campus-wide
                        across all locations.
                      </p>
                    </div>
                  )}
                </div>
              )}
            </div>

            <div className="flex items-center justify-end gap-2 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                variant="subtle"
                size="sm"
                type="button"
                onClick={() => setEditRespUser(null)}
              >
                Cancel
              </Button>
              <Button
                variant="primary"
                size="sm"
                onClick={handleSaveResponsibility}
                disabled={savingResp}
              >
                {savingResp
                  ? "Saving Changes..."
                  : "Save Responsibility & Role"}
              </Button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
