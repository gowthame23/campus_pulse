import sqlite3
from storage import db_engine
from pathlib import Path

from services.analytics.core_analytics_mixin import CoreAnalyticsMixin
from services.analytics.entity_analytics_mixin import EntityAnalyticsMixin
from services.analytics.export_trends_mixin import ExportTrendsAnalyticsMixin
from services.analytics.filters_mixin import AnalyticsFiltersMixin
from services.analytics.funnel_insights_mixin import FunnelInsightsAnalyticsMixin
from services.analytics.sla_forecast_mixin import SlaForecastAnalyticsMixin


class AnalyticsService(
    AnalyticsFiltersMixin,
    CoreAnalyticsMixin,
    EntityAnalyticsMixin,
    ExportTrendsAnalyticsMixin,
    FunnelInsightsAnalyticsMixin,
    SlaForecastAnalyticsMixin,
):
    def __init__(self, db_path="storage/campus_pulse.db"):
        self.db_path = Path(db_path)

    def _connect(self):
        conn = db_engine.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
