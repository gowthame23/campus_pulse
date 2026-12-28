import {
  AlertTriangle,
  ArrowRightLeft,
  Check,
  MapPin,
  Search,
  X,
} from "lucide-react";
import Button from "../Button.jsx";

export default function UserMultiLocationModal({
  data,
  manageLocationsUser,
  setManageLocationsUser,
  selectedLocationsList,
  reallocatedFromOthers,
  modalLocationQuery,
  setModalLocationQuery,
  modalFilterStatus,
  setModalFilterStatus,
  countSelf,
  countOther,
  countUnassigned,
  handleSelectAllLocations,
  handleSelectUnallottedOnly,
  handleClearAllLocations,
  displayedModalLocations,
  locationAllotmentInfo,
  handleToggleLocationItem,
  handleSaveAssignedLocations,
  savingAssignedLocations,
}) {
  if (!manageLocationsUser) return null;
  return (
    <>
      {manageLocationsUser &&
        (() => {
          const isModalUserAppMgr =
            (manageLocationsUser?.role || "").toLowerCase() === "app_manager";
          const peerRoleLabel = isModalUserAppMgr ? "App Manager" : "Warden";
          const peerRolePlural = isModalUserAppMgr ? "App Managers" : "Wardens";
          const otherRoleLabel = isModalUserAppMgr ? "Warden" : "App Manager";

          return (
            <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-sm animate-in fade-in duration-200">
              <div className="w-full max-w-2xl rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-2xl space-y-4 max-h-[90vh] flex flex-col">
                {/* Header */}
                <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800 shrink-0">
                  <div>
                    <h3 className="text-base font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                      <MapPin className="h-5 w-5 text-primary" />
                      Manage Assigned Locations
                    </h3>
                    <p className="text-[11px] text-slate-500 mt-0.5">
                      Strictly compared between{" "}
                      <span className="font-semibold text-slate-700 dark:text-slate-300">
                        {peerRolePlural}
                      </span>
                      . ({otherRoleLabel} assignments are independent).
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => setManageLocationsUser(null)}
                    className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 p-1 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                  >
                    <X className="h-5 w-5" />
                  </button>
                </div>

                {/* User Identity & Comparison Scope Card */}
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-100 dark:border-slate-800 text-xs space-y-1.5 shrink-0">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <p className="font-bold text-slate-800 dark:text-slate-200">
                        {manageLocationsUser.name}
                      </p>
                      <span className="px-2 py-0.5 rounded text-[10px] font-semibold uppercase bg-primary/10 text-primary">
                        {manageLocationsUser.role?.replace(/_/g, " ")}
                      </span>
                    </div>
                    <span className="text-[11px] font-semibold text-slate-600 dark:text-slate-400">
                      {selectedLocationsList.length} of{" "}
                      {(data?.locations || []).length} locations selected
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-slate-500 text-[11px]">
                    <span>
                      {manageLocationsUser.email} &bull;{" "}
                      {manageLocationsUser.user_id}
                    </span>
                    <span>
                      Comparison:{" "}
                      <strong className="text-primary">
                        {peerRoleLabel} vs {peerRoleLabel}
                      </strong>
                    </span>
                  </div>
                </div>

                {/* Reallocation Warning Banner when peer-allotted locations are selected */}
                {reallocatedFromOthers.length > 0 && (
                  <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs text-amber-900 dark:text-amber-200 flex items-start gap-2.5 shrink-0 animate-in fade-in">
                    <AlertTriangle className="h-4 w-4 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
                    <div className="space-y-1 w-full">
                      <p className="font-bold text-amber-900 dark:text-amber-100">
                        Reallocation Alert: {reallocatedFromOthers.length}{" "}
                        {reallocatedFromOthers.length === 1
                          ? "location"
                          : "locations"}{" "}
                        already allotted to another {peerRoleLabel}
                      </p>
                      <p className="text-[11px] opacity-90 leading-relaxed">
                        Saving will reassign ownership to{" "}
                        <strong>{manageLocationsUser.name}</strong> and remove{" "}
                        {reallocatedFromOthers.length === 1 ? "it" : "them"}{" "}
                        from the previous {peerRoleLabel}&apos;s profile
                        cleanly:
                      </p>
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {reallocatedFromOthers.map((item) => (
                          <span
                            key={item.locationId}
                            className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-semibold bg-amber-100 dark:bg-amber-900/60 text-amber-950 dark:text-amber-200 border border-amber-300 dark:border-amber-700"
                          >
                            <ArrowRightLeft className="h-3 w-3" />
                            <span>{item.locationName}</span>
                            <span className="opacity-70">
                              &larr;{" "}
                              {item.info?.assignedUser?.name ||
                                "Other " + peerRoleLabel}
                            </span>
                          </span>
                        ))}
                      </div>
                    </div>
                  </div>
                )}

                {/* Search and Filters */}
                <div className="space-y-2 shrink-0">
                  <div className="relative">
                    <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                    <input
                      type="text"
                      value={modalLocationQuery}
                      onChange={(e) => setModalLocationQuery(e.target.value)}
                      placeholder={`Search locations by name, ID, or current ${peerRoleLabel}...`}
                      className="h-9 w-full pl-9 pr-3 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-xs text-slate-800 dark:text-slate-200 placeholder-slate-400 focus:outline-none focus:border-primary"
                    />
                    {modalLocationQuery && (
                      <button
                        type="button"
                        onClick={() => setModalLocationQuery("")}
                        className="absolute right-2.5 top-2.5 text-slate-400 hover:text-slate-600"
                      >
                        <X className="h-4 w-4" />
                      </button>
                    )}
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                    {/* Status Pills */}
                    <div className="flex flex-wrap gap-1">
                      <button
                        type="button"
                        onClick={() => setModalFilterStatus("all")}
                        className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold transition-all ${
                          modalFilterStatus === "all"
                            ? "bg-slate-900 text-white dark:bg-slate-100 dark:text-slate-900"
                            : "bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-700"
                        }`}
                      >
                        All ({(data?.locations || []).length})
                      </button>
                      <button
                        type="button"
                        onClick={() => setModalFilterStatus("self")}
                        className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold transition-all ${
                          modalFilterStatus === "self"
                            ? "bg-emerald-600 text-white"
                            : "bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 hover:bg-emerald-100 border border-emerald-200/50"
                        }`}
                      >
                        Allotted to User ({countSelf})
                      </button>
                      <button
                        type="button"
                        onClick={() => setModalFilterStatus("other")}
                        className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold transition-all ${
                          modalFilterStatus === "other"
                            ? "bg-amber-600 text-white"
                            : "bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 hover:bg-amber-100 border border-amber-200/50"
                        }`}
                      >
                        Allotted to other {peerRolePlural} ({countOther})
                      </button>
                      <button
                        type="button"
                        onClick={() => setModalFilterStatus("unassigned")}
                        className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold transition-all ${
                          modalFilterStatus === "unassigned"
                            ? "bg-primary text-white"
                            : "bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-700"
                        }`}
                      >
                        Unallotted ({countUnassigned})
                      </button>
                    </div>

                    {/* Batch Selection Actions */}
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={handleSelectAllLocations}
                        className="text-xs text-primary hover:underline font-semibold"
                      >
                        Select All
                      </button>
                      <span className="text-slate-300">&bull;</span>
                      <button
                        type="button"
                        onClick={handleSelectUnallottedOnly}
                        className="text-xs text-emerald-600 dark:text-emerald-400 hover:underline font-semibold"
                        title="Select unallotted locations and currently held locations, avoiding reallocations from others"
                      >
                        Unallotted &amp; Mine
                      </button>
                      <span className="text-slate-300">&bull;</span>
                      <button
                        type="button"
                        onClick={handleClearAllLocations}
                        className="text-xs text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 font-semibold"
                      >
                        Clear
                      </button>
                    </div>
                  </div>
                </div>

                {/* Location Cards List */}
                <div className="overflow-y-auto pr-1 space-y-2 flex-1 min-h-[220px]">
                  {displayedModalLocations.length === 0 ? (
                    <div className="py-8 text-center text-xs text-slate-400">
                      No locations found matching your filter or search query.
                    </div>
                  ) : (
                    displayedModalLocations.map((loc) => {
                      const isSelected = selectedLocationsList.includes(
                        loc.location_id,
                      );
                      const info = locationAllotmentInfo[loc.location_id] || {
                        status: "unassigned",
                      };
                      const isOther = info.status === "other";
                      const isSelf = info.status === "self";
                      const isReallocating = isSelected && isOther;

                      let cardBorder =
                        "border-slate-100 dark:border-slate-800 bg-white dark:bg-slate-900";
                      if (isReallocating) {
                        cardBorder =
                          "border-amber-400/80 bg-amber-50/50 dark:bg-amber-950/20";
                      } else if (isSelected) {
                        cardBorder =
                          "border-primary/50 bg-primary/5 dark:bg-primary/10";
                      }

                      return (
                        <label
                          key={loc.location_id}
                          className={`flex items-center justify-between p-3 rounded-xl border text-xs cursor-pointer transition-all ${cardBorder} hover:shadow-xs`}
                        >
                          <div className="flex items-center gap-3">
                            <input
                              type="checkbox"
                              checked={isSelected}
                              onChange={() =>
                                handleToggleLocationItem(loc.location_id)
                              }
                              className="h-4 w-4 rounded border-slate-300 text-primary focus:ring-primary cursor-pointer shrink-0"
                            />
                            <div>
                              <div className="flex items-center gap-2">
                                <p className="font-bold text-slate-800 dark:text-slate-200">
                                  {loc.name}
                                </p>
                                {loc.location_type && (
                                  <span className="px-1.5 py-0.2 rounded text-[10px] font-semibold bg-slate-100 dark:bg-slate-800 text-slate-500">
                                    {loc.location_type}
                                  </span>
                                )}
                              </div>
                              <p className="text-[11px] text-slate-400 font-mono">
                                ID: {loc.location_id}
                              </p>
                            </div>
                          </div>

                          {/* Allotment Status Badges */}
                          <div className="flex flex-col items-end gap-1">
                            {isSelf && (
                              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border border-emerald-200/60 dark:border-emerald-800/60">
                                <Check className="h-3 w-3" />
                                Currently Allotted
                              </span>
                            )}

                            {isOther && (
                              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-semibold bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 border border-amber-200/60 dark:border-amber-800/60">
                                <AlertTriangle className="h-3 w-3 text-amber-600 dark:text-amber-400" />
                                Allotted to:{" "}
                                {info.assignedUser?.name ||
                                  "Another " + peerRoleLabel}
                              </span>
                            )}

                            {isReallocating && (
                              <span className="inline-flex items-center gap-1 text-[10px] font-bold text-amber-600 dark:text-amber-400">
                                <ArrowRightLeft className="h-3 w-3" />
                                Will reassign from{" "}
                                {info.assignedUser?.name || "other"}
                              </span>
                            )}

                            {info.status === "unassigned" && (
                              <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-slate-100 dark:bg-slate-800 text-slate-500">
                                {isSelected
                                  ? "Newly Allotting"
                                  : "Available (Unallotted)"}
                              </span>
                            )}
                          </div>
                        </label>
                      );
                    })
                  )}
                </div>

                {/* Footer */}
                <div className="flex items-center justify-between pt-3 border-t border-slate-100 dark:border-slate-800 shrink-0">
                  <div className="text-[11px] text-slate-500">
                    {reallocatedFromOthers.length > 0 ? (
                      <span className="text-amber-600 dark:text-amber-400 font-semibold flex items-center gap-1">
                        <AlertTriangle className="h-3.5 w-3.5" />
                        {reallocatedFromOthers.length}{" "}
                        {reallocatedFromOthers.length === 1
                          ? "reallocation"
                          : "reallocations"}{" "}
                        pending
                      </span>
                    ) : (
                      <span>
                        {selectedLocationsList.length} locations selected
                      </span>
                    )}
                  </div>
                  <div className="flex justify-end gap-2">
                    <Button
                      variant="subtle"
                      size="sm"
                      type="button"
                      onClick={() => setManageLocationsUser(null)}
                    >
                      Cancel
                    </Button>
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={handleSaveAssignedLocations}
                      disabled={savingAssignedLocations}
                    >
                      {savingAssignedLocations
                        ? "Saving Assignments..."
                        : reallocatedFromOthers.length > 0
                          ? `Save & Reallocate (${selectedLocationsList.length} Selected, ${reallocatedFromOthers.length} Transfer${reallocatedFromOthers.length > 1 ? "s" : ""})`
                          : `Save Locations (${selectedLocationsList.length} Selected)`}
                    </Button>
                  </div>
                </div>
              </div>
            </div>
          );
        })()}
    </>
  );
}
