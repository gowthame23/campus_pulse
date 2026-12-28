// Panels shared by the Admin and Manager dashboards. Only the titles, the
// list length and the default reassignment reason differ between the two.
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { Megaphone, Bell, Clock, UserCheck } from "lucide-react";
import Button from "../Button.jsx";
import Badge from "../Badge.jsx";
import Modal from "../Modal.jsx";
import Textarea from "../Textarea.jsx";
import { complaintService } from "../../services/complaintService.js";
import { formatDate } from "../../utils/dateFormatter.js";
import { getStatusTone } from "../../utils/statusColor.js";

export const listStagger = {
  hidden: {},
  show: { transition: { staggerChildren: 0.05 } },
};
export const listItem = {
  hidden: { opacity: 0, y: 8 },
  show: { opacity: 1, y: 0 },
};

const KNOWN_LOCATIONS = {
  LOC_HOSTEL_A: "Hostel Block A",
  LOC_HOSTEL_B: "Hostel Block B",
  LOC_HOSTEL_C: "Hostel Block C",
  LOC_ACADEMIC: "Academic Block",
  LOC_MESS: "Mess Hall",
  LOC_SAC: "Student Activity Center",
  LOC_SPORTS: "Sports Complex",
  LOC_OTHER: "Other Campus Location",
};

// Readable name for a location id: the loaded location list first, then the
// seeded ids, then "LOC_SOME_PLACE" -> "Some Place".
export const getLocationName = (locId, locations = []) => {
  if (!locId) return "";
  const match = (locations || []).find(
    (l) => l.location_id === locId || l.name === locId,
  );
  if (match && match.name) return match.name;
  const idStr = String(locId).trim();
  if (KNOWN_LOCATIONS[idStr]) return KNOWN_LOCATIONS[idStr];
  if (idStr.startsWith("LOC_")) {
    return idStr
      .replace(/^LOC_/, "")
      .replace(/_/g, " ")
      .toLowerCase()
      .replace(/\b\w/g, (c) => c.toUpperCase());
  }
  return idStr;
};

export function AnnouncementsPanel({ title, announcements }) {
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between pb-2 border-b border-slate-200/80 dark:border-slate-800/80">
        <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100 flex items-center gap-1.5">
          <Megaphone className="h-3.5 w-3.5 text-amber-500" />
          {title}
        </h2>
        <Link
          to="/announcements"
          className="text-xs font-medium text-primary hover:underline"
        >
          View All
        </Link>
      </div>

      {announcements.length === 0 ? (
        <p className="text-xs text-slate-400 dark:text-slate-500 py-4 text-center">
          No active announcements today.
        </p>
      ) : (
        <motion.div
          className="space-y-2.5"
          initial="hidden"
          animate="show"
          variants={listStagger}
        >
          {announcements.slice(0, 3).map((a) => (
            <motion.div
              key={a.announcement_id || a.id}
              variants={listItem}
              whileHover={{ y: -2 }}
              className="p-3 rounded-xl bg-white dark:bg-[#101726] border border-slate-200/80 dark:border-slate-800/80 text-xs shadow-2xs space-y-1"
            >
              <div className="flex items-center justify-between gap-2 font-medium text-slate-900 dark:text-slate-100">
                <span className="truncate">{a.title}</span>
                <Badge tone={a.priority === "Critical" ? "danger" : "warning"}>
                  {a.priority || "Normal"}
                </Badge>
              </div>
              <p className="text-slate-500 dark:text-slate-400 line-clamp-2 text-[11px] leading-relaxed">
                {a.content || a.description}
              </p>
              <div className="text-[10px] text-slate-400 dark:text-slate-500 pt-1 flex items-center gap-1">
                <Clock className="h-3 w-3" />
                {formatDate(a.created_at)}
              </div>
            </motion.div>
          ))}
        </motion.div>
      )}
    </div>
  );
}

export function ActivityAlertsPanel({ title, notifications }) {
  const navigate = useNavigate();
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between pb-2 border-b border-slate-200/80 dark:border-slate-800/80">
        <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100 flex items-center gap-1.5">
          <Bell className="h-3.5 w-3.5 text-primary" />
          {title}
        </h2>
        <Link
          to="/notifications"
          className="text-xs font-medium text-primary hover:underline"
        >
          View All
        </Link>
      </div>

      {notifications.length === 0 ? (
        <p className="text-xs text-slate-400 dark:text-slate-500 py-4 text-center">
          No recent activity.
        </p>
      ) : (
        <motion.div
          className="space-y-2"
          initial="hidden"
          animate="show"
          variants={listStagger}
        >
          {notifications.slice(0, 4).map((n) => (
            <motion.div
              key={n.notification_id || n.id}
              variants={listItem}
              whileHover={{ y: -2 }}
              onClick={() => {
                if (n.reference_id && n.reference_type === "Complaint") {
                  navigate(`/complaints/${n.reference_id}`);
                } else {
                  navigate("/notifications");
                }
              }}
              className="flex items-start justify-between gap-2 p-2.5 rounded-xl bg-white dark:bg-[#101726] border border-slate-200/70 dark:border-slate-800/80 hover:border-slate-300 dark:hover:border-slate-700 cursor-pointer transition-colors text-xs"
            >
              <div className="space-y-0.5 min-w-0 pr-1">
                <div className="font-medium text-slate-800 dark:text-slate-200 truncate">
                  {n.title || n.message}
                </div>
                <div className="text-[11px] text-slate-400 dark:text-slate-500 line-clamp-1">
                  {n.message}
                </div>
              </div>
              <span className="text-[10px] text-slate-400 shrink-0">
                {formatDate(n.created_at)}
              </span>
            </motion.div>
          ))}
        </motion.div>
      )}
    </div>
  );
}

