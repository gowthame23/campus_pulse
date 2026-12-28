import { MapPin } from "lucide-react";

export default function LocationSelectorBox({
  locations = [],
  selectedIds,
  setSelectedIds,
}) {
  const allLocations = locations;
  const toggleLoc = (locId) => {
    setSelectedIds((prev) =>
      prev.includes(locId)
        ? prev.filter((id) => id !== locId)
        : [...prev, locId],
    );
  };

  const selectAll = () => {
    setSelectedIds(allLocations.map((l) => l.location_id));
  };

  const deselectAll = () => {
    setSelectedIds([]);
  };

  return (
    <div className="border border-slate-200 dark:border-slate-800 rounded-xl p-4 bg-slate-50/50 dark:bg-slate-900/50">
      <div className="flex items-center justify-between mb-3">
        <div>
          <h4 className="text-xs font-bold text-slate-800 dark:text-slate-200 flex items-center gap-1.5">
            <MapPin className="h-4 w-4 text-primary" />
            Operating Campus Locations ({selectedIds.length} Selected)
          </h4>
          <p className="text-[11px] text-slate-500 dark:text-slate-400">
            Select which campus locations this department operates in.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={selectAll}
            className="px-2.5 py-1 text-[11px] font-semibold rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-100"
          >
            Select All
          </button>
          <button
            type="button"
            onClick={deselectAll}
            className="px-2.5 py-1 text-[11px] font-semibold rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-100"
          >
            Clear
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2 max-h-48 overflow-y-auto pr-1">
        {allLocations.map((loc) => {
          const isChecked = selectedIds.includes(loc.location_id);
          return (
            <label
              key={loc.location_id}
              className={`flex items-center gap-2.5 p-2 rounded-lg border text-xs cursor-pointer transition-colors ${
                isChecked
                  ? "bg-primary/10 border-primary/40 text-primary font-bold dark:bg-primary/20"
                  : "bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300 hover:border-slate-300"
              }`}
            >
              <input
                type="checkbox"
                checked={isChecked}
                onChange={() => toggleLoc(loc.location_id)}
                className="rounded border-slate-300 text-primary focus:ring-primary h-3.5 w-3.5"
              />
              <span className="truncate">{loc.name}</span>
              <span className="text-[10px] text-slate-400 ml-auto shrink-0 uppercase">
                {loc.location_type || "Campus"}
              </span>
            </label>
          );
        })}
      </div>
    </div>
  );
}
