import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeft,
  ClipboardCheck,
  Loader2,
} from "lucide-react";
import Button from "../../components/Button.jsx";
import Card from "../../components/Card.jsx";
import Loader from "../../components/Loader.jsx";
import PageHeader from "../../components/PageHeader.jsx";
import Select from "../../components/Select.jsx";
import Textarea from "../../components/Textarea.jsx";
import Toast from "../../components/Toast.jsx";
import {
  AffectedStudentModal,
  CreateComplaintAttachmentsStep,
} from "../../components/student/CreateComplaintAttachmentsStep.jsx";
import CreateComplaintLocationStep from "../../components/student/CreateComplaintLocationStep.jsx";
import { useCreateComplaintForm } from "../../hooks/useCreateComplaintForm.js";

export default function CreateComplaintPage() {
  const {
    user,
    locations,
    loading,
    error,
    setError,
    suggestions,
    affectedModalComplaint,
    setAffectedModalComplaint,
    affectedInfo,
    setAffectedInfo,
    toast,
    setToast,
    filePreviews,
    showUrlInput,
    setShowUrlInput,
    galleryInputRef,
    cameraInputRef,
    locSearch,
    setLocSearch,
    recentPlaceIds,
    outsideHostelConfirmed,
    setOutsideHostelConfirmed,
    register,
    handleSubmit,
    setValue,
    errors,
    isSubmitting,
    selectedDepartmentId,
    locationVal,
    visibilityVal,
    availableDepartments,
    selectedLoc,
    isRestrictedLocationOnly,
    isOutsideHostel,
    groupedLocations,
    availableIssues,
    handleMarkAffectedSubmit,
    handleFileChange,
    removeFile,
    onSubmit,
  } = useCreateComplaintForm();

  return (
    <div className="grid gap-6 max-w-2xl">
      {toast && (
        <Toast
          tone={toast.type}
          message={toast.message}
          onClose={() => setToast(null)}
        />
      )}

      <div>
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-slate-800 transition-colors"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to dashboard
        </Link>
        <PageHeader
          title="Create New Complaint"
          description="Follow the guided workflow to report your issue. Use 'Other / Not Sure' if you are uncertain."
        />
      </div>

      <Card>
        {loading ? (
          <Loader label="Loading complaint form..." variant="skeleton" />
        ) : (
          <form className="grid gap-5" onSubmit={handleSubmit(onSubmit)}>
            <CreateComplaintLocationStep
              recentPlaceIds={recentPlaceIds}
              locations={locations}
              locationVal={locationVal}
              setValue={setValue}
              locSearch={locSearch}
              setLocSearch={setLocSearch}
              errors={errors}
              register={register}
              groupedLocations={groupedLocations}
              isRestrictedLocationOnly={isRestrictedLocationOnly}
              selectedLoc={selectedLoc}
              isOutsideHostel={isOutsideHostel}
              outsideHostelConfirmed={outsideHostelConfirmed}
              setOutsideHostelConfirmed={setOutsideHostelConfirmed}
              user={user}
            />

            <Select
              label="Step 2 — Select Department"
              error={errors.department_id?.message}
              disabled={!locationVal}
              {...register("department_id", {
                required: "Department is required.",
                onChange: () => {
                  setValue("complaint_type", "");
                },
              })}
            >
              <option value="">
                {locationVal ? "Choose Department" : "Select Location First..."}
              </option>
              {availableDepartments.map((dept) => (
                <option key={dept.department_id} value={dept.department_id}>
                  {dept.name}
                </option>
              ))}
            </Select>

            <Select
              label="Step 3 — Select Issue"
              error={errors.complaint_type?.message}
              disabled={!selectedDepartmentId}
              {...register("complaint_type", {
                required: "Issue type is required.",
              })}
            >
              <option value="">
                {selectedDepartmentId
                  ? "Choose Issue"
                  : "Select Department First..."}
              </option>
              {availableIssues.map((issue, idx) => (
                <option key={`${issue}-${idx}`} value={issue}>
                  {issue}
                </option>
              ))}
            </Select>

            <div>
              <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-1.5">
                Step 4 — Visibility
              </label>
              <div className="flex gap-4">
                <label className="flex items-center gap-2 cursor-pointer border rounded-xl p-3 flex-1 border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 hover:bg-slate-50 dark:hover:bg-slate-800/60 transition-colors">
                  <input
                    type="radio"
                    value="Public"
                    {...register("visibility_type")}
                  />
                  <div>
                    <div className="font-bold text-xs text-slate-900 dark:text-slate-100">
                      🌍 Public
                    </div>
                    <div className="text-[10px] text-slate-500 dark:text-slate-400">
                      Visible to campus, duplicate check enabled
                    </div>
                  </div>
                </label>
                <label className="flex items-center gap-2 cursor-pointer border rounded-xl p-3 flex-1 border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 hover:bg-slate-50 dark:hover:bg-slate-800/60 transition-colors">
                  <input
                    type="radio"
                    value="Private"
                    {...register("visibility_type")}
                  />
                  <div>
                    <div className="font-bold text-xs text-slate-900 dark:text-slate-100">
                      🔒 Private
                    </div>
                    <div className="text-[10px] text-slate-500 dark:text-slate-400">
                      Only visible to you and assigned staff
                    </div>
                  </div>
                </label>
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-1.5">
                Step 5 — Complaint Title
              </label>
              <input
                type="text"
                placeholder="Brief summary of the issue (e.g. Power Failure in Room A-204)..."
                className="h-11 w-full rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 px-3.5 text-xs font-medium text-slate-900 dark:text-slate-100 outline-none focus:border-primary focus:ring-1 focus:ring-primary"
                {...register("title", { required: "Title is required." })}
              />
              {errors.title && (
                <p className="mt-1 text-xs text-rose-500 font-medium">
                  {errors.title.message}
                </p>
              )}
            </div>

            {visibilityVal === "Public" && suggestions.length > 0 && (
              <div className="border border-amber-200 bg-amber-50/50 rounded-2xl p-4">
                <div className="flex items-center gap-2 text-amber-800 font-bold text-sm mb-2">
                  <AlertTriangle className="h-5 w-5 text-amber-600" /> ⚠ Similar
                  Complaint Found
                </div>
                <div className="space-y-3">
                  {suggestions.map((s) => (
                    <div
                      key={s.complaint_id}
                      className="bg-white border border-amber-100 rounded-xl p-3 text-xs shadow-xs"
                    >
                      <div className="flex justify-between items-start font-bold text-slate-900">
                        <span>{s.title}</span>
                        <span className="text-amber-700 bg-amber-100 px-2 py-0.5 rounded-full text-[10px]">
                          {s.status}
                        </span>
                      </div>
                      <div className="text-slate-500 mt-1">
                        Location: {s.location_id || "Campus"} • Affected
                        Students: <strong>{s.affected_count || 1}</strong>
                      </div>
                      <div className="mt-3 flex gap-2">
                        <button
                          type="button"
                          onClick={() => setAffectedModalComplaint(s)}
                          className="px-3 py-1.5 bg-primary text-white font-bold rounded-lg text-xs hover:bg-primary/90"
                        >
                          I'm Also Affected
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div>
              <Textarea
                label="Detailed Description"
                placeholder="Provide exact details of the issue so coordinators can fix it quickly..."
                error={errors.description?.message}
                {...register("description", {
                  required: "Description is required.",
                })}
              />
              <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400 flex items-center gap-1">
                <span>💡 Tip:</span> Use the 🎤 on your keyboard to speak
                instead of typing.
              </p>
            </div>

            <div className="flex items-start gap-3 p-3.5 rounded-xl border border-rose-200/80 dark:border-rose-900/40 bg-rose-50/50 dark:bg-rose-950/20">
              <input
                type="checkbox"
                id="is_urgent"
                className="mt-0.5 h-4 w-4 rounded border-rose-300 text-rose-600 focus:ring-rose-500 cursor-pointer"
                {...register("is_urgent")}
              />
              <label
                htmlFor="is_urgent"
                className="text-xs text-rose-900 dark:text-rose-200 cursor-pointer select-none"
              >
                <span className="font-bold block">
                  Mark as Urgent (High Priority)
                </span>
                <span className="text-[11px] text-rose-700/80 dark:text-rose-300/80">
                  Sets priority to High. Check this if the issue poses an
                  immediate safety hazard, power failure, or campus outage.
                </span>
              </label>
            </div>

            <CreateComplaintAttachmentsStep
              galleryInputRef={galleryInputRef}
              cameraInputRef={cameraInputRef}
              handleFileChange={handleFileChange}
              filePreviews={filePreviews}
              removeFile={removeFile}
              showUrlInput={showUrlInput}
              setShowUrlInput={setShowUrlInput}
              register={register}
            />

            {error && (
              <Toast
                message={error}
                tone="danger"
                onClose={() => setError("")}
              />
            )}

            <Button
              type="submit"
              disabled={isSubmitting || isRestrictedLocationOnly}
              className="font-bold py-2.5 flex items-center justify-center gap-1.5"
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Submitting...
                </>
              ) : (
                <>
                  <ClipboardCheck className="h-4.5 w-4.5" />
                  Submit Complaint
                </>
              )}
            </Button>
          </form>
        )}
      </Card>

      <AffectedStudentModal
        affectedModalComplaint={affectedModalComplaint}
        onClose={() => setAffectedModalComplaint(null)}
        affectedInfo={affectedInfo}
        setAffectedInfo={setAffectedInfo}
        onSubmit={handleMarkAffectedSubmit}
      />
    </div>
  );
}
