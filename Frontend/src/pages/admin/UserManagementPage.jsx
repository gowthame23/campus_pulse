import { useMemo } from "react";
import Card from "../../components/Card.jsx";
import EmptyState from "../../components/EmptyState.jsx";
import Loader from "../../components/Loader.jsx";
import PageHeader from "../../components/PageHeader.jsx";
import Table from "../../components/Table.jsx";
import Toast from "../../components/Toast.jsx";
import { useUserManagement } from "../../hooks/useUserManagement.js";
import { getUserTableColumns } from "../../components/users/userTableColumns.jsx";
import UserRegistrationAndBulkCard from "../../components/users/UserRegistrationAndBulkCard.jsx";
import UserFilterToolbar from "../../components/users/UserFilterToolbar.jsx";
import UserMultiLocationModal from "../../components/users/UserMultiLocationModal.jsx";
import UserDeptAndLocationModals from "../../components/users/UserDeptAndLocationModals.jsx";
import UserRecycleBinAndAccountModals from "../../components/users/UserRecycleBinAndAccountModals.jsx";

export default function UserManagementPage() {
  const mgmt = useUserManagement();
  const {
    navigate,
    currentUser,
    data,
    loading,
    fetchError,
    reload,
    query,
    setQuery,
    statusFilter,
    setStatusFilter,
    roleFilter,
    setRoleFilter,
    message,
    setMessage,
    error,
    setError,
    isRegisterOpen,
    setIsRegisterOpen,
    locationFilter,
    setLocationFilter,
    deptFilter,
    setDeptFilter,
    yearFilter,
    setYearFilter,
    editLocationUser,
    setEditLocationUser,
    selectedLocationId,
    setSelectedLocationId,
    savingLocation,
    handleSaveLocation,
    showRecycleBin,
    setShowRecycleBin,
    recycleBinUsers,
    loadingRecycleBin,
    loadRecycleBin,
    handleRestoreUser,
    showPassword,
    setShowPassword,
    showConfirmPassword,
    setShowConfirmPassword,
    statusModalUser,
    setStatusModalUser,
    selectedLifecycleStatus,
    setSelectedLifecycleStatus,
    savingStatus,
    handleUpdateStudentStatus,
    editNameUser,
    setEditNameUser,
    editNameValue,
    setEditNameValue,
    nameModalError,
    savingName,
    openEditNameModal,
    handleSaveName,
    editRespUser,
    setEditRespUser,
    selectedRespRole,
    setSelectedRespRole,
    selectedCoordType,
    setSelectedCoordType,
    selectedCoordDeptId,
    setSelectedCoordDeptId,
    savingResp,
    respModalError,
    openEditResponsibilityModal,
    handleSaveResponsibility,
    confirmAction,
    setConfirmAction,
    activeCategoryTab,
    register,
    handleSubmit,
    watch,
    errors,
    isSubmitting,
    CATEGORY_TABS,
    categoryCounts,
    handleCategoryTabChange,
    allowedRoles,
    yearOptions,
    activeRoleTab,
    setActiveRoleTab,
    roleTabs,
    getRoleCount,
    users,
    handleClearFilters,
    handleExportUsers,
    onSubmit,
    handleToggleStatus,
    handleResetPassword,
    handleForceDelete,
    manageLocationsUser,
    setManageLocationsUser,
    selectedLocationsList,
    savingAssignedLocations,
    modalLocationQuery,
    setModalLocationQuery,
    modalFilterStatus,
    setModalFilterStatus,
    openManageLocationsModal,
    locationAllotmentInfo,
    reallocatedFromOthers,
    countSelf,
    countOther,
    countUnassigned,
    displayedModalLocations,
    handleToggleLocationItem,
    handleSelectAllLocations,
    handleSelectUnallottedOnly,
    handleClearAllLocations,
    handleSaveAssignedLocations,
    manageEmployeeUser,
    setManageEmployeeUser,
    selectedDeptIdsList,
    savingEmployeeDepts,
    deptSearchQuery,
    setDeptSearchQuery,
    deptFilterTab,
    setDeptFilterTab,
    modalError,
    setModalError,
    openManageEmployeeModal,
    handleToggleDeptItem,
    handleSelectAllDepts,
    handleClearAllDepts,
    handleSaveEmployeeDepartments,
    displayedDepartments,
    csvFile,
    setCsvFile,
    importReport,
    importing,
    importAcademicYear,
    setImportAcademicYear,
    importYear,
    setImportYear,
    importLocationId,
    setImportLocationId,
    updateExisting,
    setUpdateExisting,
    showStaffImportModal,
    setShowStaffImportModal,
    slipData,
    setSlipData,
    copiedLinkIndex,
    setCopiedLinkIndex,
    handleDownloadTemplate,
    handleCsvImport,
    handleExportImportCredentials,
  } = mgmt;

  const columns = useMemo(
    () =>
      getUserTableColumns({
        activeCategoryTab,
        currentUser,
        data,
        navigate,
        setStatusModalUser,
        setSelectedLifecycleStatus,
        setSlipData,
        setError,
        handleToggleStatus,
        handleResetPassword,
        handleForceDelete,
        setEditLocationUser,
        setSelectedLocationId,
        openManageLocationsModal,
        openEditNameModal,
        openEditResponsibilityModal,
        openManageEmployeeModal,
      }),
    [activeCategoryTab, currentUser, data],
  );

  return (
    <div className="grid gap-8">
      {/* Page Title & Breadcrumbs */}
      <div>
        <nav className="flex items-center gap-1.5 text-xs font-semibold text-slate-500 mb-2">
          <span>Dashboard</span>
          <span>&gt;</span>
          <span className="text-slate-800 dark:text-slate-200 font-bold">
            Users
          </span>
        </nav>
        <PageHeader
          title="User Management"
          description="Manage registered users, configure settings, upload import lists, and reset password credentials."
        />
      </div>

      <Toast message={message} tone="success" onClose={() => setMessage("")} />
      <Toast message={error} tone="danger" onClose={() => setError("")} />

      {/* Top-Level User Category Navigation Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {CATEGORY_TABS.map((tab) => {
          const isSelected = activeCategoryTab === tab.key;
          const count = categoryCounts[tab.key] || 0;
          const IconComponent = tab.icon;

          return (
            <button
              key={tab.key}
              type="button"
              onClick={() => handleCategoryTabChange(tab.key)}
              className={`flex items-start justify-between p-4 rounded-2xl border text-left transition-all duration-200 cursor-pointer ${
                isSelected
                  ? "bg-white dark:bg-slate-900 border-primary shadow-md ring-2 ring-primary/20 scale-[1.01]"
                  : "bg-white/80 dark:bg-slate-900/60 border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700 hover:bg-white dark:hover:bg-slate-900 shadow-2xs"
              }`}
            >
              <div className="flex items-center gap-3">
                <div
                  className={`p-2.5 rounded-xl transition-colors ${
                    isSelected
                      ? "bg-primary text-white shadow-xs"
                      : "bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400"
                  }`}
                >
                  <IconComponent className="h-5 w-5" />
                </div>
                <div>
                  <h3
                    className={`text-sm font-bold ${
                      isSelected
                        ? "text-primary dark:text-primary"
                        : "text-slate-800 dark:text-slate-200"
                    }`}
                  >
                    {tab.label}
                  </h3>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400 font-medium">
                    {tab.subLabel}
                  </p>
                </div>
              </div>
              <span
                className={`px-2.5 py-0.5 rounded-full text-xs font-bold ${
                  isSelected
                    ? "bg-primary/10 text-primary font-bold"
                    : "bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400"
                }`}
              >
                {count}
              </span>
            </button>
          );
        })}
      </div>

      <UserRegistrationAndBulkCard
        currentUser={currentUser}
        data={data}
        activeCategoryTab={activeCategoryTab}
        isRegisterOpen={isRegisterOpen}
        setIsRegisterOpen={setIsRegisterOpen}
        register={register}
        handleSubmit={handleSubmit}
        watch={watch}
        errors={errors}
        isSubmitting={isSubmitting}
        onSubmit={onSubmit}
        showPassword={showPassword}
        setShowPassword={setShowPassword}
        showConfirmPassword={showConfirmPassword}
        setShowConfirmPassword={setShowConfirmPassword}
        allowedRoles={allowedRoles}
        setShowStaffImportModal={setShowStaffImportModal}
        handleDownloadTemplate={handleDownloadTemplate}
        handleCsvImport={handleCsvImport}
        importAcademicYear={importAcademicYear}
        setImportAcademicYear={setImportAcademicYear}
        importYear={importYear}
        setImportYear={setImportYear}
        yearOptions={yearOptions}
        importLocationId={importLocationId}
        setImportLocationId={setImportLocationId}
        updateExisting={updateExisting}
        setUpdateExisting={setUpdateExisting}
        csvFile={csvFile}
        setCsvFile={setCsvFile}
        importing={importing}
        importReport={importReport}
        handleExportImportCredentials={handleExportImportCredentials}
        copiedLinkIndex={copiedLinkIndex}
        setCopiedLinkIndex={setCopiedLinkIndex}
      />

      <Card>
        <UserFilterToolbar
          currentUser={currentUser}
          data={data}
          navigate={navigate}
          activeCategoryTab={activeCategoryTab}
          query={query}
          setQuery={setQuery}
          yearFilter={yearFilter}
          setYearFilter={setYearFilter}
          locationFilter={locationFilter}
          setLocationFilter={setLocationFilter}
          statusFilter={statusFilter}
          setStatusFilter={setStatusFilter}
          roleFilter={roleFilter}
          setRoleFilter={setRoleFilter}
          deptFilter={deptFilter}
          setDeptFilter={setDeptFilter}
          activeRoleTab={activeRoleTab}
          setActiveRoleTab={setActiveRoleTab}
          roleTabs={roleTabs}
          getRoleCount={getRoleCount}
          setShowStaffImportModal={setShowStaffImportModal}
          handleClearFilters={handleClearFilters}
          handleExportUsers={handleExportUsers}
          loadRecycleBin={loadRecycleBin}
          setShowRecycleBin={setShowRecycleBin}
        />

        {fetchError && (
          <div className="mb-4 rounded-xl border border-red-200 dark:border-red-900 bg-red-50 dark:bg-red-950/30 p-4 text-xs font-semibold text-red-700 dark:text-red-300">
            {fetchError}
          </div>
        )}

        {loading && <Loader label="Loading registered users" />}

        {!loading && users.length === 0 && (
          <EmptyState
            title="No Matching Users Found"
            description="Try changing your search query, role tab, location, department, or status filter."
          />
        )}

        {!loading && users.length > 0 && (
          <div>
            <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 mb-3">
              Showing{" "}
              <span className="font-bold text-slate-800 dark:text-slate-200">
                {users.length}
              </span>{" "}
              of{" "}
              <span className="font-bold text-slate-800 dark:text-slate-200">
                {(data?.users || []).length}
              </span>{" "}
              registered users
            </p>
            <Table
              columns={columns}
              rows={users}
              getRowKey={(row) => row.user_id}
              pageSize={10}
            />
          </div>
        )}
      </Card>

      <UserMultiLocationModal
        data={data}
        manageLocationsUser={manageLocationsUser}
        setManageLocationsUser={setManageLocationsUser}
        selectedLocationsList={selectedLocationsList}
        reallocatedFromOthers={reallocatedFromOthers}
        modalLocationQuery={modalLocationQuery}
        setModalLocationQuery={setModalLocationQuery}
        modalFilterStatus={modalFilterStatus}
        setModalFilterStatus={setModalFilterStatus}
        countSelf={countSelf}
        countOther={countOther}
        countUnassigned={countUnassigned}
        handleSelectAllLocations={handleSelectAllLocations}
        handleSelectUnallottedOnly={handleSelectUnallottedOnly}
        handleClearAllLocations={handleClearAllLocations}
        displayedModalLocations={displayedModalLocations}
        locationAllotmentInfo={locationAllotmentInfo}
        handleToggleLocationItem={handleToggleLocationItem}
        handleSaveAssignedLocations={handleSaveAssignedLocations}
        savingAssignedLocations={savingAssignedLocations}
      />

      <UserDeptAndLocationModals
        data={data}
        editLocationUser={editLocationUser}
        setEditLocationUser={setEditLocationUser}
        selectedLocationId={selectedLocationId}
        setSelectedLocationId={setSelectedLocationId}
        handleSaveLocation={handleSaveLocation}
        savingLocation={savingLocation}
        manageEmployeeUser={manageEmployeeUser}
        setManageEmployeeUser={setManageEmployeeUser}
        modalError={modalError}
        setModalError={setModalError}
        selectedDeptIdsList={selectedDeptIdsList}
        deptSearchQuery={deptSearchQuery}
        setDeptSearchQuery={setDeptSearchQuery}
        deptFilterTab={deptFilterTab}
        setDeptFilterTab={setDeptFilterTab}
        handleSelectAllDepts={handleSelectAllDepts}
        handleClearAllDepts={handleClearAllDepts}
        displayedDepartments={displayedDepartments}
        handleToggleDeptItem={handleToggleDeptItem}
        handleSaveEmployeeDepartments={handleSaveEmployeeDepartments}
        savingEmployeeDepts={savingEmployeeDepts}
      />

      <UserRecycleBinAndAccountModals
        data={data}
        reload={reload}
        setMessage={setMessage}
        showRecycleBin={showRecycleBin}
        setShowRecycleBin={setShowRecycleBin}
        loadingRecycleBin={loadingRecycleBin}
        recycleBinUsers={recycleBinUsers}
        handleRestoreUser={handleRestoreUser}
        statusModalUser={statusModalUser}
        setStatusModalUser={setStatusModalUser}
        selectedLifecycleStatus={selectedLifecycleStatus}
        setSelectedLifecycleStatus={setSelectedLifecycleStatus}
        handleUpdateStudentStatus={handleUpdateStudentStatus}
        savingStatus={savingStatus}
        confirmAction={confirmAction}
        setConfirmAction={setConfirmAction}
        showStaffImportModal={showStaffImportModal}
        setShowStaffImportModal={setShowStaffImportModal}
        slipData={slipData}
        setSlipData={setSlipData}
        editNameUser={editNameUser}
        setEditNameUser={setEditNameUser}
        nameModalError={nameModalError}
        editNameValue={editNameValue}
        setEditNameValue={setEditNameValue}
        handleSaveName={handleSaveName}
        savingName={savingName}
        editRespUser={editRespUser}
        setEditRespUser={setEditRespUser}
        respModalError={respModalError}
        selectedRespRole={selectedRespRole}
        setSelectedRespRole={setSelectedRespRole}
        selectedCoordType={selectedCoordType}
        setSelectedCoordType={setSelectedCoordType}
        selectedCoordDeptId={selectedCoordDeptId}
        setSelectedCoordDeptId={setSelectedCoordDeptId}
        handleSaveResponsibility={handleSaveResponsibility}
        savingResp={savingResp}
      />
    </div>
  );
}
