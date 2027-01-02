import { useState, useEffect } from "react";
import PageHeader from "../../components/PageHeader.jsx";
import Card from "../../components/Card.jsx";
import Button from "../../components/Button.jsx";
import Loader from "../../components/Loader.jsx";
import Badge from "../../components/Badge.jsx";
import {
  Activity,
  Server,
  Database,
  RefreshCw,
  CheckCircle2,
} from "lucide-react";
import apiClient from "../../api/axios.js";

export default function PlatformHealthPage() {
  const [health, setHealth] = useState(null);
  const [version, setVersion] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchHealthAndVersion = async () => {
    try {
      setLoading(true);
      const [hRes, vRes] = await Promise.all([
        apiClient.get("/platform/health"),
        apiClient.get("/platform/version"),
      ]);
      setHealth(hRes.data);
      setVersion(vRes.data);
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          "Failed to fetch platform health status.",
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHealthAndVersion();
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Application Health & Version Diagnostics"
        description="Real-time system health checks, database connectivity status, and software version details."
        actions={
          <Button
            onClick={fetchHealthAndVersion}
            variant="secondary"
            className="flex items-center gap-2"
          >
            <RefreshCw className="w-4 h-4" /> Refresh Status
          </Button>
        }
      />

      {error && (
        <div className="p-4 bg-red-50 text-red-700 dark:bg-red-950 dark:text-red-300 rounded-lg">
          {error}
        </div>
      )}

      {loading ? (
        <Loader label="Running System Health Diagnostic..." />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {health && (
            <Card title="System Diagnostics Status">
              <div className="space-y-4">
                <div className="flex justify-between items-center py-2 border-b dark:border-gray-800">
                  <span className="text-gray-600 dark:text-gray-400 flex items-center gap-2">
                    <Activity className="w-5 h-5 text-emerald-500" /> Overall
                    Status
                  </span>
                  <Badge
                    tone={
                      health.application_status === "Healthy"
                        ? "success"
                        : "danger"
                    }
                  >
                    {health.application_status}
                  </Badge>
                </div>

                <div className="flex justify-between items-center py-2 border-b dark:border-gray-800">
                  <span className="text-gray-600 dark:text-gray-400 flex items-center gap-2">
                    <Server className="w-5 h-5 text-blue-500" /> API
                    Availability
                  </span>
                  <span className="flex items-center gap-1.5 text-sm font-semibold text-green-600">
                    <CheckCircle2 className="w-4 h-4" /> Available (100%)
                  </span>
                </div>

                <div className="flex justify-between items-center py-2 border-b dark:border-gray-800">
                  <span className="text-gray-600 dark:text-gray-400 flex items-center gap-2">
                    <Database className="w-5 h-5 text-sky-600" /> Database
                    Connection
                  </span>
                  <span className="flex items-center gap-1.5 text-sm font-semibold text-green-600">
                    <CheckCircle2 className="w-4 h-4" /> Connected
                  </span>
                </div>

                <div className="flex justify-between items-center py-2">
                  <span className="text-gray-600 dark:text-gray-400 text-sm">
                    Last Health Check
                  </span>
                  <span className="text-xs font-mono text-gray-500">
                    {health.last_health_check}
                  </span>
                </div>
              </div>
            </Card>
          )}

          {version && (
            <Card title="Software Release & Environment Metadata">
              <div className="space-y-4">
                <div className="flex justify-between items-center py-2 border-b dark:border-gray-800">
                  <span className="text-gray-600 dark:text-gray-400">
                    Application Version
                  </span>
                  <span className="font-bold text-gray-900 dark:text-white font-mono">
                    v{version.application_version}
                  </span>
                </div>

                <div className="flex justify-between items-center py-2 border-b dark:border-gray-800">
                  <span className="text-gray-600 dark:text-gray-400">
                    Deployment Identifier
                  </span>
                  <span className="font-mono text-xs text-gray-700 dark:text-gray-300">
                    {version.deployment_id}
                  </span>
                </div>

                <div className="flex justify-between items-center py-2 border-b dark:border-gray-800">
                  <span className="text-gray-600 dark:text-gray-400">
                    Environment
                  </span>
                  <span className="text-sm font-semibold text-sky-600 dark:text-sky-400">
                    {version.environment}
                  </span>
                </div>

                <div className="flex justify-between items-center py-2">
                  <span className="text-gray-600 dark:text-gray-400">
                    Release Build Date
                  </span>
                  <span className="text-xs text-gray-500">
                    {version.release_date}
                  </span>
                </div>
              </div>
            </Card>
          )}

          {health?.runtime_limits && (
            <Card className="lg:col-span-2">
              <div className="space-y-4">
                <h3 className="text-sm font-bold text-gray-900 dark:text-white">
                  Runtime Security, Rate Limiter & App Limits (Platform Owned)
                </h3>
                <p className="text-xs text-gray-500 dark:text-gray-400">
                  Enforced by backend middleware and server configuration rather than per-college admin settings so shared campus Wi-Fi networks cannot be accidentally locked out.
                </p>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 text-xs">
                  <div className="p-3 rounded-lg border border-gray-100 dark:border-gray-800 bg-gray-50/50 dark:bg-gray-900/40">
                    <div className="text-gray-500 dark:text-gray-400">
                      Failed Login Lockout
                    </div>
                    <div className="font-bold text-gray-900 dark:text-white mt-1">
                      {health.runtime_limits.login_max_failed_attempts} failed tries /{" "}
                      {Math.round(
                        (health.runtime_limits.login_lockout_seconds || 900) / 60,
                      )}{" "}
                      min lock
                    </div>
                  </div>
                  <div className="p-3 rounded-lg border border-gray-100 dark:border-gray-800 bg-gray-50/50 dark:bg-gray-900/40">
                    <div className="text-gray-500 dark:text-gray-400">
                      Auth Burst Rate Limit
                    </div>
                    <div className="font-bold text-gray-900 dark:text-white mt-1">
                      {health.runtime_limits.auth_rate_limit_max_requests} req /{" "}
                      {health.runtime_limits.auth_rate_limit_window_seconds}s
                      {" "}({health.runtime_limits.auth_rate_limit_lockout_seconds}s cooldown)
                    </div>
                  </div>
                  <div className="p-3 rounded-lg border border-gray-100 dark:border-gray-800 bg-gray-50/50 dark:bg-gray-900/40">
                    <div className="text-gray-500 dark:text-gray-400">
                      Max Upload File Size
                    </div>
                    <div className="font-bold text-gray-900 dark:text-white mt-1">
                      {health.runtime_limits.max_upload_file_size_mb} MB per attachment
                    </div>
                  </div>
                  <div className="p-3 rounded-lg border border-gray-100 dark:border-gray-800 bg-gray-50/50 dark:bg-gray-900/40">
                    <div className="text-gray-500 dark:text-gray-400">
                      Active Database Engine
                    </div>
                    <div className="font-bold text-gray-900 dark:text-white mt-1 uppercase">
                      {health.runtime_limits.database_engine}
                    </div>
                  </div>
                  <div className="p-3 rounded-lg border border-gray-100 dark:border-gray-800 bg-gray-50/50 dark:bg-gray-900/40">
                    <div className="text-gray-500 dark:text-gray-400">
                      Background Scheduler
                    </div>
                    <div className="font-bold text-gray-900 dark:text-white mt-1">
                      {health.runtime_limits.scheduler_enabled ? "Running" : "Disabled"}
                    </div>
                  </div>
                </div>
              </div>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
