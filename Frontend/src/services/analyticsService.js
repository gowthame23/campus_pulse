import apiClient from "../api/axios";

export const analyticsService = {
  getDashboard: () => apiClient.get("/analytics/dashboard"),
  getComplaints: (params) => apiClient.get("/analytics/complaints", { params }),
  getSla: (params) => apiClient.get("/analytics/sla", { params }),
  getDepartments: (params) =>
    apiClient.get("/analytics/departments", { params }),
  getCoordinators: (params) =>
    apiClient.get("/analytics/coordinators", { params }),
  getHostels: (params) => apiClient.get("/analytics/hostels", { params }),
  getUsers: () => apiClient.get("/analytics/users"),
  getNotifications: () => apiClient.get("/analytics/notifications"),
  getHealthMap: () => apiClient.get("/dashboard/health-map"),
  getTimeSeries: (params) =>
    apiClient.get("/analytics/time-series", { params }),
  getPercentiles: (params) =>
    apiClient.get("/analytics/percentiles", { params }),
  getSlaDeepDive: (params) =>
    apiClient.get("/analytics/sla-deep-dive", { params }),
  getHotspots: (params) => apiClient.get("/analytics/hotspots", { params }),
  getReopenDisputes: (params) =>
    apiClient.get("/analytics/reopen-disputes", { params }),
  getCoordinatorWorkload: (params) =>
    apiClient.get("/analytics/coordinator-workload", { params }),
  getLifecycleFunnel: (params) =>
    apiClient.get("/analytics/lifecycle-funnel", { params }),
  getFirstResponseTime: (params) =>
    apiClient.get("/analytics/first-response-time", { params }),
  getBacklogAging: (params) =>
    apiClient.get("/analytics/backlog-aging", { params }),
  getEscalationRate: (params) =>
    apiClient.get("/analytics/escalation-rate", { params }),
  getBreachWeekdayWorkload: (params) =>
    apiClient.get("/analytics/breach-weekday-workload", { params }),
  getRepeatComplaints: (params) =>
    apiClient.get("/analytics/repeat-complaints", { params }),
  getEffortCost: (params) =>
    apiClient.get("/analytics/effort-cost", { params }),
  getVolumeForecast: (params) =>
    apiClient.get("/analytics/volume-forecast", { params }),
  getAnomalies: (params) => apiClient.get("/analytics/anomalies", { params }),
  exportReport: (reportType, format = "csv", params = {}) =>
    apiClient.get("/analytics/export", {
      params: { report_type: reportType, format, ...params },
      responseType: "blob",
    }),
};
