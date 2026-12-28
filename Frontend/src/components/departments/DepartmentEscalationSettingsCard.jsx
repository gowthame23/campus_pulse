import {
  AlertTriangle,
  Clock,
  ChevronDown,
  Shield,
  Sliders,
} from "lucide-react";
import Button from "../Button.jsx";
import Card from "../Card.jsx";
import Loader from "../Loader.jsx";
import CleanTimeSelect from "./CleanTimeSelect.jsx";

export default function DepartmentEscalationSettingsCard({
  data,
  isAdmin,
  isEscalationOpen,
  setIsEscalationOpen,
  slaDeptId,
  setSlaDeptId,
  slaLoading,
  slaSaving,
  slaConfig,
  setSlaConfig,
  handleSaveSlaConfig,
  navigate,
}) {
  return (
    <Card>
      <button
        type="button"
        onClick={() => setIsEscalationOpen(!isEscalationOpen)}
        className="w-full flex items-center justify-between text-left transition-colors focus:outline-none"
      >
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-xl bg-primary/10 text-primary">
            <Clock className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-base sm:text-lg font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
              Escalation Settings
            </h2>
            <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
              Click to {isEscalationOpen ? "hide" : "configure"} priority
              resolution windows, operational working hours, and multi-tier
              escalation thresholds
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2 text-xs font-semibold text-slate-500 dark:text-slate-400">
          <span className="hidden sm:inline">
            {isEscalationOpen ? "Collapse" : "Expand"}
          </span>
          <ChevronDown
            className={`h-5 w-5 transition-transform duration-200 ${isEscalationOpen ? "rotate-180" : ""}`}
          />
        </div>
      </button>

      {isEscalationOpen && (
        <div className="mt-4 pt-4 border-t border-slate-100 dark:border-slate-800">
          {/* Department Selector */}
          <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
            <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
              Select a department below to customize its resolution times and
              notification escalation ladder.
            </p>
            <div className="flex items-center gap-2 min-w-[280px]">
              <label className="text-xs font-bold text-slate-700 dark:text-slate-300 shrink-0">
                Department:
              </label>
              <select
                value={slaDeptId}
                onChange={(e) => setSlaDeptId(e.target.value)}
                className="h-10 w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary shadow-xs cursor-pointer"
              >
                {(data?.departments || []).map((dept) => (
                  <option key={dept.department_id} value={dept.department_id}>
                    {dept.name}{" "}
                    {dept.location_id ? `(${dept.location_id})` : ""}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {slaLoading ? (
            <div className="py-8 flex justify-center">
              <Loader />
            </div>
          ) : (
            <form onSubmit={handleSaveSlaConfig} className="space-y-6">
              {/* Priority SLA Rows */}
              <div>
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500 mb-3 flex items-center gap-1.5">
                  <Sliders className="h-3.5 w-3.5 text-primary" />
                  Priority SLA Durations & Active Hours
                </h3>
                <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 dark:bg-slate-800/60 text-slate-500 dark:text-slate-400 font-bold uppercase tracking-wider border-b border-slate-200 dark:border-slate-800">
                      <tr>
                        <th className="px-4 py-3">Priority Level</th>
                        <th className="px-4 py-3">Window Start Time</th>
                        <th className="px-4 py-3">Window End Time</th>
                        <th className="px-4 py-3">Resolution Target (Hours)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800 text-slate-700 dark:text-slate-300 font-medium">
                      {/* Normal / Low */}
                      <tr>
                        <td className="px-4 py-3 font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                          <span className="w-2.5 h-2.5 rounded-full bg-slate-400 inline-block"></span>
                          Normal / Low
                        </td>
                        <td className="px-4 py-2">
                          <CleanTimeSelect
                            value={slaConfig.normal_start_time || "10:00"}
                            onChange={(val) =>
                              setSlaConfig({
                                ...slaConfig,
                                normal_start_time: val,
                              })
                            }
                          />
                        </td>
                        <td className="px-4 py-2">
                          <CleanTimeSelect
                            value={slaConfig.normal_end_time || "16:00"}
                            onChange={(val) =>
                              setSlaConfig({
                                ...slaConfig,
                                normal_end_time: val,
                              })
                            }
                          />
                        </td>
                        <td className="px-4 py-2">
                          <div className="flex items-center gap-1.5">
                            <input
                              type="number"
                              min="1"
                              value={slaConfig.normal_duration_hours || 72}
                              onChange={(e) =>
                                setSlaConfig({
                                  ...slaConfig,
                                  normal_duration_hours: e.target.value,
                                })
                              }
                              className="h-8.5 w-24 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-2.5 text-xs font-mono font-semibold"
                            />
                            <span className="text-slate-400 text-[11px]">
                              hours
                            </span>
                          </div>
                        </td>
                      </tr>

                      {/* Medium */}
                      <tr>
                        <td className="px-4 py-3 font-bold text-blue-700 dark:text-blue-300 flex items-center gap-2">
                          <span className="w-2.5 h-2.5 rounded-full bg-blue-500 inline-block"></span>
                          Medium
                        </td>
                        <td className="px-4 py-2">
                          <CleanTimeSelect
                            value={slaConfig.medium_start_time || "10:00"}
                            onChange={(val) =>
                              setSlaConfig({
                                ...slaConfig,
                                medium_start_time: val,
                              })
                            }
                          />
                        </td>
                        <td className="px-4 py-2">
                          <CleanTimeSelect
                            value={slaConfig.medium_end_time || "16:00"}
                            onChange={(val) =>
                              setSlaConfig({
                                ...slaConfig,
                                medium_end_time: val,
                              })
                            }
                          />
                        </td>
                        <td className="px-4 py-2">
                          <div className="flex items-center gap-1.5">
                            <input
                              type="number"
                              min="1"
                              value={slaConfig.medium_duration_hours || 48}
                              onChange={(e) =>
                                setSlaConfig({
                                  ...slaConfig,
                                  medium_duration_hours: e.target.value,
                                })
                              }
                              className="h-8.5 w-24 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-2.5 text-xs font-mono font-semibold"
                            />
                            <span className="text-slate-400 text-[11px]">
                              hours
                            </span>
                          </div>
                        </td>
                      </tr>

                      {/* High */}
                      <tr>
                        <td className="px-4 py-3 font-bold text-amber-700 dark:text-amber-300 flex items-center gap-2">
                          <span className="w-2.5 h-2.5 rounded-full bg-amber-500 inline-block"></span>
                          High
                        </td>
                        <td className="px-4 py-2">
                          <CleanTimeSelect
                            value={slaConfig.high_start_time || "10:00"}
                            onChange={(val) =>
                              setSlaConfig({
                                ...slaConfig,
                                high_start_time: val,
                              })
                            }
                          />
                        </td>
                        <td className="px-4 py-2">
                          <CleanTimeSelect
                            value={slaConfig.high_end_time || "18:00"}
                            onChange={(val) =>
                              setSlaConfig({
                                ...slaConfig,
                                high_end_time: val,
                              })
                            }
                          />
                        </td>
                        <td className="px-4 py-2">
                          <div className="flex items-center gap-1.5">
                            <input
                              type="number"
                              min="1"
                              value={slaConfig.high_duration_hours || 24}
                              onChange={(e) =>
                                setSlaConfig({
                                  ...slaConfig,
                                  high_duration_hours: e.target.value,
                                })
                              }
                              className="h-8.5 w-24 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-2.5 text-xs font-mono font-semibold"
                            />
                            <span className="text-slate-400 text-[11px]">
                              hours
                            </span>
                          </div>
                        </td>
                      </tr>

                      {/* Critical */}
                      <tr className="bg-rose-50/40 dark:bg-rose-950/20">
                        <td className="px-4 py-3 font-bold text-rose-700 dark:text-rose-300 flex items-center gap-2">
                          <span className="w-2.5 h-2.5 rounded-full bg-rose-500 inline-block animate-pulse"></span>
                          Critical
                        </td>
                        <td className="px-4 py-2">
                          <CleanTimeSelect
                            value={slaConfig.critical_start_time || "00:00"}
                            onChange={(val) =>
                              setSlaConfig({
                                ...slaConfig,
                                critical_start_time: val,
                              })
                            }
                            className="border-rose-200 dark:border-rose-900/60 text-rose-700 dark:text-rose-300"
                          />
                        </td>
                        <td className="px-4 py-2">
                          <CleanTimeSelect
                            value={slaConfig.critical_end_time || "23:59"}
                            onChange={(val) =>
                              setSlaConfig({
                                ...slaConfig,
                                critical_end_time: val,
                              })
                            }
                            className="border-rose-200 dark:border-rose-900/60 text-rose-700 dark:text-rose-300"
                          />
                        </td>
                        <td className="px-4 py-2">
                          <div className="flex items-center gap-1.5">
                            <input
                              type="number"
                              min="1"
                              value={slaConfig.critical_duration_hours || 4}
                              onChange={(e) =>
                                setSlaConfig({
                                  ...slaConfig,
                                  critical_duration_hours: e.target.value,
                                })
                              }
                              className="h-8.5 w-24 rounded-lg border border-rose-200 dark:border-rose-900/60 bg-white dark:bg-slate-900 px-2.5 text-xs font-mono font-semibold text-rose-700 dark:text-rose-300"
                            />
                            <span className="text-slate-400 text-[11px]">
                              hours
                            </span>
                          </div>
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Escalation Settings - Directly Below SLA Settings */}
              <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/60 dark:bg-slate-800/40 space-y-4">
                <div>
                  <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
                    <Shield className="h-3.5 w-3.5 text-primary" />
                    Escalation Thresholds
                  </h3>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                    Automated background alerts: Upon resolution deadline
                    breach, the App Manager is immediately alerted (Level 1). If
                    still unresolved after the additional thresholds below,
                    subsequent alerts are dispatched.
                  </p>
                </div>

                <div className="grid gap-4 md:grid-cols-2">
                  <div>
                    <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                      App Manager 2nd Alert after overdue by (hours)
                    </label>
                    <div className="flex items-center gap-2">
                      <input
                        type="number"
                        min="1"
                        value={slaConfig.app_manager_escalation_hours || 24}
                        onChange={(e) =>
                          setSlaConfig({
                            ...slaConfig,
                            app_manager_escalation_hours: e.target.value,
                          })
                        }
                        className="h-9 w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 text-xs font-mono font-semibold"
                        required
                      />
                      <span className="text-xs text-slate-400 font-semibold shrink-0">
                        hours
                      </span>
                    </div>
                    <span className="text-[11px] text-slate-400 mt-1 block">
                      Level 2 escalation reminder to App Manager (default: 24h
                      past deadline)
                    </span>
                  </div>

                  <div>
                    <div className="flex items-center justify-between mb-1">
                      <label className="block text-xs font-bold text-slate-700 dark:text-slate-300">
                        Notify Admin after overdue by (hours)
                      </label>
                      {!isAdmin && (
                        <span className="text-[10px] font-semibold text-slate-500 bg-slate-200 dark:bg-slate-700 px-1.5 py-0.5 rounded">
                          Admin Only (Read-Only)
                        </span>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      <input
                        type="number"
                        min="1"
                        value={slaConfig.admin_escalation_hours || 48}
                        disabled={!isAdmin}
                        readOnly={!isAdmin}
                        onChange={(e) =>
                          setSlaConfig({
                            ...slaConfig,
                            admin_escalation_hours: e.target.value,
                          })
                        }
                        className={`h-9 w-full rounded-xl border border-slate-200 dark:border-slate-700 px-3 text-xs font-mono font-semibold ${
                          isAdmin
                            ? "bg-white dark:bg-slate-900"
                            : "bg-slate-100 dark:bg-slate-800 text-slate-500 cursor-not-allowed"
                        }`}
                        required
                      />
                      <span className="text-xs text-slate-400 font-semibold shrink-0">
                        hours
                      </span>
                    </div>
                    <span className="text-[11px] text-slate-400 mt-1 block">
                      Level 3 institutional oversight escalation to Admin
                      (default: 48h past deadline)
                    </span>
                  </div>
                </div>

                <div className="p-3 rounded-xl bg-blue-50/90 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-900/60 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5 text-xs font-bold text-blue-900 dark:text-blue-200">
                      <Shield className="h-4 w-4 text-primary" />
                      <span>Escalation Flow</span>
                      <span className="text-[11px] font-normal text-slate-500 dark:text-slate-400">
                        (Times dynamically update from your settings above
                        &bull; click any stage to redirect to complaints)
                      </span>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-1.5 text-[11px] font-medium text-slate-700 dark:text-slate-300">
                    {/* Step 1: Deadline Breach / SLA window */}
                    <button
                      type="button"
                      onClick={() =>
                        navigate(
                          `/complaints?department_id=${encodeURIComponent(slaDeptId)}&sla=overdue`,
                        )
                      }
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-white dark:bg-slate-900 border border-blue-200 dark:border-blue-800 text-blue-700 dark:text-blue-300 hover:bg-blue-100/70 hover:border-blue-400 font-semibold transition-all cursor-pointer shadow-2xs group"
                      title={`Click to view overdue complaints past resolution target (${slaConfig.normal_duration_hours || 72}h Normal / ${slaConfig.medium_duration_hours || 48}h Medium / ${slaConfig.high_duration_hours || 24}h High / ${slaConfig.critical_duration_hours || 4}h Critical)`}
                    >
                      <Clock className="h-3 w-3 text-blue-500" />
                      <span>
                        Deadline Breach ({slaConfig.normal_duration_hours || 72}
                        h Normal / {slaConfig.high_duration_hours || 24}h High)
                      </span>
                      <span className="text-[10px] text-blue-400 group-hover:translate-x-0.5 transition-transform">
                        &rarr;
                      </span>
                    </button>

                    <span className="text-blue-400 font-bold">&rarr;</span>

                    {/* Step 2: Level 1 Immediate Alert */}
                    <button
                      type="button"
                      onClick={() =>
                        navigate(
                          `/complaints?department_id=${encodeURIComponent(slaDeptId)}&sla=overdue`,
                        )
                      }
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-white dark:bg-slate-900 border border-amber-200 dark:border-amber-800 text-amber-800 dark:text-amber-300 hover:bg-amber-100/70 hover:border-amber-400 font-semibold transition-all cursor-pointer shadow-2xs group"
                      title="Click to view Level 1 overdue complaints (App Manager immediate alert)"
                    >
                      <AlertTriangle className="h-3 w-3 text-amber-500" />
                      <span>App Manager (Immediate Alert)</span>
                      <span className="text-[10px] text-amber-400 group-hover:translate-x-0.5 transition-transform">
                        &rarr;
                      </span>
                    </button>

                    <span className="text-blue-400 font-bold">&rarr;</span>

                    {/* Step 3: Level 2 App Manager 2nd Alert */}
                    <button
                      type="button"
                      onClick={() =>
                        navigate(
                          `/complaints?department_id=${encodeURIComponent(slaDeptId)}&status=escalated`,
                        )
                      }
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-white dark:bg-slate-900 border border-orange-200 dark:border-orange-800 text-orange-800 dark:text-orange-300 hover:bg-orange-100/70 hover:border-orange-400 font-semibold transition-all cursor-pointer shadow-2xs group"
                      title={`Click to view Level 2 escalated complaints (+${slaConfig.app_manager_escalation_hours || 24}h overdue)`}
                    >
                      <span className="font-mono text-orange-600 dark:text-orange-400 font-bold">
                        +{slaConfig.app_manager_escalation_hours || 24}h
                      </span>
                      <span>App Manager (2nd Alert)</span>
                      <span className="text-[10px] text-orange-400 group-hover:translate-x-0.5 transition-transform">
                        &rarr;
                      </span>
                    </button>

                    <span className="text-blue-400 font-bold">&rarr;</span>

                    {/* Step 4: Level 3 Administrator Critical Escalation */}
                    <button
                      type="button"
                      onClick={() =>
                        navigate(
                          `/complaints?department_id=${encodeURIComponent(slaDeptId)}&status=escalated`,
                        )
                      }
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-white dark:bg-slate-900 border border-rose-200 dark:border-rose-800 text-rose-800 dark:text-rose-300 hover:bg-rose-100/70 hover:border-rose-400 font-semibold transition-all cursor-pointer shadow-2xs group"
                      title={`Click to view Level 3 critical escalations (+${slaConfig.admin_escalation_hours || 48}h overdue)`}
                    >
                      <span className="font-mono text-rose-600 dark:text-rose-400 font-bold">
                        +{slaConfig.admin_escalation_hours || 48}h
                      </span>
                      <span>Administrator (Critical Escalation)</span>
                      <span className="text-[10px] text-rose-400 group-hover:translate-x-0.5 transition-transform">
                        &rarr;
                      </span>
                    </button>
                  </div>
                </div>
              </div>

              <div className="flex justify-end">
                <Button
                  type="submit"
                  disabled={slaSaving || slaLoading || !slaDeptId}
                  variant="primary"
                  className="font-bold px-6"
                >
                  {slaSaving
                    ? "Saving Settings..."
                    : "Save SLA & Escalation Settings"}
                </Button>
              </div>
            </form>
          )}
        </div>
      )}
    </Card>
  );
}
