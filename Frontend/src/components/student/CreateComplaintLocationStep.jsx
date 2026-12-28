import Select from "../Select.jsx";

export default function CreateComplaintLocationStep({
  recentPlaceIds,
  locations,
  locationVal,
  setValue,
  locSearch,
  setLocSearch,
  errors,
  register,
  groupedLocations,
  isRestrictedLocationOnly,
  selectedLoc,
  isOutsideHostel,
  outsideHostelConfirmed,
  setOutsideHostelConfirmed,
  user,
}) {
  return (
    <div className="space-y-3">
      {recentPlaceIds.length > 0 && (
        <div>
          <span className="text-[11px] font-semibold text-slate-500 dark:text-slate-400 block mb-1.5">
            📍 You recently reported from:
          </span>
          <div className="flex flex-wrap gap-1.5">
            {recentPlaceIds.map((rId) => {
              const rLoc = locations.find((l) => l.location_id === rId);
              if (!rLoc) return null;
              return (
                <button
                  key={rId}
                  type="button"
                  onClick={() => {
                    setValue("location_id", rId);
                    setValue("department_id", "");
                    setValue("complaint_type", "");
                  }}
                  className={`px-2.5 py-1 text-xs rounded-lg border font-medium transition-colors cursor-pointer ${
                    locationVal === rId
                      ? "bg-primary text-white border-primary shadow-xs"
                      : "bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 border-slate-200 dark:border-slate-700 hover:bg-slate-200 dark:hover:bg-slate-700"
                  }`}
                >
                  {rLoc.name}
                </button>
              );
            })}
          </div>
        </div>
      )}

      <input
        type="text"
        placeholder="Search locations (e.g. Mess, Block A, Room 204)..."
        value={locSearch}
        onChange={(e) => setLocSearch(e.target.value)}
        className="h-9 w-full rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs text-slate-900 dark:text-slate-100 placeholder-slate-400 focus:border-primary focus:ring-1 focus:ring-primary outline-none"
      />

      <Select
        label="Step 1 — Select Location"
        error={errors.location_id?.message}
        {...register("location_id", {
          required: "Location is required.",
          onChange: () => {
            setValue("department_id", "");
            setValue("complaint_type", "");
          },
        })}
      >
        <option value="">Choose Location</option>
        {groupedLocations.map((group) => (
          <optgroup key={group.type_name} label={group.type_name}>
            {group.locations.map((loc) => (
              <option key={loc.location_id} value={loc.location_id}>
                {loc.name}
              </option>
            ))}
          </optgroup>
        ))}
      </Select>

      {isRestrictedLocationOnly && (
        <div className="p-3.5 rounded-xl border border-rose-300 dark:border-rose-800 bg-rose-50 dark:bg-rose-950/30 flex items-start gap-2.5 text-xs text-rose-800 dark:text-rose-200">
          <span className="text-base shrink-0 mt-0.5">🚫</span>
          <div>
            <span className="font-bold">Submission Restricted:</span>{" "}
            {selectedLoc?.name} only accepts complaints from its registered
            residents or assigned students. As a non-resident, you cannot submit
            complaints for this location.
          </div>
        </div>
      )}

      {isOutsideHostel && !outsideHostelConfirmed && (
        <div className="p-3 rounded-xl border border-amber-300 dark:border-amber-800 bg-amber-50 dark:bg-amber-950/30 flex items-center justify-between gap-3 text-xs">
          <div className="text-amber-800 dark:text-amber-300">
            <span className="font-bold">⚠️ Different Location:</span> This is{" "}
            <strong>
              {locations.find((l) => l.location_id === locationVal)?.name ||
                locationVal}
            </strong>
            . You live in{" "}
            <strong>
              {locations.find((l) => l.location_id === user?.location_id)
                ?.name || user?.location_id}
            </strong>
            . Report for{" "}
            {locations.find((l) => l.location_id === locationVal)?.name ||
              locationVal}
            ?
          </div>
          <button
            type="button"
            onClick={() => setOutsideHostelConfirmed(true)}
            className="shrink-0 px-3 py-1 bg-amber-600 hover:bg-amber-700 text-white font-semibold rounded-lg text-xs cursor-pointer shadow-xs"
          >
            Yes, continue
          </button>
        </div>
      )}

      <div>
        <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-1.5">
          Exact Spot (Optional)
        </label>
        <input
          type="text"
          placeholder="e.g. Floor 2, Right bathroom, 2nd tap from door, Room 204..."
          className="h-10 w-full rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 px-3.5 text-xs font-medium text-slate-900 dark:text-slate-100 outline-none focus:border-primary focus:ring-1 focus:ring-primary"
          {...register("exact_spot")}
        />
        <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
          Helps the coordinator locate the issue immediately without having to
          call or ask.
        </p>
      </div>
    </div>
  );
}
