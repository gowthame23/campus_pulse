import { FileText, MapPin } from "lucide-react";
import Card from "../Card.jsx";
import ComplaintAttachmentsSection from "./ComplaintAttachmentsSection.jsx";
import ComplaintDiscussionSection from "./ComplaintDiscussionSection.jsx";
import { formatDate } from "../../utils/dateFormatter.js";

export default function ComplaintDetailsLeftColumn(props) {
  const {
    complaint,
    department,
    location,
    t,
  } = props;

  return (
    <div className="grid gap-6">
      <Card>
        <h2 className="text-sm font-bold text-slate-900 dark:text-slate-100 mb-4 flex items-center gap-2 uppercase tracking-wider text-xs">
          <FileText className="h-4 w-4 text-primary" />
          Complaint Overview
        </h2>
        <div className="grid grid-cols-2 gap-2 text-xs">
          <div className="p-2 rounded-lg bg-slate-50 dark:bg-slate-900/50 border border-slate-100 dark:border-slate-800">
            <span className="text-[10px] font-semibold text-slate-400 block uppercase">
              Department
            </span>
            <span className="font-semibold text-slate-800 dark:text-slate-200 mt-0.5 block truncate">
              {department?.name ||
                complaint.department_name ||
                complaint.department_id}
            </span>
          </div>
          <div className="p-2 rounded-lg bg-slate-50 dark:bg-slate-900/50 border border-slate-100 dark:border-slate-800">
            <span className="text-[10px] font-semibold text-slate-400 block uppercase">
              Location
            </span>
            <span className="font-semibold text-slate-800 dark:text-slate-200 mt-0.5 block truncate">
              {location?.name ||
                complaint.location_name ||
                complaint.location_id}
            </span>
          </div>
          <div className="p-2 rounded-lg bg-slate-50 dark:bg-slate-900/50 border border-slate-100 dark:border-slate-800">
            <span className="text-[10px] font-semibold text-slate-400 block uppercase">
              Category
            </span>
            <span className="font-semibold text-slate-800 dark:text-slate-200 mt-0.5 block truncate">
              {complaint.category ||
                complaint.complaint_type ||
                "General Issue"}
            </span>
          </div>
          <div className="p-2 rounded-lg bg-slate-50 dark:bg-slate-900/50 border border-slate-100 dark:border-slate-800">
            <span className="text-[10px] font-semibold text-slate-400 block uppercase">
              Date Filed
            </span>
            <span className="font-semibold text-slate-800 dark:text-slate-200 mt-0.5 block truncate">
              {formatDate(complaint.created_at)}
            </span>
          </div>
          {complaint.exact_spot && (
            <div className="col-span-2 p-2 rounded-lg bg-amber-50/70 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 flex items-center gap-2">
              <MapPin className="h-3.5 w-3.5 text-amber-600 shrink-0" />
              <span className="text-[11px] font-bold text-amber-800 dark:text-amber-300">
                Spot:
              </span>
              <span className="text-[11px] font-semibold text-slate-800 dark:text-slate-100 truncate">
                {complaint.exact_spot}
              </span>
            </div>
          )}
        </div>

        <div className="mt-5 border-t border-slate-100 dark:border-slate-800/80 pt-4">
          <div className="flex items-center justify-between mb-2 flex-wrap gap-2">
            <dt className="text-[10px] font-semibold text-slate-400 dark:text-slate-500 uppercase tracking-wider">
              {t("description") || "Problem Description"}
            </dt>
          </div>

          <dd className="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-800/40 p-4 text-sm text-slate-800 dark:text-slate-200 leading-relaxed font-normal whitespace-pre-wrap">
            {complaint.description}
          </dd>
        </div>

        <ComplaintAttachmentsSection {...props} />

        {complaint.resolution_notes && (
          <div className="mt-5 border-t border-slate-100 dark:border-slate-800/80 pt-4">
            <dt className="text-[10px] font-semibold text-slate-400 dark:text-slate-500 uppercase tracking-wider mb-2">
              Resolution Summary & Staff Notes
            </dt>
            <dd className="rounded-xl border border-emerald-200 dark:border-emerald-900/50 bg-emerald-50/50 dark:bg-emerald-950/20 p-4 text-sm text-emerald-900 dark:text-emerald-200 leading-relaxed font-medium">
              {complaint.resolution_notes}
            </dd>
          </div>
        )}
      </Card>

      <ComplaintDiscussionSection {...props} />
    </div>
  );
}