// Open complaints with their current assignee and a Reassign button.
export function ComplaintOwnershipPanel({
  title,
  complaints,
  locations,
  limit,
  onReassign,
}) {
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between pb-2 border-b border-slate-200/80 dark:border-slate-800/80">
        <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100 flex items-center gap-1.5">
          <UserCheck className="h-3.5 w-3.5 text-blue-600" />
          {title}
        </h2>
        <Link
          to="/complaints"
          className="text-xs font-medium text-primary hover:underline"
        >
          All Tickets
        </Link>
      </div>

      {complaints.length === 0 ? (
        <p className="text-xs text-slate-400 py-4 text-center">
          All campus complaints are resolved.
        </p>
      ) : (
        <motion.div
          className="space-y-2 max-h-96 overflow-y-auto pr-1"
          initial="hidden"
          animate="show"
          variants={listStagger}
        >
          {complaints.slice(0, limit).map((c) => (
            <motion.div
              key={c.complaint_id}
              variants={listItem}
              whileHover={{ y: -2 }}
              className="p-3 rounded-xl bg-white dark:bg-[#101726] border border-slate-200/70 dark:border-slate-800/80 text-xs flex items-center justify-between gap-3"
            >
              <div className="min-w-0 space-y-1">
                <div className="flex items-center gap-2">
                  <Link
                    to={`/complaints/${c.complaint_id}`}
                    className="font-bold text-slate-900 dark:text-slate-100 hover:text-primary transition-colors truncate"
                  >
                    {c.title}
                  </Link>
                  <Badge tone={getStatusTone(c.status)}>{c.status}</Badge>
                </div>

                <div className="flex flex-wrap items-center gap-2 text-[11px] text-slate-400">
                  <span>{getLocationName(c.location_id, locations)}</span>
                  <span>•</span>
                  <span className="font-semibold text-slate-700 dark:text-slate-300">
                    {c.assigned_to_name || c.assigned_to || "Unassigned"}
                  </span>
                </div>
              </div>

              <Button
                size="xs"
                variant="outline"
                onClick={() => onReassign(c)}
                className="shrink-0 text-[11px]"
              >
                Reassign
              </Button>
            </motion.div>
          ))}
        </motion.div>
      )}
    </div>
  );
}

// Reassign one complaint to another coordinator. Rendered only while a
// complaint is selected, so its form state starts fresh for each complaint.
export function ReassignComplaintModal({
  complaint,
  coordinators,
  defaultReason,
  onClose,
  onDone,
}) {
  const [coordinatorId, setCoordinatorId] = useState(
    complaint.assigned_to || "",
  );
  const [reason, setReason] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!coordinatorId) return;
    setSubmitting(true);
    try {
      await complaintService.assign(
        complaint.complaint_id,
        coordinatorId,
        reason.trim() || defaultReason,
      );
      onDone(
        "success",
        `Complaint ${complaint.complaint_id} reassigned successfully.`,
      );
      onClose();
    } catch (err) {
      onDone(
        "danger",
        err.response?.data?.detail || "Failed to reassign complaint.",
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal
      isOpen={true}
      onClose={onClose}
      title={`Reassign Complaint: ${complaint.complaint_id}`}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900 text-xs space-y-1">
          <div className="font-bold text-slate-800 dark:text-slate-200">
            {complaint.title}
          </div>
          <div className="text-slate-500">
            Current Assignee:{" "}
            {complaint.assigned_to_name || complaint.assigned_to || "Unassigned"}
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
            Assign to Coordinator
          </label>
          <select
            value={coordinatorId}
            onChange={(e) => setCoordinatorId(e.target.value)}
            className="w-full h-10 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 text-xs text-slate-800 dark:text-slate-100 outline-none focus:border-primary"
            required
          >
            <option value="">-- Choose Coordinator --</option>
            {coordinators.map((coord) => (
              <option key={coord.user_id} value={coord.user_id}>
                {coord.name} ({coord.email})
              </option>
            ))}
          </select>
        </div>

        <Textarea
          label="Reason for Reassignment"
          value={reason}
          onChange={(e) => setReason(e.target.value)}
          placeholder="e.g. Workload balancing, specialized skill requirement..."
          rows={3}
          required
        />

        <div className="flex justify-end gap-2 pt-2 border-t border-slate-100 dark:border-slate-800">
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button
            type="submit"
            variant="primary"
            disabled={!coordinatorId || submitting}
          >
            {submitting ? "Reassigning..." : "Confirm Reassignment"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
