import { useMemo } from "react";
import { Clock } from "lucide-react";

export default function CleanTimeSelect({ value, onChange, className = "" }) {
  // Common hourly options with standard formatting
  const timeOptions = useMemo(() => {
    const list = [];
    for (let h = 0; h < 24; h++) {
      const hh = String(h).padStart(2, "0");
      const hour12 = h === 0 ? 12 : h > 12 ? h - 12 : h;
      const ampm = h >= 12 ? "PM" : "AM";
      list.push({ value: `${hh}:00`, label: `${hour12}:00 ${ampm}` });
      if (h === 23) {
        list.push({ value: `23:59`, label: `11:59 PM (Midnight)` });
      }
    }
    return list;
  }, []);

  return (
    <div className="relative inline-flex items-center">
      <select
        value={value || "10:00"}
        onChange={(e) => onChange(e.target.value)}
        className={`appearance-none h-8.5 pl-2.5 pr-7 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs font-semibold text-slate-800 dark:text-slate-200 shadow-2xs hover:border-primary/50 focus:border-primary focus:ring-1 focus:ring-primary/20 outline-none transition-all cursor-pointer ${className}`}
      >
        {timeOptions.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
        {/* Fallback if a custom value isn't in hourly presets */}
        {value && !timeOptions.some((o) => o.value === value) && (
          <option value={value}>{value}</option>
        )}
      </select>
      <Clock className="pointer-events-none absolute right-2 h-3.5 w-3.5 text-slate-400" />
    </div>
  );
}
