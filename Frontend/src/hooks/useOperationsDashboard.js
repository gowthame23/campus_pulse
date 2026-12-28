import { useMemo } from "react";
import { useAsyncData } from "./useAsyncData.js";
import { complaintService } from "../services/complaintService.js";
import { announcementService } from "../services/announcementService.js";
import { notificationService } from "../services/notificationService.js";
import { userService } from "../services/userService.js";
import { locationService } from "../services/locationService.js";
import { setupService } from "../services/setupService.js";

const CLOSED_STATUSES = ["Closed", "Closed (Auto Closed)", "Rejected", "Cancelled"];

// Data shared by the Admin and Manager dashboards: complaints, announcements,
// the 5 latest notifications, users, locations and the setup checklist, plus
// the lists both dashboards derive from them. Each request falls back to an
// empty result so one failing service does not blank the whole dashboard.
export function useOperationsDashboard() {
  const {
    data: dashboardData,
    loading,
    error,
    reload,
  } = useAsyncData(async () => {
    const [compRes, ancRes, notifRes, userRes, locRes, setupRes] =
      await Promise.all([
        complaintService.list().catch(() => ({ data: [] })),
        announcementService.list().catch(() => ({ data: [] })),
        notificationService
          .listPaginated({ limit: 5 })
          .then((res) => ({ data: res.data.items }))
          .catch(() => ({ data: [] })),
        userService.list().catch(() => ({ data: [] })),
        locationService.list().catch(() => ({ data: [] })),
        setupService.getChecklist().catch(() => null),
      ]);
    return {
      complaints: compRes.data || [],
      announcements: ancRes.data || [],
      notifications: notifRes.data || [],
      users: userRes.data || [],
      locations: locRes.data || [],
      setupChecklist: setupRes || null,
    };
  });

  const setupGapsCount = useMemo(() => {
    const s = dashboardData?.setupChecklist;
    if (!s || s.is_complete) return 0;
    return (
      (s.uncovered_places?.length || 0) +
      (s.teams_no_backup?.length || 0) +
      (s.locations_no_warden?.length || 0) +
      (s.staff_no_phone?.length || 0) +
      (s.departments_few_emergency_contacts?.length || 0)
    );
  }, [dashboardData]);

  const complaints = dashboardData?.complaints || [];
  const announcements = dashboardData?.announcements || [];
  const notifications = dashboardData?.notifications || [];
  const users = dashboardData?.users || [];
  const locations = dashboardData?.locations || [];

  const coordinators = useMemo(() => {
    return users.filter((u) => u.role === "coordinator" && u.active !== false);
  }, [users]);

  const activeProblems = useMemo(() => {
    return complaints.filter((c) => !CLOSED_STATUSES.includes(c.status));
  }, [complaints]);

  const overdueComplaints = useMemo(() => {
    return complaints.filter(
      (c) =>
        c.is_overdue || c.status === "Overdue" || c.sla_status === "Breached",
    );
  }, [complaints]);

  return {
    loading,
    error,
    reload,
    complaints,
    announcements,
    notifications,
    users,
    locations,
    coordinators,
    activeProblems,
    overdueComplaints,
    setupGapsCount,
  };
}
