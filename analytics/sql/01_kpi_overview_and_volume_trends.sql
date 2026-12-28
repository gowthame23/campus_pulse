-- 01_kpi_overview_and_volume_trends.sql
-- Computes Weekly Volume, Week-over-Week (WoW) % change, and Overall Key Performance Indicators.

WITH weekly_summary AS (
    SELECT 
        d.year,
        d.month_name,
        strftime('%Y-W%W', c.created_at) AS calendar_week,
        COUNT(*) AS weekly_volume,
        SUM(c.is_breached) AS weekly_breaches,
        ROUND(AVG(c.resolution_duration_hours), 1) AS avg_resolution_hours
    FROM fact_complaints c
    JOIN dim_date d ON c.date_key = d.date_key
    GROUP BY calendar_week
),
wow_metrics AS (
    SELECT 
        calendar_week,
        weekly_volume,
        LAG(weekly_volume, 1) OVER (ORDER BY calendar_week) AS prev_week_volume,
        ROUND(100.0 * (weekly_volume - LAG(weekly_volume, 1) OVER (ORDER BY calendar_week)) / 
              NULLIF(LAG(weekly_volume, 1) OVER (ORDER BY calendar_week), 0), 2) AS wow_volume_growth_pct,
        weekly_breaches,
        ROUND(100.0 * weekly_breaches / weekly_volume, 1) AS weekly_breach_rate_pct,
        avg_resolution_hours
    FROM weekly_summary
)
SELECT * FROM wow_metrics ORDER BY calendar_week DESC LIMIT 12;
