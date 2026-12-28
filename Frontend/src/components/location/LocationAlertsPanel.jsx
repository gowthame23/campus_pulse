import {
  AlertCircle,
  AlertTriangle,
  Clock,
  Image as ImageIcon,
} from "lucide-react";
import Button from "../Button.jsx";

export default function LocationAlertsPanel({
  overdueComplaints,
  blockedTooLongComplaints,
  unclaimedComplaints,
  photoSkipComplaints,
  navigate,
}) {
  if (
    overdueComplaints.length === 0 &&
    blockedTooLongComplaints.length === 0 &&
    unclaimedComplaints.length === 0 &&
    photoSkipComplaints.length === 0
  ) {
    return null;
  }

  return (
    <div className="space-y-2">
      {overdueComplaints.length > 0 && (
        <div className="p-3 rounded-xl border border-rose-200 dark:border-rose-900 bg-rose-50/70 dark:bg-rose-950/30 text-rose-900 dark:text-rose-200 text-xs font-semibold flex items-center justify-between">
          <span className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-rose-600 shrink-0" />
            ⚠️ {overdueComplaints.length} overdue complaint(s) breaching
            resolution turnaround target!
          </span>
          <Button
            size="sm"
            variant="outline"
            onClick={() =>
              navigate("/complaints", { state: { sla: "Overdue" } })
            }
            className="text-[11px] py-1"
          >
            View Overdue
          </Button>
        </div>
      )}
      {blockedTooLongComplaints.length > 0 && (
        <div className="p-3 rounded-xl border border-amber-200 dark:border-amber-900 bg-amber-50/70 dark:bg-amber-950/30 text-amber-900 dark:text-amber-200 text-xs font-semibold flex items-center justify-between">
          <span className="flex items-center gap-2">
            <Clock className="h-4 w-4 text-amber-600 shrink-0" />
            ⚠️ {blockedTooLongComplaints.length} complaint(s) waiting for parts
            for &gt;72 hours without resolution.
          </span>
          <Button
            size="sm"
            variant="outline"
            onClick={() =>
              navigate("/complaints", {
                state: { status: "Waiting for Parts" },
              })
            }
            className="text-[11px] py-1"
          >
            Inspect Blocked
          </Button>
        </div>
      )}
      {unclaimedComplaints.length > 0 && (
        <div className="p-3 rounded-xl border border-blue-200 dark:border-blue-900 bg-blue-50/70 dark:bg-blue-950/30 text-blue-900 dark:text-blue-200 text-xs font-semibold flex items-center justify-between">
          <span className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 text-blue-600 shrink-0" />
            ⚠️ {unclaimedComplaints.length} complaint(s) went unclaimed past
            acceptance deadline.
          </span>
          <Button
            size="sm"
            variant="outline"
            onClick={() =>
              navigate("/complaints", { state: { status: "unassigned" } })
            }
            className="text-[11px] py-1"
          >
            Review Unclaimed
          </Button>
        </div>
      )}
      {photoSkipComplaints.length > 0 && (
        <div className="p-3 rounded-xl border border-amber-200 dark:border-amber-900 bg-amber-50/70 dark:bg-amber-950/30 text-amber-900 dark:text-amber-200 text-xs font-semibold flex items-center justify-between">
          <span className="flex items-center gap-2">
            <ImageIcon className="h-4 w-4 text-amber-600 shrink-0" />
            📸 {photoSkipComplaints.length} complaint(s) with skipped photos or
            active skip streaks.
          </span>
        </div>
      )}
    </div>
  );
}
