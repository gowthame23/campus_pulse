import { Camera, Upload, X } from "lucide-react";
import Modal from "../Modal.jsx";

export function CreateComplaintAttachmentsStep({
  galleryInputRef,
  cameraInputRef,
  handleFileChange,
  filePreviews,
  removeFile,
  showUrlInput,
  setShowUrlInput,
  register,
}) {
  return (
    <div>
      <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1.5">
        Step 6 — Upload Photos / Attachments (Optional)
      </label>

      <input
        type="file"
        ref={galleryInputRef}
        accept="image/jpeg,image/png,image/jpg,application/pdf"
        multiple
        className="hidden"
        onChange={handleFileChange}
      />
      <input
        type="file"
        ref={cameraInputRef}
        accept="image/*"
        capture="environment"
        className="hidden"
        onChange={handleFileChange}
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-3">
        <button
          type="button"
          onClick={() => galleryInputRef.current?.click()}
          className="flex items-center justify-center gap-2 rounded-xl border border-dashed border-slate-300 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800/40 p-3 text-xs font-bold text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 hover:border-primary transition-all cursor-pointer"
        >
          <Upload className="h-4 w-4 text-primary" />
          Choose from Gallery / Files
        </button>

        <button
          type="button"
          onClick={() => cameraInputRef.current?.click()}
          className="flex items-center justify-center gap-2 rounded-xl border border-dashed border-slate-300 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800/40 p-3 text-xs font-bold text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 hover:border-primary transition-all cursor-pointer"
        >
          <Camera className="h-4 w-4 text-primary" />
          Take Photo with Camera
        </button>
      </div>

      {filePreviews.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mb-3">
          {filePreviews.map((preview, idx) => (
            <div
              key={idx}
              className="relative group rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 p-2 shadow-xs flex flex-col items-center"
            >
              <img
                src={preview.url}
                alt={preview.name}
                className="h-20 w-full object-cover rounded-lg mb-1.5"
              />
              <span className="text-[10px] font-semibold text-slate-700 dark:text-slate-200 truncate w-full text-center">
                {preview.name}
              </span>
              <span className="text-[9px] text-slate-400 dark:text-slate-500">
                {preview.size}
              </span>
              <button
                type="button"
                onClick={() => removeFile(idx)}
                className="absolute -top-1.5 -right-1.5 rounded-full bg-rose-600 p-1 text-white shadow-md hover:bg-rose-700 transition-colors cursor-pointer"
                title="Remove photo"
              >
                <X className="h-3 w-3" />
              </button>
            </div>
          ))}
        </div>
      )}

      <div className="text-right">
        <button
          type="button"
          onClick={() => setShowUrlInput(!showUrlInput)}
          className="text-[11px] font-semibold text-primary hover:underline cursor-pointer"
        >
          {showUrlInput ? "Hide Photo URL field" : "+ Or paste image URL"}
        </button>
      </div>

      {showUrlInput && (
        <input
          type="text"
          placeholder="https://example.com/photo.jpg or image link"
          className="mt-2 h-10 w-full rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 px-3.5 text-xs font-medium text-slate-900 dark:text-slate-100 outline-none focus:border-primary focus:ring-1 focus:ring-primary"
          {...register("attachment_url")}
        />
      )}
    </div>
  );
}

export function AffectedStudentModal({
  affectedModalComplaint,
  onClose,
  affectedInfo,
  setAffectedInfo,
  onSubmit,
}) {
  if (!affectedModalComplaint) return null;
  return (
    <Modal isOpen={true} onClose={onClose} title="I'm Also Affected">
      <div className="space-y-4">
        <p className="text-xs text-slate-600">
          Linking your report to <strong>{affectedModalComplaint.title}</strong>{" "}
          will increase the affected student count automatically instead of
          creating a duplicate ticket.
        </p>
        <div>
          <label className="block text-xs font-bold text-slate-700 mb-1">
            Additional Information (Optional)
          </label>
          <textarea
            value={affectedInfo}
            onChange={(e) => setAffectedInfo(e.target.value)}
            placeholder="e.g. Same issue in my room A-204 as well..."
            className="w-full rounded-xl border border-slate-300 p-2.5 text-xs"
            rows={3}
          />
        </div>
        <div className="flex justify-end gap-2 pt-2">
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={onSubmit}
            className="rounded-xl bg-primary px-4 py-2 text-xs font-semibold text-white shadow-sm hover:bg-primary/90"
          >
            Submit Affected Report
          </button>
        </div>
      </div>
    </Modal>
  );
}
