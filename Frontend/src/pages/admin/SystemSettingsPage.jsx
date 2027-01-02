import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowLeft,
  Bell,
  PhoneCall,
  RefreshCw,
  Shield,
  ShieldCheck,
  Activity,
} from "lucide-react";
import Card from "../../components/Card.jsx";
import Button from "../../components/Button.jsx";
import Toast from "../../components/Toast.jsx";
import PageHeader from "../../components/PageHeader.jsx";
import Loader from "../../components/Loader.jsx";
import { settingsService } from "../../services/settingsService.js";
import { getApiError } from "../../api/axios.js";

const CAMPUS_POLICY_SECTIONS = [
  {
    id: "safety",
    title: "Safety & Anonymous Reporting",
    description:
      "Control whether students can submit sealed anonymous safety reports and which emergency number is shown.",
    icon: Shield,
    items: [
      {
        key: "safety_reports_enabled",
        label: "Anonymous Safety Reports",
        description:
          "Turn On to allow students to file confidential safety reports and exchange anonymous messages by case code.",
        type: "boolean",
        defaultValue: "false",
        actionLink: { to: "/admin/safety-reports", label: "Open Safety Reports" },
      },
      {
        key: "safety_emergency_numbers",
        label: "Emergency Helpline Number",
        description:
          "Shown to students on the Safety Reports page for urgent emergencies.",
        type: "string",
        defaultValue: "112",
        placeholder: "112",
      },
    ],
  },
  {
    id: "visibility",
    title: "Student Visibility & Alerts",
    description:
      "Decide what live campus insights students can see and when recurring hotspots trigger warnings.",
    icon: Activity,
    items: [
      {
        key: "show_health_map_to_students",
        label: "Show Campus Health Map to Students",
        description:
          "Turn On to let students view location health indicators on the Campus Health Map.",
        type: "boolean",
        defaultValue: "false",
        actionLink: { to: "/health-map", label: "Preview Health Map" },
      },
      {
        key: "health_map_pattern_threshold",
        label: "Recurring Pattern Alert Threshold",
        description:
          "Minimum complaints of the same category in 21 days before a building is flagged as a recurring pattern.",
        type: "integer",
        defaultValue: "5",
        min: 1,
        max: 100,
      },
    ],
  },
  {
    id: "digest",
    title: "Scheduled Campus Digest",
    description: "Toggle automated summary reports for campus leadership.",
    icon: Bell,
    items: [
      {
        key: "enable_weekly_analytics_digest",
        label: "Weekly Analytics Summary Digest",
        description:
          "Run the scheduled weekly complaint and SLA analytics summary digest job.",
        type: "boolean",
        defaultValue: "false",
      },
    ],
  },
];

const isTruthySetting = (val) =>
  ["true", "1", "yes"].includes(String(val ?? "").trim().toLowerCase());

