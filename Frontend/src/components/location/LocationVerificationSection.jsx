import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Check,
  CheckCircle2,
  Edit,
  Image as ImageIcon,
  UserCheck,
  XCircle,
} from "lucide-react";
import Badge from "../Badge.jsx";
import Button from "../Button.jsx";
import { formatDate } from "../../utils/dateFormatter.js";
import { getPriorityTone } from "../../utils/statusColor.js";

const listStagger = {
  hidden: {},
  show: { transition: { staggerChildren: 0.05 } },
};
const listItem = { hidden: { opacity: 0, y: 8 }, show: { opacity: 1, y: 0 } };

export default function LocationVerificationSection({
  user,
  needsMyVerificationComplaints,
  reload,
  setVerifyModalTicket,
  setVerifyNotes,
  setRejectModalTicket,
  setRejectReason,
  handlePhotoMismatch,
  setPriorityModalTicket,
  setNewPriority,
  setPriorityChangeReason,
  navigate,
}) {
  return (
    <div
      id="verification-section"
      className="rounded-xl border border-sky-200/80 dark:border-sky-900/60 bg-white dark:bg-[#111827] shadow-xs overflow-hidden"
    >
      <div className="p-4 sm:p-5 border-b border-sky-100 dark:border-sky-900/40 bg-sky-50/40 dark:bg-sky-950/20 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-xl bg-sky-100 dark:bg-sky-900/50 text-sky-700 dark:text-sky-300">
            <UserCheck className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-sky-950 dark:text-sky-100">
              Needs My Verification ({needsMyVerificationComplaints.length})
            </h2>
            <p className="text-xs text-sky-800/80 dark:text-sky-300/80">
              Complaints marked fixed by coordinators that require your physical
              in-person inspection.
            </p>
          </div>
        </div>
        <Button size="sm" variant="ghost" onClick={reload} className="text-xs">
          Refresh List
        </Button>
      </div>

      <div className="p-5">
        {needsMyVerificationComplaints.length === 0 ? (
          <div className="py-8 text-center text-slate-400 dark:text-slate-500">
            <CheckCircle2 className="h-8 w-8 mx-auto mb-2 text-emerald-500 opacity-80" />
            <p className="text-xs font-semibold text-slate-700 dark:text-slate-300">
              All inspections up to date
            </p>
            <p className="text-[11px] text-slate-400 mt-0.5">
              No tickets are currently pending your in-person verification.
            </p>
          </div>
        ) : (
          <motion.div
            className="space-y-4"
            initial="hidden"
            animate="show"
            variants={listStagger}
          >
            {needsMyVerificationComplaints.map((c) => {
              const isSelfWork =
                user?.user_id === c.assigned_to ||
                user?.email === c.assigned_to ||
                user?.user_id === c.created_by;

              return (
                <motion.div
                  key={c.complaint_id}
                  variants={listItem}
                  whileHover={{ y: -2 }}
                  className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/30 space-y-3 hover:border-purple-300 dark:hover:border-purple-800 transition-colors"
                >
                  <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-2">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <Link
                          to={`/complaints/${c.complaint_id}`}
                          className="text-sm font-bold text-slate-900 dark:text-slate-100 hover:text-primary transition-colors"
                        >
                          {c.title || "Untitled Issue"}
                        </Link>
                        <span className="text-[11px] font-mono px-1.5 py-0.5 rounded bg-slate-200/80 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                          {c.complaint_id}
                        </span>
                        <Badge tone={getPriorityTone(c.priority)}>
                          {c.priority || "Medium"}
                        </Badge>
                        {c.is_spot_check && (
                          <Badge tone="teal">Spot Check (~10%)</Badge>
                        )}
                      </div>
                      <p className="text-xs text-slate-600 dark:text-slate-300 font-medium">
                        <strong>Reported Problem:</strong> {c.description}
                      </p>
                      {c.resolution_notes && (
                        <div className="text-xs text-emerald-800 dark:text-emerald-300 bg-emerald-50 dark:bg-emerald-950/30 p-2.5 rounded-lg border border-emerald-200 dark:border-emerald-900/40 mt-1">
                          <strong>Coordinator Resolution Notes:</strong> "
                          {c.resolution_notes}"
                        </div>
                      )}
                      <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-400 pt-1">
                        <span>
                          Department: {c.department_name || c.department_id}
                        </span>
                        <span>•</span>
                        <span>Fixed by: {c.fixed_by || c.assigned_to}</span>
                        <span>•</span>
                        <span>
                          Completed on:{" "}
                          {c.fixed_at ? formatDate(c.fixed_at) : "Recently"}
                        </span>
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-2 shrink-0 pt-2 sm:pt-0">
                      {isSelfWork ? (
                        <span className="text-xs text-amber-600 dark:text-amber-400 italic font-medium px-2 py-1 bg-amber-50 dark:bg-amber-950/40 rounded-md border border-amber-200">
                          Self-verification guard active
                        </span>
                      ) : (
                        <>
                          <Button
                            size="sm"
                            variant="success"
                            onClick={() => {
                              setVerifyModalTicket(c);
                              setVerifyNotes("");
                            }}
                            className="font-bold text-xs flex items-center gap-1 shadow-2xs"
                          >
                            <Check className="h-3.5 w-3.5" />
                            Verified
                          </Button>
                          <Button
                            size="sm"
                            variant="danger"
                            onClick={() => {
                              setRejectModalTicket(c);
                              setRejectReason("");
                            }}
                            className="font-bold text-xs flex items-center gap-1 shadow-2xs"
                          >
                            <XCircle className="h-3.5 w-3.5" />
                            Not Fixed
                          </Button>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => handlePhotoMismatch(c)}
                            className="font-semibold text-xs flex items-center gap-1 text-amber-700 dark:text-amber-300 border-amber-300 hover:bg-amber-50 dark:hover:bg-amber-950/30"
                          >
                            <ImageIcon className="h-3.5 w-3.5" />
                            Photo doesn't match
                          </Button>
                        </>
                      )}

                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => {
                          setPriorityModalTicket(c);
                          setNewPriority(c.priority || "Medium");
                          setPriorityChangeReason("");
                        }}
                        className="text-xs flex items-center gap-1"
                      >
                        <Edit className="h-3 w-3" />
                        Change Priority
                      </Button>

                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() =>
                          navigate(`/complaints/${c.complaint_id}`)
                        }
                        className="text-xs"
                      >
                        View
                      </Button>
                    </div>
                  </div>
                </motion.div>
              );
            })}
          </motion.div>
        )}
      </div>
    </div>
  );
}
