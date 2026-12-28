export function renderPriorityBadge(priority) {
  const p = priority || "Medium";
  let badgeClass =
    "bg-yellow-50 text-yellow-700 dark:bg-yellow-950/40 dark:text-yellow-300 border-yellow-200 dark:border-yellow-800";
  let dotClass = "bg-yellow-500";

  if (p === "Critical") {
    badgeClass =
      "bg-red-50 text-red-700 dark:bg-red-950/40 dark:text-red-300 border-red-200 dark:border-red-800";
    dotClass = "bg-red-500";
  } else if (p === "High") {
    badgeClass =
      "bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-300 border-amber-200 dark:border-amber-800";
    dotClass = "bg-amber-500";
  } else if (p === "Low") {
    badgeClass =
      "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800";
    dotClass = "bg-emerald-500";
  }

  return (
    <span
      className={`inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[9.5px] font-bold border shrink-0 ${badgeClass}`}
      title={`Priority: ${p}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full shrink-0 ${dotClass}`} />
      {p}
    </span>
  );
}
