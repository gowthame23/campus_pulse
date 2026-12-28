import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  AlertTriangle,
  Building,
  Megaphone,
  Shield,
  UserCheck,
} from "lucide-react";
import ActionPill from "../../components/ActionPill.jsx";
import Button from "../../components/Button.jsx";
import EmptyState from "../../components/EmptyState.jsx";
import Loader from "../../components/Loader.jsx";
import PinnedEmergenciesBanner from "../../components/PinnedEmergenciesBanner.jsx";
import StatCard from "../../components/StatCard.jsx";
import Toast from "../../components/Toast.jsx";
import LocationAlertsPanel from "../../components/location/LocationAlertsPanel.jsx";
import LocationDashboardModals from "../../components/location/LocationDashboardModals.jsx";
import LocationVerificationSection from "../../components/location/LocationVerificationSection.jsx";
import LocationWatchListAndStats from "../../components/location/LocationWatchListAndStats.jsx";
import { useLanguage } from "../../context/LanguageContext.jsx";
import { useLocationDashboardData } from "../../hooks/useLocationDashboardData.js";

const listStagger = {
  hidden: {},
  show: { transition: { staggerChildren: 0.05 } },
};
const listItem = { hidden: { opacity: 0, y: 8 }, show: { opacity: 1, y: 0 } };

export default function LocationDashboard() {
  const { t } = useLanguage();
  const navigate = useNavigate();
  const vm = useLocationDashboardData();
  const {
    user,
    toastMessage,
    setToastMessage,
    toastTone,
    coordinatorStats,
    loading,
    error,
    reload,
    locationTitle,
    needsMyVerificationComplaints,
    activeProblems,
    overdueComplaints,
    unclaimedComplaints,
    blockedTooLongComplaints,
    photoSkipComplaints,
  } = vm;

  if (loading) {
    return <Loader label="Loading location dashboard..." variant="skeleton" />;
  }
  if (error) {
    return <EmptyState title="Dashboard Unavailable" description={error} />;
  }

  return (
    <div className="space-y-6">
      {toastMessage && (
        <Toast
          message={toastMessage}
          tone={toastTone}
          onClose={() => setToastMessage("")}
        />
      )}

      <PinnedEmergenciesBanner onActionDone={reload} />

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
              Good morning, {user?.name || "Warden"}
            </h1>
            <span className="text-[11px] font-semibold px-2 py-0.5 rounded-md bg-sky-50 dark:bg-sky-950/40 text-sky-800 dark:text-sky-300 border border-sky-200 dark:border-sky-800">
              <Building className="h-3 w-3 inline mr-1 text-sky-600 dark:text-sky-400" />
              {locationTitle}
            </span>
          </div>
          <p className="text-xs font-normal text-slate-500 dark:text-slate-400 mt-1">
            Facility Oversight & Verification Authority •{" "}
            {needsMyVerificationComplaints.length} tickets awaiting in-person
            inspection
          </p>
        </div>
        <div className="flex items-center gap-2.5 shrink-0">
          <Button
            onClick={() => navigate("/complaints")}
            variant="outline"
            size="md"
            className="font-medium shrink-0 flex items-center gap-1.5"
          >
            <Shield className="h-4 w-4" />
            Location Complaints
          </Button>
        </div>
      </div>

      <motion.div
        className="grid grid-cols-1 sm:grid-cols-3 gap-2 sm:gap-3"
        initial="hidden"
        animate="show"
        variants={listStagger}
      >
        <motion.div variants={listItem}>
          <ActionPill
            icon={UserCheck}
            label={t("pills.needs_verification", "Needs verification")}
            count={needsMyVerificationComplaints.length}
            onClick={() => {
              const el = document.getElementById("verification-section");
              if (el) el.scrollIntoView({ behavior: "smooth" });
            }}
            tone="teal"
          />
        </motion.div>
        <motion.div variants={listItem}>
          <ActionPill
            icon={AlertTriangle}
            label={t("pills.overdue", "Overdue")}
            count={overdueComplaints.length}
            onClick={() =>
              navigate("/complaints", { state: { sla: "Overdue" } })
            }
            tone="rose"
          />
        </motion.div>
        <motion.div variants={listItem}>
          <ActionPill
            icon={Megaphone}
            label={t("pills.post_notice", "Post notice")}
            to="/announcements"
            tone="purple"
          />
        </motion.div>
      </motion.div>

      <LocationAlertsPanel
        overdueComplaints={overdueComplaints}
        blockedTooLongComplaints={blockedTooLongComplaints}
        unclaimedComplaints={unclaimedComplaints}
        photoSkipComplaints={photoSkipComplaints}
        navigate={navigate}
      />

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
        <StatCard
          label="Needs My Verification"
          value={needsMyVerificationComplaints.length}
          accent={needsMyVerificationComplaints.length > 0}
          subtext="Physical in-person inspection"
        />
        <StatCard
          label="Active Problems"
          value={activeProblems.length}
          subtext="Under repair across facility"
          onClick={() =>
            navigate("/complaints", { state: { status: "active" } })
          }
        />
        <StatCard
          label="Overdue / SLA Risk"
          value={overdueComplaints.length}
          accent={overdueComplaints.length > 0}
          subtext={
            overdueComplaints.length > 0
              ? "Breaching turnaround SLA"
              : "Within turnaround target"
          }
          onClick={() => navigate("/complaints", { state: { sla: "Overdue" } })}
        />
        <StatCard
          label="Coordinators Tracked"
          value={coordinatorStats.length}
          subtext="Field operations personnel"
        />
      </div>

      <LocationVerificationSection {...vm} navigate={navigate} />
      <LocationWatchListAndStats {...vm} navigate={navigate} />
      <LocationDashboardModals {...vm} />
    </div>
  );
}
