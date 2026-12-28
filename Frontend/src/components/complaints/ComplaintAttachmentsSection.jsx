import { AlertTriangle, Clock, Plus, Trash2 } from "lucide-react";
import { formatDate } from "../../utils/dateFormatter.js";

export default function ComplaintAttachmentsSection({
  attachments,
  attachmentUrls,
  user,
  complaint,
  canUploadAttachments,
  uploadingFile,
  handleAttachmentUpload,
  handleAttachmentDelete,
  uploadCategory,
  setUploadCategory,
}) {
  const beforeRepairAttachments = attachments.filter(
    (a) => a.category === "Before Repair",
  );
  const additionalAttachments = attachments.filter(
    (a) => a.category === "Additional",
  );
  const afterRepairAttachments = attachments.filter(
    (a) => a.category === "After Repair",
  );

  const renderAttachmentCard = (att) => {
    const isOwner = att.uploaded_by === user?.user_id;
    const canDelete =
      isOwner &&
      user?.role?.toLowerCase() === "student" &&
      complaint?.status?.toLowerCase() === "submitted";
    const imgSrc = attachmentUrls[att.attachment_id];

    return (
      <div
        key={att.attachment_id}
        className="relative group rounded-xl overflow-hidden border border-slate-200 dark:border-slate-800 shadow-2xs aspect-square bg-slate-100 dark:bg-slate-900 flex flex-col justify-between"
      >
        <a
          href={imgSrc}
          target="_blank"
          rel="noreferrer"
          className="w-full h-full block"
        >
          <img
            src={imgSrc}
            alt={att.original_filename}
            className="h-full w-full object-cover group-hover:scale-105 transition-transform duration-200"
          />
        </a>

        {Array.isArray(att.flags) && att.flags.length > 0 && (
          <div className="absolute top-1.5 left-1.5 z-10 flex flex-col gap-1 pointer-events-none">
            {att.flags.includes("REUSED") && (
              <span
                className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-md text-[10px] font-bold bg-amber-500 text-white shadow-xs backdrop-blur-xs"
                title="Duplicate photo detected across complaints (SHA-256 match)"
              >
                <AlertTriangle className="h-3 w-3" /> Reused Image
              </span>
            )}
            {att.flags.includes("OLDER_THAN_JOB") && (
              <span
                className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-md text-[10px] font-bold bg-rose-500 text-white shadow-xs backdrop-blur-xs"
                title="EXIF capture date pre-dates complaint start time"
              >
                <Clock className="h-3 w-3" /> Pre-dates Job
              </span>
            )}
          </div>
        )}

        <div className="absolute inset-0 bg-slate-900/70 opacity-0 group-hover:opacity-100 transition-opacity duration-200 flex flex-col justify-end p-2 text-[10px] text-white font-medium pointer-events-none">
          <div className="truncate font-bold mb-0.5">
            {att.original_filename}
          </div>
          <div className="text-slate-300">
            By: {att.uploaded_by} ({att.uploader_role})
          </div>
          <div className="text-slate-300">{formatDate(att.uploaded_at)}</div>
        </div>

        {canDelete && (
          <button
            onClick={() => handleAttachmentDelete(att.attachment_id)}
            className="absolute top-1.5 right-1.5 bg-rose-600 hover:bg-rose-700 text-white rounded-lg p-1 transition-colors shadow-2xs z-10 cursor-pointer"
            title="Delete Image"
          >
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        )}
      </div>
    );
  };

  return (
    <div className="mt-5 border-t border-slate-100 dark:border-slate-800/80 pt-4">
      <div className="flex items-center justify-between mb-2">
        <dt className="text-[10px] font-semibold text-slate-400 dark:text-slate-500 uppercase tracking-wider">
          Photo Evidence ({attachments.length})
        </dt>
        {canUploadAttachments && attachments.length === 0 && (
          <label className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 hover:bg-slate-50 dark:hover:bg-slate-700 text-xs font-semibold text-primary cursor-pointer shadow-2xs">
            <Plus className="h-3 w-3" />
            <span>{uploadingFile ? "Uploading..." : "Add Photos"}</span>
            <input
              type="file"
              multiple
              onChange={handleAttachmentUpload}
              disabled={uploadingFile}
              accept=".jpg,.jpeg,.png,.pdf"
              className="hidden"
            />
          </label>
        )}
      </div>

      {attachments.length === 0 ? (
        <dd className="text-xs text-slate-400 italic py-0.5">
          No photos attached
        </dd>
      ) : (
        <div className="grid gap-5">
          {beforeRepairAttachments.length > 0 && (
            <div>
              <h4 className="text-xs font-semibold text-slate-700 dark:text-slate-300 mb-2 flex items-center gap-1.5">
                <span className="h-1.5 w-1.5 rounded-full bg-amber-500" />
                Before Repair ({beforeRepairAttachments.length})
              </h4>
              <div className="grid gap-3 grid-cols-2 sm:grid-cols-4">
                {beforeRepairAttachments.map(renderAttachmentCard)}
              </div>
            </div>
          )}

          {additionalAttachments.length > 0 && (
            <div>
              <h4 className="text-xs font-semibold text-slate-700 dark:text-slate-300 mb-2 flex items-center gap-1.5">
                <span className="h-1.5 w-1.5 rounded-full bg-blue-500" />
                Additional Evidence ({additionalAttachments.length})
              </h4>
              <div className="grid gap-3 grid-cols-2 sm:grid-cols-4">
                {additionalAttachments.map(renderAttachmentCard)}
              </div>
            </div>
          )}

          {afterRepairAttachments.length > 0 && (
            <div>
              <h4 className="text-xs font-semibold text-slate-700 dark:text-slate-300 mb-2 flex items-center gap-1.5">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
                After Repair ({afterRepairAttachments.length})
              </h4>
              <div className="grid gap-3 grid-cols-2 sm:grid-cols-4">
                {afterRepairAttachments.map(renderAttachmentCard)}
              </div>
            </div>
          )}
        </div>
      )}

      {canUploadAttachments &&
        attachments.length > 0 &&
        attachments.length < 20 && (
          <div className="mt-4 border-t border-slate-100 dark:border-slate-800/80 pt-3 flex flex-wrap items-center gap-3">
            {user?.role?.toLowerCase() === "coordinator" && (
              <div className="flex items-center gap-2">
                <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">
                  Category:
                </span>
                <select
                  className="text-xs font-semibold text-slate-700 dark:text-slate-200 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg px-2.5 py-1.5 outline-none"
                  value={uploadCategory}
                  onChange={(e) => setUploadCategory(e.target.value)}
                >
                  <option value="Before Repair">Before Repair</option>
                  <option value="After Repair">After Repair</option>
                </select>
              </div>
            )}

            <label className="inline-flex items-center justify-center border border-slate-300 dark:border-slate-700 rounded-xl px-3 py-1.5 bg-white dark:bg-slate-800 hover:bg-slate-50 dark:hover:bg-slate-700 hover:border-primary cursor-pointer transition-colors text-xs font-semibold text-slate-700 dark:text-slate-200 gap-1.5 shadow-2xs">
              <Plus className="h-3.5 w-3.5 text-slate-500 dark:text-slate-400" />
              {uploadingFile ? "Uploading..." : "Add Attachments"}
              <input
                type="file"
                multiple
                onChange={handleAttachmentUpload}
                disabled={uploadingFile}
                accept=".jpg,.jpeg,.png,.pdf"
                className="hidden"
              />
            </label>
            <span className="text-[10px] text-slate-400 font-medium">
              Max 5 per upload. JPG/PNG/PDF, max 5MB.
            </span>
          </div>
        )}
    </div>
  );
}
