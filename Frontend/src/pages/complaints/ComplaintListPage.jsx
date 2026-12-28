import { Link } from "react-router-dom";
import { Plus, RotateCw } from "lucide-react";
import Button from "../../components/Button.jsx";
import Card from "../../components/Card.jsx";
import ConfirmDialog from "../../components/ConfirmDialog.jsx";
import EmptyState from "../../components/EmptyState.jsx";
import Loader from "../../components/Loader.jsx";
import PageHeader from "../../components/PageHeader.jsx";
import Table from "../../components/Table.jsx";
import Toast from "../../components/Toast.jsx";
import ComplaintListFilterToolbar from "../../components/complaints/ComplaintListFilterToolbar.jsx";
import { getComplaintListColumns } from "../../components/complaints/complaintListColumns.jsx";
import { useComplaintListData } from "../../hooks/useComplaintListData.js";

export default function ComplaintListPage() {
  const listData = useComplaintListData();
  const {
    user,
    complaintToDelete,
    setComplaintToDelete,
    deleting,
    message,
    setMessage,
    actionError,
    setActionError,
    locations,
    departments,
    lifecycleTab,
    complaints,
    loading,
    error,
    reload,
    handleDeleteConfirm,
  } = listData;

  const columns = getComplaintListColumns({
    locations,
    departments,
    user,
    setComplaintToDelete,
  });

  return (
    <div className="grid gap-3 sm:gap-6 w-full min-w-0 max-w-full overflow-hidden">
      <PageHeader
        title="Complaints Tracker"
        description="Monitor, filter, and track campus complaints by location, department, status, or keyword."
        actions={
          <div className="flex flex-wrap sm:flex-nowrap items-center gap-1.5 sm:gap-2">
            {(user?.role === "student" ||
              user?.role === "location_in_charge") && (
              <Link to="/complaints/new">
                <Button
                  size="sm"
                  className="h-8 sm:h-10 font-bold gap-1 text-xs sm:text-sm px-2.5 sm:px-3"
                >
                  <Plus className="h-3.5 w-3.5 sm:h-4 sm:w-4" />
                  File New Complaint
                </Button>
              </Link>
            )}
            <Button
              variant="subtle"
              size="sm"
              onClick={reload}
              className="h-8 sm:h-10 text-xs sm:text-sm px-2.5 sm:px-3"
            >
              <RotateCw className="h-3.5 w-3.5 sm:h-4 sm:w-4 mr-1" />
              Refresh
            </Button>
          </div>
        }
      />

      <Card className="p-3 sm:p-6 w-full min-w-0 max-w-full overflow-hidden">
        <ComplaintListFilterToolbar {...listData} />

        {loading && (
          <Loader label="Loading complaints list" variant="skeleton" />
        )}
        {error && (
          <EmptyState title="Could not load complaints" description={error} />
        )}

        {!loading && !error && complaints.length === 0 && (
          <EmptyState
            title={
              lifecycleTab === "remaining"
                ? "No remaining complaints"
                : lifecycleTab === "closed"
                  ? "No closed complaints found"
                  : "No complaints found"
            }
            description={
              lifecycleTab === "remaining"
                ? "You have no active complaints pending resolution. Any completed or auto-closed complaints are preserved in the 'Closed & Auto-Closed' tab."
                : lifecycleTab === "closed"
                  ? "No complaints have been marked closed or auto-closed yet."
                  : "Try adjusting your location, department, status, or search query."
            }
          />
        )}

        {!loading && !error && complaints.length > 0 && (
          <div className="mt-4">
            <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 mb-3">
              Showing{" "}
              <span className="font-bold text-slate-800 dark:text-slate-200">
                {complaints.length}
              </span>{" "}
              {lifecycleTab === "remaining"
                ? "remaining active complaints"
                : lifecycleTab === "closed"
                  ? "closed or auto-closed complaints"
                  : "total complaints"}
            </p>
            <Table
              columns={columns}
              rows={complaints}
              getRowKey={(row) => row.complaint_id}
            />
          </div>
        )}
      </Card>

      {message && (
        <Toast
          message={message}
          tone="success"
          onClose={() => setMessage("")}
        />
      )}
      {actionError && (
        <Toast
          message={actionError}
          tone="danger"
          onClose={() => setActionError("")}
        />
      )}

      <ConfirmDialog
        open={Boolean(complaintToDelete)}
        title="Delete Complaint"
        message={`Are you sure you want to delete complaint ${complaintToDelete?.complaint_id}? This complaint will be soft-deleted.`}
        confirmLabel={deleting ? "Deleting..." : "Delete Complaint"}
        tone="danger"
        onCancel={() => setComplaintToDelete(null)}
        onConfirm={handleDeleteConfirm}
      />
    </div>
  );
}
