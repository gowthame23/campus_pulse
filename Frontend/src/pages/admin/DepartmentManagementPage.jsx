import {
  PlusCircle,
  RotateCw,
  AlertTriangle,
  Network,
  Layers,
  MapPin,
} from "lucide-react";
import Button from "../../components/Button.jsx";
import Card from "../../components/Card.jsx";
import Input from "../../components/Input.jsx";
import Loader from "../../components/Loader.jsx";
import PageHeader from "../../components/PageHeader.jsx";
import Toast from "../../components/Toast.jsx";
import { useDepartmentManagement } from "../../hooks/useDepartmentManagement.js";
import { createDepartmentTableColumns } from "../../components/departments/departmentTableColumns.jsx";
import DepartmentEscalationSettingsCard from "../../components/departments/DepartmentEscalationSettingsCard.jsx";
import DepartmentHierarchyView from "../../components/departments/DepartmentHierarchyView.jsx";
import DepartmentManagementModals from "../../components/departments/DepartmentManagementModals.jsx";
import DepartmentTimingsModal from "../../components/departments/DepartmentTimingsModal.jsx";

export default function DepartmentManagementPage() {
  const mgmt = useDepartmentManagement();
  const {
    navigate,
    isAdmin,
    isAppManager,
    data,
    loading,
    reload,
    message,
    setMessage,
    error,
    setError,
    showArchived,
    setShowArchived,
    selectedLocation,
    setSelectedLocation,
    viewMode,
    setViewMode,
    expandedLocations,
    setExpandedLocations,
    toggleLocationExpand,
    expandAllLocations,
    collapseAllLocations,
    slaDeptId,
    setSlaDeptId,
    slaLoading,
    slaSaving,
    isEscalationOpen,
    setIsEscalationOpen,
    slaConfig,
    setSlaConfig,
    handleSaveSlaConfig,
    register,
    handleSubmit,
    errors,
    isSubmitting,
    createDepartment,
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
    startEdit,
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
    openWorkforceModal,
    deleteTarget,
    setDeleteTarget,
    deleteInput,
    setDeleteInput,
    deleteDependencyError,
    setDeleteDependencyError,
    startDelete,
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
    openAssignCoordsModal,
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
    openEditCategoriesModal,
    handleLocationChangeInModal,
    handleAddCategoryItem,
    handleRemoveCategoryItem,
    handleSaveCategories,
    timingModalDept,
    setTimingModalDept,
    timingModalLoading,
    timingModalSaving,
    timingModalError,
    timingModalConfig,
    setTimingModalConfig,
    openTimingsModal,
    handleSaveTimingModal,
    archiveDepartment,
    restoreDepartment,
    filteredDepartments,
  } = mgmt;

  const { mappingGridColumns, columns } = createDepartmentTableColumns({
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
  });

  return (
    <div className="grid gap-8">
      {/* Page Title & Breadcrumbs */}
      <div>
        <nav className="flex items-center gap-1.5 text-xs font-semibold text-slate-500 mb-2">
          <span>Dashboard</span>
          <span>&gt;</span>
          <span className="text-slate-800 dark:text-slate-200 font-bold">
            Departments
          </span>
        </nav>
        <PageHeader
          title="Department Configuration"
          description="Configure campus-wide department profiles, operating location assignments, resolution SLAs, and coordinators."
        />
      </div>

      <Toast message={message} tone="success" onClose={() => setMessage("")} />
      <Toast message={error} tone="danger" onClose={() => setError("")} />

      {/* Coverage Gaps Alert Panel */}
      {data?.coverageGaps?.unassigned_pairs?.length > 0 && (
        <div className="p-4 rounded-xl border border-amber-300 dark:border-amber-800 bg-amber-50 dark:bg-amber-950/40 text-amber-900 dark:text-amber-200 shadow-xs space-y-3">
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <div className="p-2 rounded-lg bg-amber-200/80 dark:bg-amber-900/60 text-amber-800 dark:text-amber-300 shrink-0">
                <AlertTriangle className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-sm font-bold">
                  Coverage gaps: {data.coverageGaps.unassigned_pairs.length}{" "}
                  department/location pair
                  {data.coverageGaps.unassigned_pairs.length === 1
                    ? ""
                    : "s"}{" "}
                  have no coordinator assigned.
                </h3>
                <p className="text-xs text-amber-800/80 dark:text-amber-300/80 mt-0.5">
                  Complaints filed in these areas cannot be auto-routed and will
                  sit in the unassigned queue. Assign coordinators using the
                  mapping grid below.
                </p>
              </div>
            </div>
            <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-amber-200/80 dark:bg-amber-900 text-amber-900 dark:text-amber-100 shrink-0">
              {data.coverageGaps.unassigned_pairs.length} Gaps
            </span>
          </div>

          <div className="flex flex-wrap gap-2 pt-1">
            {data.coverageGaps.unassigned_pairs.map((gap, idx) => (
              <span
                key={idx}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold bg-white dark:bg-slate-900 border border-amber-300/80 dark:border-amber-700 text-slate-800 dark:text-slate-200"
              >
                <MapPin className="h-3 w-3 text-amber-600 shrink-0" />
                <span className="font-bold">{gap.department_name}</span>
                <span className="text-slate-400">@</span>
                <span>{gap.location_name}</span>
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Register form card */}
      <Card>
        <div className="mb-4">
          <h2 className="text-lg font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
            <PlusCircle className="h-5 w-5 text-primary" />
            Configure New Central Department
          </h2>
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400 mt-1">
            Create a campus-wide reusable department entity and associate it
            with operating locations.
          </p>
        </div>

        <hr className="border-slate-100 dark:border-slate-800 my-4" />

        <form
          className="grid gap-5 md:grid-cols-2 lg:grid-cols-4"
          onSubmit={handleSubmit(createDepartment)}
        >
          <Input
            label="Department Name"
            placeholder="Electrical"
            error={errors.name?.message}
            {...register("name", { required: "Department name is required." })}
          />
          <Input
            label="Description (Optional)"
            placeholder="Campus-wide electrical maintenance, repairs, fixtures"
            {...register("description")}
          />
          <Input
            label="SLA Resolution Days"
            type="number"
            min="1"
            placeholder="3"
            error={errors.sla_days?.message}
            {...register("sla_days", { required: "SLA is required." })}
          />
          <Input
            label="Complaint Types (comma separated)"
            placeholder="Door, Window, Chair"
            error={errors.complaint_types?.message}
            {...register("complaint_types", {
              required: "At least one type is required.",
            })}
          />

          <div className="flex items-end lg:col-span-4">
            <Button
              type="submit"
              disabled={isSubmitting}
              className="font-semibold px-6 w-full lg:w-auto"
            >
              Create Department
            </Button>
          </div>
        </form>
      </Card>

      <DepartmentEscalationSettingsCard
        data={data}
        isAdmin={isAdmin}
        isEscalationOpen={isEscalationOpen}
        setIsEscalationOpen={setIsEscalationOpen}
        slaDeptId={slaDeptId}
        setSlaDeptId={setSlaDeptId}
        slaLoading={slaLoading}
        slaSaving={slaSaving}
        slaConfig={slaConfig}
        setSlaConfig={setSlaConfig}
        handleSaveSlaConfig={handleSaveSlaConfig}
        navigate={navigate}
      />

      <Card>
        {/* Toolbar: Location Filter Dropdown + Show Archived Checkbox + Refresh */}
        <div className="flex flex-wrap items-center justify-between gap-3 my-2">
          {/* Location Dropdown Filter */}
          <div className="flex items-center gap-2 flex-1 min-w-[260px]">
            <label className="text-xs font-bold text-slate-700 dark:text-slate-300 shrink-0">
              📍 Filter by Location:
            </label>
            <select
              value={selectedLocation}
              onChange={(e) => setSelectedLocation(e.target.value)}
              className="h-10 w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary shadow-xs cursor-pointer"
            >
              <option value="">All Locations Overview</option>
              {(data?.locations || []).map((loc) => (
                <option key={loc.location_id} value={loc.location_id}>
                  {loc.name}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-3 shrink-0 flex-wrap">
            {/* View Mode Toggle */}
            <div className="flex items-center p-1 bg-slate-100 dark:bg-slate-800 rounded-xl text-xs font-semibold">
              <button
                type="button"
                onClick={() => setViewMode("grid")}
                className={`px-3 py-1.5 rounded-lg transition-colors cursor-pointer flex items-center gap-1.5 ${
                  viewMode === "grid"
                    ? "bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 shadow-xs"
                    : "text-slate-600 dark:text-slate-400 hover:text-slate-900"
                }`}
              >
                <Network className="h-3.5 w-3.5" />
                Mapping Grid
              </button>
              <button
                type="button"
                onClick={() => setViewMode("hierarchy")}
                className={`px-3 py-1.5 rounded-lg transition-colors cursor-pointer flex items-center gap-1.5 ${
                  viewMode === "hierarchy"
                    ? "bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 shadow-xs"
                    : "text-slate-600 dark:text-slate-400 hover:text-slate-900"
                }`}
              >
                <Layers className="h-3.5 w-3.5" />
                Grouped by Location
              </button>
            </div>

            {/* Show Archived Checkbox */}
            <label className="flex items-center gap-2 cursor-pointer select-none px-2 shrink-0">
              <input
                type="checkbox"
                checked={showArchived}
                onChange={(e) => setShowArchived(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-primary focus:ring-primary"
              />
              <span className="text-xs font-bold text-slate-600 dark:text-slate-300">
                Archived
              </span>
            </label>

            {/* Refresh Button */}
            <Button
              variant="subtle"
              size="sm"
              onClick={reload}
              className="h-10 px-3.5 rounded-xl text-xs font-bold shrink-0"
            >
              <RotateCw className="h-4 w-4 mr-1.5 shrink-0" />
              Refresh
            </Button>
          </div>
        </div>
      </Card>

      {loading && (
        <Loader
          label="Loading location hierarchy and departments"
          variant="skeleton"
        />
      )}

      <DepartmentHierarchyView
        data={data}
        loading={loading}
        viewMode={viewMode}
        showArchived={showArchived}
        selectedLocation={selectedLocation}
        setSelectedLocation={setSelectedLocation}
        expandedLocations={expandedLocations}
        setExpandedLocations={setExpandedLocations}
        toggleLocationExpand={toggleLocationExpand}
        expandAllLocations={expandAllLocations}
        collapseAllLocations={collapseAllLocations}
        filteredDepartments={filteredDepartments}
        mappingGridColumns={mappingGridColumns}
        columns={columns}
      />

      <DepartmentManagementModals
        data={data}
        isAdmin={isAdmin}
        isAppManager={isAppManager}
        editTarget={editTarget}
        setEditTarget={setEditTarget}
        editName={editName}
        setEditName={setEditName}
        editDescription={editDescription}
        setEditDescription={setEditDescription}
        editSla={editSla}
        setEditSla={setEditSla}
        editComplaintTypes={editComplaintTypes}
        setEditComplaintTypes={setEditComplaintTypes}
        handleEditSubmit={handleEditSubmit}
        viewLocationsTarget={viewLocationsTarget}
        setViewLocationsTarget={setViewLocationsTarget}
        modalLocationIds={modalLocationIds}
        setModalLocationIds={setModalLocationIds}
        locModalSaving={locModalSaving}
        handleSaveLocationsModal={handleSaveLocationsModal}
        viewWorkforceTarget={viewWorkforceTarget}
        setViewWorkforceTarget={setViewWorkforceTarget}
        eligibleStaff={eligibleStaff}
        eligibleStaffLoading={eligibleStaffLoading}
        deleteTarget={deleteTarget}
        setDeleteTarget={setDeleteTarget}
        deleteInput={deleteInput}
        setDeleteInput={setDeleteInput}
        deleteDependencyError={deleteDependencyError}
        setDeleteDependencyError={setDeleteDependencyError}
        handleDelete={handleDelete}
        handleArchiveFromError={handleArchiveFromError}
        assignCoordsTarget={assignCoordsTarget}
        setAssignCoordsTarget={setAssignCoordsTarget}
        eligibleCoords={eligibleCoords}
        eligibleCoordsLoading={eligibleCoordsLoading}
        c1Selected={c1Selected}
        setC1Selected={setC1Selected}
        c2Selected={c2Selected}
        setC2Selected={setC2Selected}
        savingCoords={savingCoords}
        coordsModalError={coordsModalError}
        handleSaveCoordinators={handleSaveCoordinators}
        viewCategoriesTarget={viewCategoriesTarget}
        setViewCategoriesTarget={setViewCategoriesTarget}
        categoryModalDept={categoryModalDept}
        setCategoryModalDept={setCategoryModalDept}
        categoryList={categoryList}
        newCategoryInput={newCategoryInput}
        setNewCategoryInput={setNewCategoryInput}
        categoryPriorities={categoryPriorities}
        setCategoryPriorities={setCategoryPriorities}
        modalLocationId={modalLocationId}
        categoryModalSaving={categoryModalSaving}
        categoryPriorityEnabled={categoryPriorityEnabled}
        handleLocationChangeInModal={handleLocationChangeInModal}
        handleAddCategoryItem={handleAddCategoryItem}
        handleRemoveCategoryItem={handleRemoveCategoryItem}
        handleSaveCategories={handleSaveCategories}
      />

      <DepartmentTimingsModal
        timingModalDept={timingModalDept}
        setTimingModalDept={setTimingModalDept}
        timingModalError={timingModalError}
        timingModalLoading={timingModalLoading}
        timingModalConfig={timingModalConfig}
        setTimingModalConfig={setTimingModalConfig}
        timingModalSaving={timingModalSaving}
        handleSaveTimingModal={handleSaveTimingModal}
        isAdmin={isAdmin}
      />
    </div>
  );
}
