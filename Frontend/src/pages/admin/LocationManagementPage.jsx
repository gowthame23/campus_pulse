import {
  Building,
  PlusCircle,
  RotateCw,
  Search,
  Upload,
  X,
} from "lucide-react";
import Button from "../../components/Button.jsx";
import Card from "../../components/Card.jsx";
import Loader from "../../components/Loader.jsx";
import PageHeader from "../../components/PageHeader.jsx";
import Table from "../../components/Table.jsx";
import TableToolbar from "../../components/TableToolbar.jsx";
import Toast from "../../components/Toast.jsx";
import LocationManagementModals from "../../components/locations/LocationManagementModals.jsx";
import { getLocationColumns } from "../../components/locations/locationTableColumns.jsx";
import {
  LOCATION_TYPES,
  getLocationType,
} from "../../constants/locationTemplates.js";
import { useLocationManagement } from "../../hooks/useLocationManagement.js";

export default function LocationManagementPage() {
  const vm = useLocationManagement();
  const {
    message,
    setMessage,
    error,
    setError,
    showArchived,
    setShowArchived,
    query,
    setQuery,
    selectedTypeFilter,
    setSelectedTypeFilter,
    setShowBulkImport,
    data,
    loading,
    reload,
    openCreateLocationModal,
    openCreateTypeModal,
    filteredLocations,
  } = vm;

  const columns = getLocationColumns(vm);

  return (
    <div className="grid gap-8">
      <div>
        <nav className="flex items-center gap-1.5 text-xs font-semibold text-slate-500 mb-2">
          <span>Dashboard</span>
          <span>&gt;</span>
          <span className="text-slate-800 dark:text-slate-100 font-bold">
            Locations
          </span>
        </nav>
        <PageHeader
          title="Location Configuration"
          description="Manage Location Types, physical campus locations, blocks, departments, and in-charge warden assignments."
        />
      </div>

      <Toast message={message} tone="success" onClose={() => setMessage("")} />
      <Toast message={error} tone="danger" onClose={() => setError("")} />

      <TableToolbar
        actions={
          <div className="flex flex-wrap items-center gap-3">
            <div className="relative min-w-[220px] flex-1">
              <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search location name, manager, warden..."
                className="h-10 w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 pl-10 pr-9 text-xs font-medium text-slate-800 dark:text-slate-100 placeholder:text-slate-400 outline-none focus:border-primary transition-colors"
              />
              {query && (
                <button
                  type="button"
                  onClick={() => setQuery("")}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 text-xs font-bold"
                >
                  <X className="h-4 w-4" />
                </button>
              )}
            </div>

            <select
              value={selectedTypeFilter}
              onChange={(e) => setSelectedTypeFilter(e.target.value)}
              className="h-10 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 text-xs font-semibold text-slate-700 dark:text-slate-200 outline-none focus:border-primary shrink-0"
            >
              <option value="">🏢 All Location Types</option>
              {LOCATION_TYPES.map((type) => (
                <option key={type} value={type}>
                  🏢 {type}
                </option>
              ))}
            </select>

            <Button
              variant="primary"
              size="sm"
              onClick={openCreateTypeModal}
              className="h-10 px-4 rounded-xl text-xs font-bold bg-indigo-600 hover:bg-indigo-700 text-white shrink-0"
            >
              <PlusCircle className="h-4 w-4 mr-1.5 shrink-0" />+ New Location
              Type
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setShowBulkImport(true)}
              className="h-10 px-4 rounded-xl text-xs font-bold border-indigo-200 text-indigo-700 dark:border-indigo-800 dark:text-indigo-300 hover:bg-indigo-50 dark:hover:bg-indigo-950/40 shrink-0"
            >
              <Upload className="h-4 w-4 mr-1.5 shrink-0" />
              Bulk Import Locations
            </Button>
            <label className="flex items-center gap-2 cursor-pointer select-none shrink-0">
              <input
                type="checkbox"
                checked={showArchived}
                onChange={(e) => setShowArchived(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-primary focus:ring-primary"
              />
              <span className="text-xs font-bold text-slate-600 dark:text-slate-300">
                Archived
              </span>
            </label>
            <Button
              variant="subtle"
              size="sm"
              onClick={reload}
              className="h-10 px-4 rounded-xl text-xs font-bold shrink-0"
            >
              <RotateCw className="h-4 w-4 mr-1.5 shrink-0" />
              Refresh
            </Button>
          </div>
        }
      />

      {loading && (
        <Loader
          label="Loading location types and locations"
          variant="skeleton"
        />
      )}

      {!loading && (
        <div className="grid gap-6">
          {(() => {
            const canonicalTypes = LOCATION_TYPES;
            const fetchedTypes = (data?.locationTypes || []).map(
              (t) => t.type_name || t.name,
            );
            const allTypes = Array.from(
              new Set([...canonicalTypes, ...fetchedTypes]),
            );

            const typesToRender = selectedTypeFilter
              ? allTypes.filter((t) => t === selectedTypeFilter)
              : allTypes;

            return typesToRender.map((type_name) => {
              const groupLocations = filteredLocations.filter(
                (l) => getLocationType(l) === type_name,
              );

              if (query.trim() && groupLocations.length === 0) return null;

              return (
                <Card key={type_name} className="!p-6">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-100 dark:border-slate-800 mb-4">
                    <div className="flex items-center gap-3">
                      <div className="p-2.5 rounded-xl bg-primary/10 text-primary">
                        <Building className="h-5 w-5" />
                      </div>
                      <div>
                        <h2 className="text-base font-bold text-slate-900 dark:text-slate-100">
                          {type_name}
                        </h2>
                        <p className="text-xs text-slate-500 dark:text-slate-400 font-medium mt-0.5">
                          {groupLocations.length} physical location
                          {groupLocations.length === 1 ? "" : "s"} configured
                        </p>
                      </div>
                    </div>
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={() => openCreateLocationModal(type_name)}
                      className="font-bold shrink-0"
                    >
                      <PlusCircle className="h-4 w-4 mr-1.5" />+ New{" "}
                      {type_name === "Other / Not Sure"
                        ? "Location"
                        : type_name}
                    </Button>
                  </div>

                  {groupLocations.length === 0 ? (
                    <div className="py-6 text-center text-xs font-medium text-slate-400 dark:text-slate-500 bg-slate-50/50 dark:bg-slate-900/50 rounded-xl border border-dashed border-slate-200 dark:border-slate-800">
                      No locations configured under {type_name}. Click above to
                      add one.
                    </div>
                  ) : (
                    <Table
                      columns={columns}
                      rows={groupLocations}
                      getRowKey={(row) => row.location_id}
                    />
                  )}
                </Card>
              );
            });
          })()}
        </div>
      )}

      <LocationManagementModals {...vm} />
    </div>
  );
}
