import { Building, ChevronDown, ChevronUp, Plus, Tag, X } from "lucide-react";
import Button from "../Button.jsx";

export default function DepartmentConfigSection({ deptsList, setDeptsList }) {
  const toggleEnable = (idx) => {
    setDeptsList((prev) =>
      prev.map((d, i) => (i === idx ? { ...d, enabled: !d.enabled } : d)),
    );
  };

  const toggleExpand = (idx) => {
    setDeptsList((prev) =>
      prev.map((d, i) => (i === idx ? { ...d, expanded: !d.expanded } : d)),
    );
  };

  const updateSla = (idx, val) => {
    setDeptsList((prev) =>
      prev.map((d, i) => (i === idx ? { ...d, sla_days: val } : d)),
    );
  };

  const removeIssue = (deptIdx, issueIdx) => {
    setDeptsList((prev) =>
      prev.map((d, i) => {
        if (i !== deptIdx) return d;
        const nextIssues = [...d.complaint_types];
        nextIssues.splice(issueIdx, 1);
        return { ...d, complaint_types: nextIssues };
      }),
    );
  };

  const addIssue = (deptIdx) => {
    setDeptsList((prev) =>
      prev.map((d, i) => {
        if (i !== deptIdx) return d;
        if (!d.newIssueInput || !d.newIssueInput.trim()) return d;
        const trimmed = d.newIssueInput.trim();
        if (d.complaint_types.includes(trimmed)) return d;
        return {
          ...d,
          complaint_types: [...d.complaint_types, trimmed],
          newIssueInput: "",
        };
      }),
    );
  };

  const addCustomDepartment = () => {
    setDeptsList((prev) => [
      ...prev,
      {
        name: "New Department",
        sla_days: 2,
        complaint_types: ["General Issue"],
        enabled: true,
        expanded: true,
        newIssueInput: "",
      },
    ]);
  };

  return (
    <div className="mt-2 space-y-3">
      <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-2">
        <div>
          <h4 className="text-xs font-bold text-slate-800 dark:text-slate-200 uppercase tracking-wider flex items-center gap-1.5">
            <Building className="h-3.5 w-3.5 text-indigo-500" />
            Departments & Complaint Categories
          </h4>
          <p className="text-[11px] text-slate-500 font-medium">
            Configure which departments and complaint issues will be available
            for this location.
          </p>
        </div>
        <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700 dark:bg-indigo-900/40 dark:text-indigo-300">
          {deptsList.filter((d) => d.enabled).length} Active
        </span>
      </div>

      <div className="max-h-[300px] overflow-y-auto pr-1 space-y-2.5">
        {deptsList.map((dept, idx) => (
          <div
            key={idx}
            className={`rounded-xl border p-3 transition-all ${
              dept.enabled
                ? "border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 shadow-sm"
                : "border-slate-200/50 dark:border-slate-800/50 bg-slate-50/50 dark:bg-slate-900/30 opacity-60"
            }`}
          >
            <div className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-2.5 min-w-0 flex-1">
                <input
                  type="checkbox"
                  checked={dept.enabled}
                  onChange={() => toggleEnable(idx)}
                  className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500 shrink-0"
                />
                <input
                  type="text"
                  value={dept.name}
                  onChange={(e) => {
                    const val = e.target.value;
                    setDeptsList((prev) =>
                      prev.map((d, i) => (i === idx ? { ...d, name: val } : d)),
                    );
                  }}
                  placeholder="Department Name"
                  className="h-8 text-xs font-bold text-slate-800 dark:text-slate-100 bg-transparent border border-transparent hover:border-slate-300 dark:hover:border-slate-700 focus:border-indigo-500 rounded px-1.5 transition-colors outline-none w-full min-w-0"
                />
              </div>

              <div className="flex items-center gap-2 shrink-0">
                <div className="flex items-center gap-1 bg-slate-100 dark:bg-slate-800 px-2 py-1 rounded-lg">
                  <span className="text-[10px] font-semibold text-slate-500">
                    SLA:
                  </span>
                  <input
                    type="number"
                    min="1"
                    max="30"
                    value={dept.sla_days}
                    onChange={(e) => updateSla(idx, e.target.value)}
                    className="w-8 text-center text-xs font-bold text-slate-800 dark:text-slate-200 bg-transparent outline-none"
                  />
                  <span className="text-[10px] font-semibold text-slate-500">
                    d
                  </span>
                </div>

                <button
                  type="button"
                  onClick={() => toggleExpand(idx)}
                  className="flex items-center gap-1 text-[11px] font-bold text-indigo-600 dark:text-indigo-400 hover:text-indigo-800 dark:hover:text-indigo-300 bg-indigo-50 dark:bg-indigo-950/40 px-2 py-1 rounded-lg transition-colors"
                >
                  <span>{dept.complaint_types.length} issues</span>
                  {dept.expanded ? (
                    <ChevronUp className="h-3.5 w-3.5" />
                  ) : (
                    <ChevronDown className="h-3.5 w-3.5" />
                  )}
                </button>
              </div>
            </div>

            {dept.expanded && (
              <div className="mt-3 pt-3 border-t border-slate-100 dark:border-slate-800 space-y-2">
                <div className="flex flex-wrap gap-1.5">
                  {dept.complaint_types.map((issue, issueIdx) => (
                    <span
                      key={issueIdx}
                      className="inline-flex items-center gap-1 text-[11px] font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 px-2 py-0.5 rounded-md"
                    >
                      <Tag className="h-3 w-3 text-slate-400" />
                      <span>{issue}</span>
                      <button
                        type="button"
                        onClick={() => removeIssue(idx, issueIdx)}
                        className="hover:text-red-500 ml-0.5 text-slate-400"
                      >
                        <X className="h-3 w-3" />
                      </button>
                    </span>
                  ))}
                </div>

                <div className="flex items-center gap-2 pt-1">
                  <input
                    type="text"
                    placeholder="Add custom complaint issue/type..."
                    value={dept.newIssueInput || ""}
                    onChange={(e) => {
                      const val = e.target.value;
                      setDeptsList((prev) =>
                        prev.map((d, i) =>
                          i === idx ? { ...d, newIssueInput: val } : d,
                        ),
                      );
                    }}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        e.preventDefault();
                        addIssue(idx);
                      }
                    }}
                    className="h-8 text-xs flex-1 rounded-lg border border-slate-200 dark:border-slate-700 px-2.5 bg-white dark:bg-slate-900 outline-none focus:border-indigo-500"
                  />
                  <Button
                    type="button"
                    variant="subtle"
                    size="sm"
                    onClick={() => addIssue(idx)}
                    className="h-8 px-2.5 text-xs font-semibold shrink-0"
                  >
                    <Plus className="h-3.5 w-3.5 mr-1" />
                    Add Issue
                  </Button>
                </div>
              </div>
            )}
          </div>
        ))}
      </div>

      <Button
        type="button"
        variant="subtle"
        size="sm"
        onClick={addCustomDepartment}
        className="w-full h-9 border border-dashed border-slate-300 dark:border-slate-700 text-xs font-bold text-indigo-600 dark:text-indigo-400 hover:bg-indigo-50 dark:hover:bg-indigo-950/30"
      >
        <Plus className="h-3.5 w-3.5 mr-1.5" />+ Add Custom Department
      </Button>
    </div>
  );
}
