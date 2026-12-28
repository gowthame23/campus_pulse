import BulkImportModal from "../BulkImportModal.jsx";
import Button from "../Button.jsx";
import Input from "../Input.jsx";
import Modal from "../Modal.jsx";
import Select from "../Select.jsx";
import CentralDepartmentSelector from "./CentralDepartmentSelector.jsx";
import DepartmentConfigSection from "./DepartmentConfigSection.jsx";

export default function LocationManagementModals({
  showNewTypeModal,
  setShowNewTypeModal,
  newTypeName,
  setNewTypeName,
  newTypeDescription,
  setNewTypeDescription,
  typeDeptsConfig,
  setTypeDeptsConfig,
  handleCreateTypeSubmit,
  createModalType,
  setCreateModalType,
  newLocationName,
  setNewLocationName,
  newPublicComplaintAccess,
  setNewPublicComplaintAccess,
  selectedDeptIds,
  setSelectedDeptIds,
  handleCreateSubmit,
  editTarget,
  setEditTarget,
  editName,
  setEditName,
  editType,
  setEditType,
  editPublicComplaintAccess,
  setEditPublicComplaintAccess,
  editDeptIds,
  setEditDeptIds,
  handleEditSubmit,
  deleteTarget,
  setDeleteTarget,
  deleteInput,
  setDeleteInput,
  handleDelete,
  deleteDependencyError,
  setDeleteDependencyError,
  handleArchiveFromError,
  showBulkImport,
  setShowBulkImport,
  data,
  reload,
  setMessage,
}) {
  const allDepts = data?.departments || [];

  return (
    <>
      <Modal
        open={showNewTypeModal}
        title="Create New Location Type"
        onClose={() => setShowNewTypeModal(false)}
      >
        <form onSubmit={handleCreateTypeSubmit} className="grid gap-5">
          <Input
            label="Location Type Name"
            placeholder="e.g. Medical Center, Research Lab"
            value={newTypeName}
            onChange={(e) => setNewTypeName(e.target.value)}
            required
            autoFocus
          />
          <Input
            label="Description (Optional)"
            placeholder="e.g. Campus medical clinic and first-aid center"
            value={newTypeDescription}
            onChange={(e) => setNewTypeDescription(e.target.value)}
          />

          <DepartmentConfigSection
            deptsList={typeDeptsConfig}
            setDeptsList={setTypeDeptsConfig}
          />

          <div className="mt-4 flex justify-end gap-3">
            <Button
              type="button"
              variant="subtle"
              onClick={() => setShowNewTypeModal(false)}
            >
              Cancel
            </Button>
            <Button type="submit" variant="primary" className="font-bold px-6">
              Create Location Type
            </Button>
          </div>
        </form>
      </Modal>

      <Modal
        open={!!createModalType}
        title={`New ${createModalType}`}
        onClose={() => setCreateModalType(null)}
      >
        <form onSubmit={handleCreateSubmit} className="grid gap-5">
          <Input
            label={`${createModalType} Name`}
            placeholder={`e.g. ${createModalType} Block B`}
            value={newLocationName}
            onChange={(e) => setNewLocationName(e.target.value)}
            required
            autoFocus
          />

          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Who can submit complaints at this location?
            </label>
            <Select
              value={newPublicComplaintAccess}
              onChange={(e) => setNewPublicComplaintAccess(e.target.value)}
            >
              <option value="everyone">
                Option A: Allow complaints from everyone
              </option>
              <option value="location_only">
                Option B: Allow complaints only from their location
              </option>
            </Select>
            <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
              {newPublicComplaintAccess === "location_only"
                ? "Restricted: Only eligible students belonging to or residing in this location can submit complaints."
                : "Open: Any authenticated student eligible to report complaints can submit an issue for this location."}
            </p>
          </div>

          <CentralDepartmentSelector
            allDepts={allDepts}
            selectedIds={selectedDeptIds}
            setSelectedIds={setSelectedDeptIds}
          />

          <div className="mt-4 flex justify-end gap-3">
            <Button
              type="button"
              variant="subtle"
              onClick={() => setCreateModalType(null)}
            >
              Cancel
            </Button>
            <Button type="submit" variant="primary" className="font-bold px-6">
              Create Location
            </Button>
          </div>
        </form>
      </Modal>

      <Modal
        open={!!editTarget}
        title="Edit Location"
        onClose={() => setEditTarget(null)}
      >
        <form onSubmit={handleEditSubmit} className="grid gap-5">
          <Input
            label="Location / Block Name"
            value={editName}
            onChange={(e) => setEditName(e.target.value)}
            required
            autoFocus
          />
          <Select
            label="Location Type"
            value={editType}
            onChange={(e) => setEditType(e.target.value)}
            required
          >
            {(() => {
              const canonicalTypes = [
                "Hostel",
                "Academic Block",
                "Mess",
                "Student Activity Center",
                "Sports Complex",
                "Other / Not Sure",
              ];
              const fetchedTypes = (data?.locationTypes || []).map(
                (t) => t.type_name || t.name,
              );
              const allTypesList = Array.from(
                new Set([...canonicalTypes, ...fetchedTypes]),
              );
              return allTypesList.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ));
            })()}
          </Select>

          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Who can submit complaints at this location?
            </label>
            <Select
              value={editPublicComplaintAccess}
              onChange={(e) => setEditPublicComplaintAccess(e.target.value)}
            >
              <option value="everyone">
                Option A: Allow complaints from everyone
              </option>
              <option value="location_only">
                Option B: Allow complaints only from their location
              </option>
            </Select>
            <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
              {editPublicComplaintAccess === "location_only"
                ? "Restricted: Only eligible students belonging to or residing in this location can submit complaints."
                : "Open: Any authenticated student eligible to report complaints can submit an issue for this location."}
            </p>
          </div>

          <CentralDepartmentSelector
            allDepts={allDepts}
            selectedIds={editDeptIds}
            setSelectedIds={setEditDeptIds}
          />

          <div className="mt-6 flex justify-end gap-3">
            <Button
              type="button"
              variant="subtle"
              onClick={() => setEditTarget(null)}
            >
              Cancel
            </Button>
            <Button type="submit" variant="primary" className="font-bold px-6">
              Save Changes
            </Button>
          </div>
        </form>
      </Modal>

      <Modal
        open={!!deleteTarget}
        title="Delete Location?"
        onClose={() => setDeleteTarget(null)}
      >
        <div className="text-sm text-slate-600 leading-normal">
          This action cannot be undone. To permanently delete the location{" "}
          <strong>{deleteTarget?.name}</strong>, type <strong>DELETE</strong> in
          the box below:
        </div>
        <input
          type="text"
          className="mt-4 h-11 w-full rounded-xl border border-slate-200 px-3 text-xs outline-none focus:border-red-500"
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

      <Modal
        open={!!deleteDependencyError}
        title="Cannot Delete Location"
        onClose={() => setDeleteDependencyError("")}
      >
        <div className="text-sm text-slate-600 leading-normal">
          {deleteDependencyError}
        </div>
        <div className="mt-6 flex justify-end gap-3">
          <Button variant="subtle" onClick={() => setDeleteDependencyError("")}>
            Cancel
          </Button>
          <Button variant="primary" onClick={handleArchiveFromError}>
            Archive Location Instead
          </Button>
        </div>
      </Modal>

      <BulkImportModal
        isOpen={showBulkImport}
        onClose={() => setShowBulkImport(false)}
        type="locations"
        onSuccess={() => {
          reload();
          setMessage("Locations imported successfully.");
        }}
      />
    </>
  );
}
