import { Building, ChevronDown, MapPin, Network } from "lucide-react";
import Card from "../Card.jsx";
import EmptyState from "../EmptyState.jsx";
import Table from "../Table.jsx";

export default function DepartmentHierarchyView({
  data,
  loading,
  viewMode,
  showArchived,
  selectedLocation,
  setSelectedLocation,
  expandedLocations,
  setExpandedLocations,
  toggleLocationExpand,
  expandAllLocations,
  collapseAllLocations,
  filteredDepartments,
  mappingGridColumns,
  columns,
}) {
  if (loading) return null;
  return (
    <div className="grid gap-6">
      {(() => {
        const rawLocations = data?.locations || [];
        const allDepartments = data?.departments || [];
        const rawDepartments = showArchived
          ? allDepartments.filter((d) => d.archived === true)
          : allDepartments.filter((d) => !d.archived);

        const filteredByLoc = filteredDepartments;

        if (viewMode === "grid") {
          return (
            <Card className="!p-6">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-slate-100 dark:border-slate-800 mb-4">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-primary/10 text-primary">
                    <Network className="h-5 w-5" />
                  </div>
                  <div>
                    <h2 className="text-base font-bold text-slate-900 dark:text-slate-100">
                      Central Department Directory
                    </h2>
                    <p className="text-xs text-slate-500 dark:text-slate-400 font-medium mt-0.5">
                      Campus-wide departments, operating location coverage,
                      eligible workforce, and coordinators
                    </p>
                  </div>
                </div>
                <div className="text-xs text-slate-500 font-semibold">
                  Showing {filteredByLoc.length} central department
                  {filteredByLoc.length === 1 ? "" : "s"}
                </div>
              </div>

              {filteredByLoc.length === 0 ? (
                <EmptyState
                  title={
                    showArchived
                      ? "No archived departments found"
                      : "No departments found"
                  }
                  description={
                    showArchived
                      ? "There are currently no archived departments."
                      : "Try selecting another location or configure a new department above."
                  }
                />
              ) : (
                <Table
                  columns={mappingGridColumns}
                  rows={filteredByLoc}
                  getRowKey={(row) => row.department_id}
                />
              )}
            </Card>
          );
        }

        const sortedLocations = [...rawLocations].sort((a, b) =>
          (a.name || "").localeCompare(b.name || ""),
        );

        const targetLocations = selectedLocation
          ? sortedLocations.filter((l) => l.location_id === selectedLocation)
          : sortedLocations;

        if (targetLocations.length === 0 || rawDepartments.length === 0) {
          return (
            <EmptyState
              title={
                showArchived
                  ? "No archived departments found"
                  : "No departments found"
              }
              description={
                showArchived
                  ? "There are currently no archived departments."
                  : "Try selecting another location or toggling 'Archived'."
              }
            />
          );
        }

        return (
          <div className="grid gap-5">
            {/* Location Quick Navigation Directory */}
            <div className="p-3.5 sm:p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200/90 dark:border-slate-800 shadow-2xs space-y-3">
              <div className="flex items-center justify-between gap-3 flex-wrap">
                <div className="flex items-center gap-2 text-xs font-bold text-slate-800 dark:text-slate-200">
                  <div className="p-1.5 rounded-lg bg-primary/10 text-primary">
                    <Building className="h-4 w-4" />
                  </div>
                  <span>
                    Campus Locations Directory ({sortedLocations.length})
                  </span>
                  <span className="hidden sm:inline text-[11px] font-normal text-slate-500 dark:text-slate-400">
                    &bull; Click any location to filter and expand its
                    departments
                  </span>
                </div>

                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => expandAllLocations(sortedLocations)}
                    className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors cursor-pointer text-[11px] font-bold border border-slate-200/70 dark:border-slate-700"
                    title="Expand all locations"
                  >
                    Expand All
                  </button>
                  <button
                    type="button"
                    onClick={collapseAllLocations}
                    className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors cursor-pointer text-[11px] font-bold border border-slate-200/70 dark:border-slate-700"
                    title="Collapse all locations"
                  >
                    Collapse All
                  </button>
                </div>
              </div>

              {/* Location Pills Navigation */}
              <div className="flex items-center gap-2 overflow-x-auto pb-1 pt-0.5 no-scrollbar flex-wrap">
                <button
                  type="button"
                  onClick={() => {
                    setSelectedLocation("");
                  }}
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold transition-all cursor-pointer shadow-2xs ${
                    !selectedLocation
                      ? "bg-primary text-white shadow-sm ring-2 ring-primary/20"
                      : "bg-slate-50 dark:bg-slate-800/80 text-slate-700 dark:text-slate-300 border border-slate-200/90 dark:border-slate-700 hover:border-primary/50"
                  }`}
                >
                  <span>All Locations</span>
                  <span
                    className={`text-[10px] px-1.5 py-0.2 rounded-full font-bold ${
                      !selectedLocation
                        ? "bg-white/20 text-white"
                        : "bg-slate-200/80 dark:bg-slate-700 text-slate-600 dark:text-slate-300"
                    }`}
                  >
                    {sortedLocations.length}
                  </span>
                </button>

                {sortedLocations.map((loc) => {
                  const count = rawDepartments.filter(
                    (d) =>
                      (d.location_ids || []).includes(loc.location_id) ||
                      d.location_id === loc.location_id,
                  ).length;
                  const isSelected = selectedLocation === loc.location_id;
                  const isExpanded =
                    isSelected || !!expandedLocations[loc.location_id];

                  return (
                    <button
                      key={loc.location_id}
                      type="button"
                      onClick={() => {
                        if (selectedLocation === loc.location_id) {
                          toggleLocationExpand(loc.location_id);
                        } else {
                          setSelectedLocation(loc.location_id);
                          setExpandedLocations((prev) => ({
                            ...prev,
                            [loc.location_id]: true,
                          }));
                        }
                      }}
                      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold transition-all cursor-pointer shadow-2xs ${
                        isSelected
                          ? "bg-primary text-white shadow-sm ring-2 ring-primary/20"
                          : isExpanded
                            ? "bg-primary/10 text-primary border border-primary/30 dark:bg-primary/20 dark:border-primary/50 font-bold"
                            : "bg-slate-50 dark:bg-slate-800/80 text-slate-700 dark:text-slate-300 border border-slate-200/90 dark:border-slate-700 hover:border-slate-300"
                      }`}
                      title={`Click to view departments operating at ${loc.name}`}
                    >
                      <MapPin className="h-3 w-3 shrink-0" />
                      <span>{loc.name}</span>
                      <span
                        className={`text-[10px] px-1.5 py-0.2 rounded-full font-bold ${
                          isSelected
                            ? "bg-white/20 text-white"
                            : "bg-slate-200/80 dark:bg-slate-700 text-slate-600 dark:text-slate-300"
                        }`}
                      >
                        {count}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Collapsible Location Cards */}
            {targetLocations.map((loc) => {
              const locDepts = rawDepartments.filter(
                (d) =>
                  (d.location_ids || []).includes(loc.location_id) ||
                  d.location_id === loc.location_id,
              );
              const isExpanded =
                selectedLocation === loc.location_id ||
                !!expandedLocations[loc.location_id];

              return (
                <Card
                  key={loc.location_id}
                  className="!p-0 overflow-hidden border border-slate-200/90 dark:border-slate-800 shadow-2xs transition-shadow duration-200 hover:shadow-xs"
                >
                  {/* Clickable Header for Expand / Collapse */}
                  <button
                    type="button"
                    onClick={() => toggleLocationExpand(loc.location_id)}
                    className="w-full flex items-center justify-between p-4 sm:p-5 text-left bg-white dark:bg-slate-900 hover:bg-slate-50/90 dark:hover:bg-slate-800/50 transition-colors cursor-pointer select-none"
                    aria-expanded={isExpanded}
                  >
                    <div className="flex items-center gap-3.5 min-w-0">
                      <div
                        className={`p-2.5 rounded-xl transition-all duration-200 ${
                          isExpanded
                            ? "bg-primary text-white shadow-xs scale-105"
                            : "bg-primary/10 text-primary"
                        }`}
                      >
                        <MapPin className="h-5 w-5" />
                      </div>
                      <div className="min-w-0">
                        <div className="flex items-center gap-2 flex-wrap">
                          <h2 className="text-base font-bold text-slate-900 dark:text-slate-100 truncate">
                            🏢 {loc.name}
                          </h2>
                          {loc.type && (
                            <span className="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 border border-slate-200/80 dark:border-slate-700">
                              {loc.type}
                            </span>
                          )}
                        </div>
                        <p className="text-xs text-slate-500 dark:text-slate-400 font-medium mt-0.5">
                          {locDepts.length} central department
                          {locDepts.length === 1 ? "" : "s"} operating at this
                          location
                        </p>
                      </div>
                    </div>

                    <div className="flex items-center gap-2.5 shrink-0">
                      <span className="hidden sm:inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border border-slate-200/80 dark:border-slate-700">
                        {locDepts.length} Depts
                      </span>
                      <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-600 dark:text-slate-300 bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 px-3 py-1.5 rounded-lg border border-slate-200/80 dark:border-slate-700 transition-colors">
                        <span>{isExpanded ? "Collapse" : "Expand"}</span>
                        <ChevronDown
                          className={`h-4 w-4 transition-transform duration-200 ${
                            isExpanded ? "rotate-180 text-primary" : ""
                          }`}
                        />
                      </div>
                    </div>
                  </button>

                  {/* Expanded Departments Table */}
                  {isExpanded && (
                    <div className="p-4 sm:p-6 border-t border-slate-100 dark:border-slate-800 bg-slate-50/30 dark:bg-slate-900/40">
                      {locDepts.length === 0 ? (
                        <div className="py-6 text-center text-xs font-medium text-slate-400 dark:text-slate-500 bg-slate-50/50 dark:bg-slate-900/50 rounded-xl border border-dashed border-slate-200 dark:border-slate-800">
                          No departments operating at {loc.name} yet. Use
                          "Manage Locations" or the Locations page to assign
                          departments.
                        </div>
                      ) : (
                        <Table
                          columns={columns}
                          rows={locDepts}
                          getRowKey={(row) => row.department_id}
                        />
                      )}
                    </div>
                  )}
                </Card>
              );
            })}
          </div>
        );
      })()}
    </div>
  );
}
