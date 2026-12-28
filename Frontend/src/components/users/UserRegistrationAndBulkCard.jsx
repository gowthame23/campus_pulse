import {
  CheckCheck,
  CheckCircle,
  ChevronDown,
  ChevronUp,
  Copy,
  Download,
  Eye,
  EyeOff,
  FileSpreadsheet,
  Upload,
  User,
} from "lucide-react";
import Button from "../Button.jsx";
import Card from "../Card.jsx";
import Input from "../Input.jsx";
import Select from "../Select.jsx";
import { ROLES } from "../../utils/constants.js";

export default function UserRegistrationAndBulkCard({
  currentUser,
  data,
  activeCategoryTab,
  isRegisterOpen,
  setIsRegisterOpen,
  register,
  handleSubmit,
  watch,
  errors,
  isSubmitting,
  onSubmit,
  showPassword,
  setShowPassword,
  showConfirmPassword,
  setShowConfirmPassword,
  allowedRoles,
  setShowStaffImportModal,
  handleDownloadTemplate,
  handleCsvImport,
  importAcademicYear,
  setImportAcademicYear,
  importYear,
  setImportYear,
  yearOptions,
  importLocationId,
  setImportLocationId,
  updateExisting,
  setUpdateExisting,
  csvFile,
  setCsvFile,
  importing,
  importReport,
  handleExportImportCredentials,
  copiedLinkIndex,
  setCopiedLinkIndex,
}) {
  return (
    <>
      {/* Creation form wrapped in Card */}
      <Card>
        <div
          className={`flex justify-between items-center cursor-pointer select-none group ${
            isRegisterOpen ? "mb-4" : ""
          }`}
          onClick={() => setIsRegisterOpen((prev) => !prev)}
        >
          <div>
            <h2 className="text-lg font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
              <User className="h-5 w-5 text-primary" />
              {activeCategoryTab === "students" && "Register Student Account"}
              {activeCategoryTab === "supervisors" &&
                "Register App Manager or Warden"}
              {activeCategoryTab === "staff" && "Register Coordinator"}
              {activeCategoryTab === "all" && "Register New Account"}
            </h2>
            <p className="text-xs font-medium text-slate-500 dark:text-slate-400 mt-1">
              {activeCategoryTab === "students" &&
                "Create a new student resident account for hostel and academic services."}
              {activeCategoryTab === "supervisors" &&
                "Create an operational supervisor account to manage campus locations and hostels."}
              {activeCategoryTab === "staff" &&
                "Create an employee account for department complaints and maintenance operations."}
              {activeCategoryTab === "all" &&
                "Create a new institutional user account manually for Campus Pulse."}
            </p>
          </div>

          <button
            type="button"
            className="p-2 rounded-lg text-slate-400 group-hover:text-slate-600 dark:group-hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors focus:outline-none"
            aria-label={
              isRegisterOpen
                ? "Collapse registration form"
                : "Open registration form"
            }
            title={
              isRegisterOpen
                ? "Click to collapse form"
                : "Click to open registration form"
            }
          >
            {isRegisterOpen ? (
              <ChevronUp className="h-5 w-5 text-primary" />
            ) : (
              <ChevronDown className="h-5 w-5" />
            )}
          </button>
        </div>

        {isRegisterOpen && (
          <>
            <hr className="border-slate-100 dark:border-slate-800 my-4" />

            <form
              className="grid gap-5 md:grid-cols-2 lg:grid-cols-4"
              onSubmit={handleSubmit(onSubmit)}
            >
              <Input
                label="Full Name"
                placeholder="John Doe"
                error={errors.name?.message}
                {...register("name", { required: "Name is required." })}
              />
              <Input
                label="Email Address"
                type="email"
                placeholder="johndoe@campus.edu"
                error={errors.email?.message}
                {...register("email", { required: "Email is required." })}
              />

              {/* Temporary Password with Eye Show/Hide Toggle */}
              <div className="relative">
                <Input
                  label="Temporary Password"
                  type={showPassword ? "text" : "password"}
                  placeholder="••••••••"
                  className="pr-10"
                  error={errors.password?.message}
                  {...register("password", {
                    required: "Temporary password is required.",
                    minLength: {
                      value: 8,
                      message: "Use at least 8 characters.",
                    },
                  })}
                />
                <button
                  type="button"
                  className="absolute right-3.5 top-[38px] text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 focus:outline-none transition-colors"
                  onClick={(e) => {
                    e.stopPropagation();
                    setShowPassword((prev) => !prev);
                  }}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? (
                    <EyeOff className="h-4.5 w-4.5" />
                  ) : (
                    <Eye className="h-4.5 w-4.5" />
                  )}
                </button>
              </div>

              {/* Confirm Temporary Password with Eye Show/Hide Toggle */}
              <div className="relative">
                <Input
                  label="Confirm Temporary Password"
                  type={showConfirmPassword ? "text" : "password"}
                  placeholder="••••••••"
                  className="pr-10"
                  error={errors.confirmPassword?.message}
                  {...register("confirmPassword", {
                    required: "Please confirm temporary password.",
                    validate: (val) =>
                      val === watch("password") || "Passwords do not match.",
                  })}
                />
                <button
                  type="button"
                  className="absolute right-3.5 top-[38px] text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 focus:outline-none transition-colors"
                  onClick={(e) => {
                    e.stopPropagation();
                    setShowConfirmPassword((prev) => !prev);
                  }}
                  aria-label={
                    showConfirmPassword ? "Hide password" : "Show password"
                  }
                >
                  {showConfirmPassword ? (
                    <EyeOff className="h-4.5 w-4.5" />
                  ) : (
                    <Eye className="h-4.5 w-4.5" />
                  )}
                </button>
              </div>

              <Select label="Role" {...register("role")}>
                {allowedRoles.map((item) => (
                  <option key={item.value} value={item.value}>
                    {item.label}
                  </option>
                ))}
              </Select>

              <div className="flex items-end md:col-span-2 lg:col-span-4">
                <Button
                  type="submit"
                  disabled={isSubmitting}
                  className="font-semibold px-6 w-full lg:w-auto"
                >
                  Create User Account
                </Button>
              </div>
            </form>
          </>
        )}
      </Card>

      {/* Excel / CSV Bulk User Import Card (Available to Administrator & App Manager) */}
      {(currentUser?.role === ROLES.ADMINISTRATOR ||
        currentUser?.role === ROLES.APP_MANAGER) && (
        <Card>
          <div className="mb-4 flex flex-wrap justify-between items-start gap-4">
            <div>
              <h2 className="text-lg font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                <FileSpreadsheet className="h-5 w-5 text-primary" />
                Bulk Import Users (Excel / CSV)
              </h2>
              <p className="text-xs font-medium text-slate-500 dark:text-slate-400 mt-1">
                Upload an Excel (.xlsx / .xls) or CSV spreadsheet to create
                multiple accounts at once.
                <span className="text-primary font-bold ml-1">
                  Temporary passwords will be created automatically for each
                  imported user.
                </span>
              </p>
            </div>
            <div className="flex items-center gap-2 flex-wrap">
              <Button
                variant="primary"
                size="sm"
                onClick={() => setShowStaffImportModal(true)}
                className="h-10 text-xs font-bold flex items-center gap-1.5 bg-indigo-600 hover:bg-indigo-700 text-white"
              >
                <Upload className="h-4 w-4" />
                Bulk Import Staff
              </Button>
              <Button
                variant="subtle"
                size="sm"
                onClick={handleDownloadTemplate}
                className="h-10 text-xs font-bold flex items-center gap-1.5"
              >
                <Download className="h-4 w-4" />
                Download Student Template
              </Button>
            </div>
          </div>

          <hr className="border-slate-100 dark:border-slate-800 my-4" />

          <form onSubmit={handleCsvImport} className="grid gap-4">
            {/* Student Enrollment & Movement Parameters */}
            <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/50 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <div>
                <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1.5">
                  Academic Year
                </label>
                <input
                  type="text"
                  value={importAcademicYear}
                  onChange={(e) => setImportAcademicYear(e.target.value)}
                  placeholder="e.g. 2024-2025"
                  className="h-10 w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary"
                />
              </div>

              <div>
                <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1.5">
                  Current Year
                </label>
                <select
                  value={importYear}
                  onChange={(e) => setImportYear(e.target.value)}
                  className="h-10 w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary"
                >
                  {yearOptions.map((yr) => (
                    <option key={yr} value={yr}>
                      Year {yr}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1.5">
                  Assigned Location / Hostel
                </label>
                <select
                  value={importLocationId}
                  onChange={(e) => setImportLocationId(e.target.value)}
                  className="h-10 w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary"
                >
                  <option value="">Default (From CSV)</option>
                  {(data?.locations || []).map((loc) => (
                    <option key={loc.location_id} value={loc.location_id}>
                      {loc.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="sm:col-span-2 lg:col-span-3 pt-1">
                <label className="inline-flex items-center gap-2 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={updateExisting}
                    onChange={(e) => setUpdateExisting(e.target.checked)}
                    className="rounded border-slate-300 text-primary focus:ring-primary h-4 w-4"
                  />
                  <span className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                    Enable Student Movement (Update existing students&apos; year
                    and location instead of rejecting as duplicate)
                  </span>
                </label>
              </div>
            </div>

            <div className="flex flex-wrap items-end gap-4">
              <div className="flex-1 min-w-[240px]">
                <label className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 block mb-2">
                  Select Excel or CSV File (.xlsx, .xls, .csv)
                </label>
                <input
                  type="file"
                  accept=".csv, .xlsx, .xls"
                  onChange={(e) => setCsvFile(e.target.files[0])}
                  className="h-12 w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-4 py-2.5 text-sm font-medium text-slate-800 dark:text-slate-100 outline-none"
                />
              </div>
              <Button
                type="submit"
                disabled={importing || !csvFile}
                className="font-semibold px-6 h-12 flex items-center gap-2"
              >
                <Upload className="h-4 w-4" />
                {importing ? "Importing Accounts..." : "Upload & Import Users"}
              </Button>
            </div>
          </form>

          {/* Import Report with Passwords & Credentials Export */}
          {importReport && (
            <div className="mt-6 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-850 p-5 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-3 mb-4 border-b border-slate-200 dark:border-slate-800 pb-3">
                <div>
                  <h3 className="font-bold text-slate-900 dark:text-slate-100 text-sm flex items-center gap-2">
                    <CheckCircle className="h-4 w-4 text-emerald-500" />
                    Bulk Import Execution Report
                  </h3>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                    Processed{" "}
                    {importReport.total_rows ||
                      importReport.report?.length ||
                      0}{" "}
                    rows from file
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="rounded-lg bg-emerald-50 dark:bg-emerald-950/40 px-3 py-1 text-emerald-600 dark:text-emerald-400 font-bold border border-emerald-200 dark:border-emerald-900">
                    ✓{" "}
                    {importReport.success_count ||
                      importReport.imported_count ||
                      0}{" "}
                    Successful
                  </span>
                  <span className="rounded-lg bg-rose-50 dark:bg-rose-950/40 px-3 py-1 text-rose-600 dark:text-rose-400 font-bold border border-rose-200 dark:border-rose-900">
                    ✗ {importReport.failed_count || 0} Failed
                  </span>
                  {(importReport.success_count > 0 ||
                    importReport.imported_count > 0) && (
                    <Button
                      variant="subtle"
                      size="sm"
                      onClick={() =>
                        handleExportImportCredentials(importReport)
                      }
                      className="!h-8 text-xs font-bold text-primary"
                    >
                      <Download className="h-3.5 w-3.5 mr-1" />
                      Export Credentials (CSV)
                    </Button>
                  )}
                </div>
              </div>

              {/* Imported Accounts Table */}
              {importReport.report &&
                importReport.report.filter((r) => r.status === "Success")
                  .length > 0 && (
                  <div className="mb-4">
                    <h4 className="font-bold text-slate-800 dark:text-slate-200 mb-2 uppercase tracking-wider text-[10px]">
                      Processed Accounts & Generated Credentials:
                    </h4>
                    <div className="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
                      <table className="w-full text-left border-collapse">
                        <thead>
                          <tr className="border-b border-slate-200 dark:border-slate-800 bg-slate-100/50 dark:bg-slate-800/50 font-bold text-slate-600 dark:text-slate-300">
                            <th className="p-2.5">Row</th>
                            <th className="p-2.5">Name</th>
                            <th className="p-2.5">Email</th>
                            <th className="p-2.5">Role</th>
                            <th className="p-2.5">Action</th>
                            <th className="p-2.5">
                              Temporary Password / Activation
                            </th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100 dark:divide-slate-800 font-medium text-slate-700 dark:text-slate-300">
                          {importReport.report
                            .filter((r) => r.status === "Success")
                            .map((item, idx) => (
                              <tr
                                key={idx}
                                className="hover:bg-slate-50 dark:hover:bg-slate-800/40"
                              >
                                <td className="p-2.5 text-slate-400">
                                  #{item.row_index}
                                </td>
                                <td className="p-2.5 font-semibold text-slate-900 dark:text-slate-100">
                                  {item.name}
                                </td>
                                <td className="p-2.5">{item.email}</td>
                                <td className="p-2.5 capitalize">
                                  {item.role?.replace("_", " ")}
                                </td>
                                <td className="p-2.5">
                                  <span
                                    className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                                      item.action === "updated"
                                        ? "bg-amber-100 dark:bg-amber-950/40 text-amber-700 dark:text-amber-400 border border-amber-200 dark:border-amber-900"
                                        : "bg-emerald-100 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-900"
                                    }`}
                                  >
                                    {item.action === "updated"
                                      ? "Updated / Moved"
                                      : "Created"}
                                  </span>
                                </td>
                                <td className="p-2.5">
                                  <div className="flex flex-wrap items-center gap-2">
                                    {item.temporary_password && (
                                      <span className="font-mono bg-slate-100 dark:bg-slate-800 px-2 py-0.5 rounded text-primary font-bold border border-slate-200 dark:border-slate-700">
                                        {item.temporary_password}
                                      </span>
                                    )}
                                    {item.activation_link && (
                                      <button
                                        type="button"
                                        onClick={() => {
                                          navigator.clipboard.writeText(
                                            item.activation_link,
                                          );
                                          setCopiedLinkIndex(idx);
                                          setTimeout(
                                            () => setCopiedLinkIndex(null),
                                            2000,
                                          );
                                        }}
                                        className="inline-flex items-center gap-1 text-[11px] font-semibold text-sky-600 dark:text-indigo-400 hover:underline px-2 py-0.5 rounded bg-sky-50 dark:bg-sky-950/40 border border-indigo-200 dark:border-indigo-900"
                                        title={item.activation_link}
                                      >
                                        {copiedLinkIndex === idx ? (
                                          <>
                                            <CheckCheck className="h-3 w-3 text-emerald-500" />
                                            <span>Copied!</span>
                                          </>
                                        ) : (
                                          <>
                                            <Copy className="h-3 w-3" />
                                            <span>Copy Activation Link</span>
                                          </>
                                        )}
                                      </button>
                                    )}
                                  </div>
                                </td>
                              </tr>
                            ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

              {/* Failed Rows Log */}
              {importReport.report &&
                importReport.report.filter((r) => r.status === "Failed")
                  .length > 0 && (
                  <div className="mt-3 max-h-40 overflow-y-auto rounded-lg border border-red-200 dark:border-red-900 bg-red-50/50 dark:bg-red-950/20 p-3">
                    <span className="font-bold text-red-600 dark:text-red-400 block mb-1">
                      Failed Rows Log:
                    </span>
                    {importReport.report
                      .filter((r) => r.status === "Failed")
                      .map((fail, index) => (
                        <div
                          key={index}
                          className="text-red-700 dark:text-red-300 text-[11px] mb-1"
                        >
                          <strong>
                            Row #{fail.row_index} (
                            {fail.name || fail.identifier}):
                          </strong>{" "}
                          {fail.reason}
                        </div>
                      ))}
                  </div>
                )}
            </div>
          )}
        </Card>
      )}
    </>
  );
}
