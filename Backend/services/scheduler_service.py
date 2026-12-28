import os
import threading
import time
import uuid
from datetime import datetime, timedelta

from utils.logger import get_logger

logger = get_logger(__name__)


class SchedulerService:
    """Background scheduler that runs periodic tasks in a daemon thread,
    using an atomic SQLite lease lock to ensure only one worker runs tasks."""

    def __init__(
        self, interval_seconds: int = 300, db_path: str = "storage/campus_pulse.db"
    ):
        try:
            self.interval = int(interval_seconds)
        except (ValueError, TypeError):
            self.interval = 300
        self.db_path = db_path
        self._thread = None
        self._running = False
        self._tasks = []
        self._worker_id = f"{os.getpid()}_{uuid.uuid4().hex[:6]}"
        self.last_run = None

    def register_task(self, name: str, func, *args, **kwargs):
        """Register a periodic task."""
        self._tasks.append({"name": name, "func": func, "args": args, "kwargs": kwargs})
        logger.info(f"Registered scheduler task: {name}")

    def _acquire_lease(self) -> bool:
        """Attempt to acquire or renew the master scheduler lease."""
        conn = None
        try:
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.last_run = now_str
            expires_str = (
                datetime.now() + timedelta(seconds=self.interval * 2)
            ).strftime("%Y-%m-%d %H:%M:%S")
            from utils.db import get_db_connection

            conn = get_db_connection(self.db_path)
            with conn:
                cursor = conn.execute(
                    """
                    INSERT INTO scheduler_lock (lock_name, locked_by, locked_at, expires_at)
                    VALUES ('master_scheduler', ?, ?, ?)
                    ON CONFLICT(lock_name) DO UPDATE SET
                        locked_by = excluded.locked_by,
                        locked_at = excluded.locked_at,
                        expires_at = excluded.expires_at
                    WHERE scheduler_lock.expires_at < excluded.locked_at
                       OR scheduler_lock.locked_by = excluded.locked_by
                    """,
                    (self._worker_id, now_str, expires_str),
                )
                acquired = cursor.rowcount > 0
            return acquired
        except Exception as err:
            logger.warning(f"Scheduler lease acquisition check failed: {err}")
            return False
        finally:
            if conn:
                conn.close()

    def _run_tasks(self):
        while self._running:
            if self._acquire_lease():
                for task in self._tasks:
                    try:
                        logger.info(
                            f"Scheduler ({self._worker_id}): running task '{task['name']}'"
                        )
                        task["func"](*task["args"], **task["kwargs"])
                    except Exception as e:
                        logger.error(f"Scheduler: task '{task['name']}' failed: {e}")
            else:
                logger.debug(
                    f"Scheduler ({self._worker_id}): lease held by another worker; skipping cycle."
                )

            # Sleep in small increments so we can stop quickly on exit
            for _ in range(self.interval):
                if not self._running:
                    break
                time.sleep(1)

    def start(self):
        if os.environ.get("RUN_SCHEDULER", "true").lower() in ("false", "0", "no"):
            logger.info("Scheduler disabled via RUN_SCHEDULER env var.")
            return

        if self._running:
            logger.warning("Scheduler is already running.")
            return

        self._running = True
        self._thread = threading.Thread(
            target=self._run_tasks,
            daemon=True,
            name=f"CampusPulse-Scheduler-{self._worker_id}",
        )
        self._thread.start()
        logger.info(
            f"Background scheduler started (worker={self._worker_id}). Running every {self.interval}s with {len(self._tasks)} task(s)."
        )

    def stop(self):
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
        logger.info(f"Background scheduler stopped (worker={self._worker_id}).")


def create_scheduler(complaint_service, config_service):
    """Factory function to create and configure the scheduler with automatic background tasks."""
    try:
        interval = int(config_service.get_setting("scheduler_interval_seconds", 300))
    except Exception:
        interval = 300

    db_path = getattr(config_service, "db_path", None) or os.environ.get(
        "DATABASE_PATH", "storage/campus_pulse.db"
    )

    scheduler = SchedulerService(interval_seconds=interval, db_path=db_path)

    # Job: auto-close and deadline escalation
    def run_automatic_rules():
        try:
            complaint_service.apply_automatic_rules()
        except Exception as e:
            logger.error(f"Auto rules failed: {e}")

    scheduler.register_task("Auto-Close & SLA Escalation", run_automatic_rules)

    # Job: clean up expired soft-deleted records
    def cleanup_expired():
        conn = None
        try:
            from utils.db import get_db_connection

            conn = get_db_connection(db_path)

            cutoff_date = (datetime.now() - timedelta(days=90)).strftime(
                "%Y-%m-%d %H:%M:%S"
            )

            cursor = conn.execute(
                "DELETE FROM notifications WHERE is_deleted = 1 AND deleted_at < ?",
                (cutoff_date,),
            )
            if cursor.rowcount > 0:
                logger.info(
                    f"Cleanup: purged {cursor.rowcount} old deleted notifications."
                )
            conn.commit()
            if (
                hasattr(complaint_service, "team_service")
                and complaint_service.team_service
            ):
                try:
                    complaint_service.team_service.sync_expired_leaves()
                except Exception as ex:
                    logger.warning(f"Leave flag sync failed: {ex}")
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
        finally:
            if conn:
                conn.close()

    scheduler.register_task("Cleanup Expired Records", cleanup_expired)

    # Job: remove expired login rate limits
    def prune_rate_limits():
        try:
            from middleware.rate_limiter import prune_login_rate_limits

            prune_login_rate_limits(db_path=db_path)
        except Exception as e:
            logger.error(f"Rate limit pruning failed: {e}")

    scheduler.register_task("Prune Expired Rate Limits", prune_rate_limits)

    # Job: weekly analytics email per college (off by default)
    def generate_weekly_digest():
        try:
            enabled = False
            if hasattr(config_service, "get_setting"):
                enabled = config_service.get_setting(
                    "enable_weekly_analytics_digest", False
                )
            elif os.environ.get("ENABLE_WEEKLY_ANALYTICS_DIGEST", "false").lower() in (
                "true",
                "1",
                "yes",
            ):
                enabled = True

            if not enabled:
                logger.debug(
                    "Weekly analytics digest is disabled by default; skipping."
                )
                return

            from services.analytics_service import AnalyticsService

            analytics = AnalyticsService(db_path=db_path)
            summary = analytics.get_complaint_analytics({})
            sla = analytics.get_sla_analytics({})

            out_dir = os.path.join(os.path.dirname(db_path), "digests")
            os.makedirs(out_dir, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            digest_csv = os.path.join(out_dir, f"weekly_digest_{timestamp}.csv")
            with open(digest_csv, "w", encoding="utf-8") as f:
                f.write("metric,value\n")
                f.write(f"total_complaints,{summary.get('total_complaints', 0)}\n")
                f.write(f"sla_achievement_pct,{sla.get('sla_achievement_pct', 0.0)}\n")
                f.write(f"overdue_count,{sla.get('overdue', 0)}\n")
            logger.info(f"Weekly tenant analytics digest generated at {digest_csv}")
        except Exception as e:
            logger.error(f"Weekly analytics digest generation failed: {e}")

    scheduler.register_task("Weekly Analytics Digest", generate_weekly_digest)

    return scheduler
