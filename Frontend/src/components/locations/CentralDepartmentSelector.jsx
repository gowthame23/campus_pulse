import { Layers } from "lucide-react";

export default function CentralDepartmentSelector({
  allDepts,
  selectedIds,
  setSelectedIds,
}) {
  const toggleDept = (deptId) => {
    setSelectedIds((prev) =>
      prev.includes(deptId)
        ? prev.filter((id) => id !== deptId)
        : [...prev, deptId],
    );
  };

  const selectAll = () => {
    setSelectedIds(allDepts.map((d) => d.department_id));
  };

  const deselectAll = () => {
    setSelectedIds([]);
  };

  return (
    <div className="border border-slate-200 dark:border-slate-800 rounded-xl p-4 bg-slate-50/50 dark:bg-slate-900/50">
      <div className="flex items-center justify-between mb-3">
        <div>
          <h4 className="text-xs font-bold text-slate-800 dark:text-slate-200 flex items-center gap-1.5">
            <Layers className="h-4 w-4 text-primary" />
            Operating Departments ({selectedIds.length} Selected)
          </h4>
          <p className="text-[11px] text-slate-500 dark:text-slate-400">
            Select which campus-wide departments operate at this location.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={selectAll}
            className="text-[11px] font-semibold text-primary hover:underline cursor-pointer"
          >
            Select All
          </button>
          <span className="text-slate-300 dark:text-slate-700">|</span>
          <button
            type="button"
            onClick={deselectAll}
            className="text-[11px] font-semibold text-slate-500 hover:underline cursor-pointer"
          >
            Clear
          </button>
        </div>
      </div>

      {allDepts.length === 0 ? (
        <div className="text-xs text-slate-400 italic py-2">
          No central departments found.
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 max-h-56 overflow-y-auto pr-1">
          {allDepts.map((dept) => {
            const isChecked = selectedIds.includes(dept.department_id);
            return (
              <label
                key={dept.department_id}
                className={`flex items-start gap-2.5 p-2 rounded-lg border text-xs cursor-pointer transition-all ${
                  isChecked
                    ? "bg-primary/5 border-primary/40 text-slate-900 dark:text-slate-100 font-semibold"
                    : "bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-400 hover:border-slate-300"
                }`}
              >
                <input
                  type="checkbox"
                  checked={isChecked}
                  onChange={() => toggleDept(dept.department_id)}
                  className="mt-0.5 h-3.5 w-3.5 rounded border-slate-300 text-primary focus:ring-primary"
                />
                <div className="min-w-0">
                  <span className="block truncate font-semibold">
                    {dept.name}
                  </span>
                  {dept.description && (
                    <span className="text-[10px] text-slate-400 block truncate font-normal">
                      {dept.description}
                    </span>
                  )}
                </div>
              </label>
            );
          })}
        </div>
      )}
    </div>
  );
}
