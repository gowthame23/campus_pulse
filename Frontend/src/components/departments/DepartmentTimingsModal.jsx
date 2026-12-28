import { AlertTriangle, Clock, Shield, Sliders } from "lucide-react";
import Button from "../Button.jsx";
import Loader from "../Loader.jsx";
import Modal from "../Modal.jsx";
import CleanTimeSelect from "./CleanTimeSelect.jsx";

export default function DepartmentTimingsModal({
  timingModalDept,
  setTimingModalDept,
  timingModalError,
  timingModalLoading,
  timingModalConfig,
  setTimingModalConfig,
  timingModalSaving,
  handleSaveTimingModal,
  isAdmin,
}) {
  return (
    <Modal
      open={!!timingModalDept}
      title={`Edit Department Timings & SLA — ${timingModalDept?.name || ""}`}
      onClose={() => setTimingModalDept(null)}
      className="max-w-4xl"
    >
      <div className="space-y-4">
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Customize working hours, resolution targets, and escalation triggers
          for <strong>{timingModalDept?.name}</strong>.
        </p>

        {timingModalError && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-xs text-rose-700 dark:text-rose-300 font-medium flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>{timingModalError}</span>
          </div>
        )}

        {timingModalLoading || !timingModalConfig ? (
          <div className="py-12 flex justify-center">
            <Loader />
          </div>
        ) : (
          <form onSubmit={handleSaveTimingModal} className="space-y-5">
            {/* Overall SLA Days */}
            <div className="p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/40 flex flex-wrap items-center justify-between gap-3">
              <div>
                <label className="text-xs font-bold text-slate-900 dark:text-slate-100 flex items-center gap-1.5">
                  <Clock className="h-4 w-4 text-primary" />
                  Overall Standard Department SLA (Days)
                </label>
                <p className="text-[11px] text-slate-500 dark:text-slate-400">
                  Baseline turnaround expectation displayed on student tickets
                  and dashboard metrics.
                </p>
              </div>
              <div className="flex items-center gap-2">
                <input
                  type="number"
                  min="1"
                  value={timingModalConfig.sla_days || 3}
                  onChange={(e) =>
                    setTimingModalConfig({
                      ...timingModalConfig,
                      sla_days: e.target.value,
                    })
                  }
                  className="h-9 w-24 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 text-xs font-mono font-semibold"
                  required
                />
                <span className="text-xs text-slate-400 font-semibold">
                  days
                </span>
              </div>
            </div>

            {/* Priority Working Hours & Duration Table */}
            <div>
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2 flex items-center gap-1.5">
                <Sliders className="h-3.5 w-3.5 text-primary" />
                Priority Working Hours & Target Durations
              </h4>
              <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 dark:bg-slate-800/60 text-slate-500 dark:text-slate-400 font-bold uppercase tracking-wider border-b border-slate-200 dark:border-slate-800">
                    <tr>
                      <th className="px-3.5 py-2.5">Priority</th>
                      <th className="px-3.5 py-2.5">Start Time</th>
                      <th className="px-3.5 py-2.5">End Time</th>
                      <th className="px-3.5 py-2.5">Resolution Target</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800 font-medium">
                    {/* Normal / Low */}
                    <tr>
                      <td className="px-3.5 py-2.5 font-bold text-slate-800 dark:text-slate-200 flex items-center gap-2">
                        <span className="w-2.5 h-2.5 rounded-full bg-slate-400 inline-block"></span>
                        Normal / Low
                      </td>
                      <td className="px-3.5 py-2">
                        <CleanTimeSelect
                          value={timingModalConfig.normal_start_time || "10:00"}
                          onChange={(val) =>
                            setTimingModalConfig({
                              ...timingModalConfig,
                              normal_start_time: val,
                            })
                          }
                        />
                      </td>
                      <td className="px-3.5 py-2">
                        <CleanTimeSelect
                          value={timingModalConfig.normal_end_time || "16:00"}
                          onChange={(val) =>
                            setTimingModalConfig({
                              ...timingModalConfig,
                              normal_end_time: val,
                            })
                          }
                        />
                      </td>
                      <td className="px-3.5 py-2">
                        <div className="flex items-center gap-1.5">
                          <input
                            type="number"
                            min="1"
                            value={
                              timingModalConfig.normal_duration_hours || 72
                            }
                            onChange={(e) =>
                              setTimingModalConfig({
                                ...timingModalConfig,
                                normal_duration_hours: e.target.value,
                              })
                            }
                            className="h-8.5 w-20 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-2 text-xs font-mono font-semibold"
                          />
                          <span className="text-slate-400 text-[11px]">
                            hours
                          </span>
                        </div>
                      </td>
                    </tr>

                    {/* Medium */}
                    <tr>
                      <td className="px-3.5 py-2.5 font-bold text-blue-700 dark:text-blue-300 flex items-center gap-2">
                        <span className="w-2.5 h-2.5 rounded-full bg-blue-500 inline-block"></span>
                        Medium
                      </td>
                      <td className="px-3.5 py-2">
                        <CleanTimeSelect
                          value={timingModalConfig.medium_start_time || "10:00"}
                          onChange={(val) =>
                            setTimingModalConfig({
                              ...timingModalConfig,
                              medium_start_time: val,
                            })
                          }
                        />
                      </td>
                      <td className="px-3.5 py-2">
                        <CleanTimeSelect
                          value={timingModalConfig.medium_end_time || "16:00"}
                          onChange={(val) =>
                            setTimingModalConfig({
                              ...timingModalConfig,
                              medium_end_time: val,
                            })
                          }
                        />
                      </td>
                      <td className="px-3.5 py-2">
                        <div className="flex items-center gap-1.5">
                          <input
                            type="number"
                            min="1"
                            value={
                              timingModalConfig.medium_duration_hours || 48
                            }
                            onChange={(e) =>
                              setTimingModalConfig({
                                ...timingModalConfig,
                                medium_duration_hours: e.target.value,
                              })
                            }
                            className="h-8.5 w-20 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-2 text-xs font-mono font-semibold"
                          />
                          <span className="text-slate-400 text-[11px]">
                            hours
                          </span>
                        </div>
                      </td>
                    </tr>

                    {/* High */}
                    <tr>
                      <td className="px-3.5 py-2.5 font-bold text-amber-700 dark:text-amber-300 flex items-center gap-2">
                        <span className="w-2.5 h-2.5 rounded-full bg-amber-500 inline-block"></span>
                        High
                      </td>
                      <td className="px-3.5 py-2">
                        <CleanTimeSelect
                          value={timingModalConfig.high_start_time || "10:00"}
                          onChange={(val) =>
                            setTimingModalConfig({
                              ...timingModalConfig,
                              high_start_time: val,
                            })
                          }
                        />
                      </td>
                      <td className="px-3.5 py-2">
                        <CleanTimeSelect
                          value={timingModalConfig.high_end_time || "18:00"}
                          onChange={(val) =>
                            setTimingModalConfig({
                              ...timingModalConfig,
                              high_end_time: val,
                            })
                          }
                        />
                      </td>
                      <td className="px-3.5 py-2">
                        <div className="flex items-center gap-1.5">
                          <input
                            type="number"
                            min="1"
                            value={timingModalConfig.high_duration_hours || 24}
                            onChange={(e) =>
                              setTimingModalConfig({
                                ...timingModalConfig,
                                high_duration_hours: e.target.value,
                              })
                            }
                            className="h-8.5 w-20 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-2 text-xs font-mono font-semibold"
                          />
                          <span className="text-slate-400 text-[11px]">
                            hours
                          </span>
                        </div>
                      </td>
                    </tr>

                    {/* Critical */}
                    <tr className="bg-rose-50/40 dark:bg-rose-950/20">
                      <td className="px-3.5 py-2.5 font-bold text-rose-700 dark:text-rose-300 flex items-center gap-2">
                        <span className="w-2.5 h-2.5 rounded-full bg-rose-500 inline-block animate-pulse"></span>
                        Critical (24/7)
                      </td>
                      <td className="px-3.5 py-2">
                        <CleanTimeSelect
                          value={
                            timingModalConfig.critical_start_time || "00:00"
                          }
                          onChange={(val) =>
                            setTimingModalConfig({
                              ...timingModalConfig,
                              critical_start_time: val,
                            })
                          }
                          className="border-rose-200 dark:border-rose-900/60 text-rose-700 dark:text-rose-300"
                        />
                      </td>
                      <td className="px-3.5 py-2">
                        <CleanTimeSelect
                          value={timingModalConfig.critical_end_time || "23:59"}
                          onChange={(val) =>
                            setTimingModalConfig({
                              ...timingModalConfig,
                              critical_end_time: val,
                            })
                          }
                          className="border-rose-200 dark:border-rose-900/60 text-rose-700 dark:text-rose-300"
                        />
                      </td>
                      <td className="px-3.5 py-2">
                        <div className="flex items-center gap-1.5">
                          <input
                            type="number"
                            min="1"
                            value={
                              timingModalConfig.critical_duration_hours || 4
                            }
                            onChange={(e) =>
                              setTimingModalConfig({
                                ...timingModalConfig,
                                critical_duration_hours: e.target.value,
                              })
                            }
                            className="h-8.5 w-20 rounded-lg border border-rose-200 dark:border-rose-900/60 bg-white dark:bg-slate-900 px-2 text-xs font-mono font-semibold text-rose-700 dark:text-rose-300"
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

            {/* Escalation Thresholds */}
            <div className="p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/60 dark:bg-slate-800/40 space-y-3">
              <div>
                <h4 className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
                  <Shield className="h-3.5 w-3.5 text-primary" />
                  Automated Escalation Chain
                </h4>
                <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                  Target expired &rarr; Immediate App Manager Alert &rarr; +
                  {timingModalConfig.app_manager_escalation_hours || 24}h &rarr;
                  App Manager (2nd Alert) &rarr; +
                  {timingModalConfig.admin_escalation_hours || 48}h &rarr; Admin
                  Escalation.
                </p>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                    App Manager 2nd Alert after overdue by (hours)
                  </label>
                  <div className="flex items-center gap-2">
                    <input
                      type="number"
                      min="1"
                      value={
                        timingModalConfig.app_manager_escalation_hours || 24
                      }
                      onChange={(e) =>
                        setTimingModalConfig({
                          ...timingModalConfig,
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
                </div>

                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="block text-xs font-bold text-slate-700 dark:text-slate-300">
                      Notify Admin after overdue by (hours)
                    </label>
                    {!isAdmin && (
                      <span className="text-[10px] font-semibold text-slate-500 bg-slate-200 dark:bg-slate-700 px-1.5 py-0.5 rounded">
                        Admin Only
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    <input
                      type="number"
                      min="1"
                      value={timingModalConfig.admin_escalation_hours || 48}
                      disabled={!isAdmin}
                      readOnly={!isAdmin}
                      onChange={(e) =>
                        setTimingModalConfig({
                          ...timingModalConfig,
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
                </div>
              </div>
            </div>

            <div className="mt-6 flex justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
              <Button
                type="button"
                variant="subtle"
                onClick={() => setTimingModalDept(null)}
                disabled={timingModalSaving}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variant="primary"
                disabled={timingModalSaving}
              >
                {timingModalSaving
                  ? "Saving Settings..."
                  : "Save Timings & SLA"}
              </Button>
            </div>
          </form>
        )}
      </div>
    </Modal>
  );
}