export default function SystemSettingsPage() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [valuesByKey, setValuesByKey] = useState({});
  const [draftValues, setDraftValues] = useState({});
  const [busyKey, setBusyKey] = useState("");
  const [toast, setToast] = useState(null);

  const loadSettings = async () => {
    setLoading(true);
    try {
      const response = await settingsService.getAll();
      const grouped = response.data || {};
      const flat = {};
      Object.values(grouped).forEach((list) => {
        if (Array.isArray(list)) {
          list.forEach((item) => {
            if (item?.setting_key) {
              const rawVal =
                item.setting_value !== undefined
                  ? item.setting_value
                  : item.value;
              flat[item.setting_key.toLowerCase()] =
                rawVal !== undefined && rawVal !== null ? String(rawVal) : "";
            }
          });
        }
      });
      setValuesByKey(flat);
      setDraftValues(flat);
    } catch (err) {
      setToast({
        tone: "danger",
        message: getApiError(err, "Failed to load campus settings."),
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSettings();
  }, []);

  const getSavedValue = (item) => {
    const val = valuesByKey[item.key];
    return val !== undefined ? val : item.defaultValue;
  };

  const getDraftValue = (item) => {
    const val = draftValues[item.key];
    return val !== undefined ? val : getSavedValue(item);
  };

  const handleToggleBoolean = async (item) => {
    const currentOn = isTruthySetting(getSavedValue(item));
    const nextVal = currentOn ? "false" : "true";
    setBusyKey(item.key);
    try {
      await settingsService.updateKey(item.key, {
        setting_value: nextVal,
        reason: `Admin switched ${item.label} ${currentOn ? "off" : "on"}`,
      });
      setValuesByKey((prev) => ({ ...prev, [item.key]: nextVal }));
      setDraftValues((prev) => ({ ...prev, [item.key]: nextVal }));
      setToast({
        tone: "success",
        message: `${item.label} turned ${currentOn ? "OFF" : "ON"}.`,
      });
    } catch (err) {
      setToast({
        tone: "danger",
        message: getApiError(err, `Failed to update ${item.label}.`),
      });
    } finally {
      setBusyKey("");
    }
  };

  const handleSaveField = async (item) => {
    const raw = String(getDraftValue(item)).trim();
    if (!raw) {
      setToast({
        tone: "warning",
        message: `${item.label} cannot be empty.`,
      });
      return;
    }
    if (item.type === "integer") {
      const num = Number(raw);
      if (!Number.isInteger(num) || num < (item.min ?? 1)) {
        setToast({
          tone: "warning",
          message: `Enter a whole number of at least ${item.min ?? 1}.`,
        });
        return;
      }
    }

    setBusyKey(item.key);
    try {
      await settingsService.updateKey(item.key, {
        setting_value: raw,
        reason: `Admin updated ${item.label}`,
      });
      setValuesByKey((prev) => ({ ...prev, [item.key]: raw }));
      setDraftValues((prev) => ({ ...prev, [item.key]: raw }));
      setToast({
        tone: "success",
        message: `${item.label} updated.`,
      });
    } catch (err) {
      setToast({
        tone: "danger",
        message: getApiError(err, `Failed to update ${item.label}.`),
      });
    } finally {
      setBusyKey("");
    }
  };

  if (loading) {
    return <Loader label="Loading campus settings..." variant="skeleton" />;
  }

  return (
    <div className="space-y-6 max-w-4xl">
      {toast && (
        <Toast
          message={toast.message}
          tone={toast.tone}
          onClose={() => setToast(null)}
        />
      )}

      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200/70 dark:border-slate-800 pb-4">
        <div className="flex items-start gap-3">
          <button
            type="button"
            onClick={() =>
              // Fall back to the dashboard when this is the first page in the
              // session, so Back never leaves the app to a blank tab.
              window.history.state?.idx > 0 ? navigate(-1) : navigate("/admin")
            }
            className="inline-flex items-center gap-1 text-xs font-semibold text-slate-500 hover:text-slate-800 dark:hover:text-slate-200 transition-colors mt-1.5 cursor-pointer"
          >
            <ArrowLeft className="h-4 w-4" />
            Back
          </button>
          <PageHeader
            title="Campus Policy Settings"
            description="Simple On/Off switches and campus policies for the College Admin. Server health, rate limits, and platform limits are managed separately under Super Admin."
          />
        </div>

        <Button
          variant="outline"
          size="sm"
          onClick={loadSettings}
          className="text-xs font-semibold flex items-center gap-1.5"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </Button>
      </div>

      <div className="space-y-5">
        {CAMPUS_POLICY_SECTIONS.map((section) => {
          const SectionIcon = section.icon;
          return (
            <Card key={section.id} className="p-5 space-y-4">
              <div className="flex items-start gap-3 border-b border-slate-100 dark:border-slate-800 pb-3">
                <div className="p-2 rounded-xl bg-sky-50 text-sky-700 dark:bg-sky-950/50 dark:text-sky-300 shrink-0">
                  <SectionIcon className="h-5 w-5" />
                </div>
                <div>
                  <h2 className="text-sm font-bold text-slate-900 dark:text-slate-100">
                    {section.title}
                  </h2>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                    {section.description}
                  </p>
                </div>
              </div>

              <div className="space-y-3">
                {section.items.map((item) => {
                  const savedVal = getSavedValue(item);
                  const draftVal = getDraftValue(item);
                  const isBusy = busyKey === item.key;

                  if (item.type === "boolean") {
                    const isOn = isTruthySetting(savedVal);
                    return (
                      <div
                        key={item.key}
                        className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-3.5 rounded-xl border border-slate-100 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/30"
                      >
                        <div className="space-y-1">
                          <div className="flex items-center gap-2 flex-wrap">
                            <span className="text-xs font-bold text-slate-900 dark:text-slate-100">
                              {item.label}
                            </span>
                            <span
                              className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                                isOn
                                  ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300"
                                  : "bg-slate-200/80 text-slate-600 dark:bg-slate-800 dark:text-slate-400"
                              }`}
                            >
                              {isOn ? "On" : "Off"}
                            </span>
                          </div>
                          <p className="text-xs text-slate-500 dark:text-slate-400">
                            {item.description}
                          </p>
                          {item.actionLink && (
                            <Link
                              to={item.actionLink.to}
                              className="inline-block text-[11px] font-semibold text-primary hover:underline pt-0.5"
                            >
                              {item.actionLink.label} →
                            </Link>
                          )}
                        </div>

                        <button
                          type="button"
                          role="switch"
                          aria-checked={isOn}
                          aria-label={item.label}
                          disabled={isBusy}
                          onClick={() => handleToggleBoolean(item)}
                          className={`inline-flex items-center gap-2.5 pl-1.5 pr-3 py-1 rounded-full border transition-all shrink-0 self-start sm:self-center cursor-pointer disabled:opacity-50 ${
                            isOn
                              ? "border-emerald-300 bg-emerald-50 text-emerald-900 dark:border-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-200"
                              : "border-slate-200 bg-white text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                          }`}
                        >
                          <span
                            className={`relative inline-flex h-5 w-9 shrink-0 items-center rounded-full transition-colors ${
                              isOn
                                ? "bg-emerald-600"
                                : "bg-slate-300 dark:bg-slate-600"
                            }`}
                          >
                            <span
                              className={`inline-block h-3.5 w-3.5 transform rounded-full bg-white shadow transition-transform ${
                                isOn ? "translate-x-4.5" : "translate-x-1"
                              }`}
                            />
                          </span>
                          <span className="text-xs font-bold">
                            {isBusy ? "Saving..." : isOn ? "Enabled" : "Disabled"}
                          </span>
                        </button>
                      </div>
                    );
                  }

                  const isDirty = draftVal.trim() !== savedVal.trim();
                  return (
                    <div
                      key={item.key}
                      className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-3.5 rounded-xl border border-slate-100 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/30"
                    >
                      <div className="space-y-0.5">
                        <label
                          htmlFor={`setting-${item.key}`}
                          className="text-xs font-bold text-slate-900 dark:text-slate-100 block"
                        >
                          {item.label}
                        </label>
                        <p className="text-xs text-slate-500 dark:text-slate-400">
                          {item.description}
                        </p>
                      </div>

                      <div className="flex items-center gap-2 shrink-0">
                        <input
                          id={`setting-${item.key}`}
                          type={item.type === "integer" ? "number" : "text"}
                          min={item.min}
                          max={item.max}
                          placeholder={item.placeholder}
                          value={draftVal}
                          onChange={(e) =>
                            setDraftValues((prev) => ({
                              ...prev,
                              [item.key]: e.target.value,
                            }))
                          }
                          className="w-32 h-9 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-800 dark:text-slate-100 focus:outline-none focus:border-primary"
                        />
                        <Button
                          size="sm"
                          variant={isDirty ? "primary" : "outline"}
                          disabled={!isDirty || isBusy}
                          onClick={() => handleSaveField(item)}
                          className="text-xs font-semibold"
                        >
                          {isBusy ? "Saving..." : "Save"}
                        </Button>
                      </div>
                    </div>
                  );
                })}
              </div>
            </Card>
          );
        })}
      </div>

      {/* Shortcuts & Responsibility Boundary */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Card className="p-4 flex items-start gap-3">
          <div className="p-2 rounded-xl bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-300 shrink-0">
            <PhoneCall className="h-4 w-4" />
          </div>
          <div className="space-y-1 text-xs">
            <div className="font-bold text-slate-900 dark:text-slate-100">
              Security Desk & Night Hours
            </div>
            <p className="text-slate-500 dark:text-slate-400">
              Campus security contact details and day/night emergency escalation hours live in Emergency Setup.
            </p>
            <Link
              to="/admin/emergency"
              className="inline-block font-semibold text-primary hover:underline pt-0.5"
            >
              Open Emergency Setup →
            </Link>
          </div>
        </Card>

        <Card className="p-4 flex items-start gap-3">
          <div className="p-2 rounded-xl bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300 shrink-0">
            <ShieldCheck className="h-4 w-4" />
          </div>
          <div className="space-y-1 text-xs">
            <div className="font-bold text-slate-900 dark:text-slate-100">
              App Health & Rate Limits
            </div>
            <p className="text-slate-500 dark:text-slate-400">
              Login rate limiters, upload file size limits, and database health are handled by server configuration and Super Admin so campus-wide shared networks stay safe.
            </p>
          </div>
        </Card>
      </div>
    </div>
  );
}
