-- 02_resolution_time_percentiles.sql
-- Computes Resolution Time Metrics (Count, Mean, Min, Max, Target SLA) across Priority Tiers.

SELECT 
    p.priority_name AS priority,
    COUNT(*) AS total_complaints,
    SUM(CASE WHEN f.resolution_duration_hours IS NOT NULL THEN 1 ELSE 0 END) AS resolved_count,
    ROUND(AVG(f.resolution_duration_hours), 1) AS mean_resolution_hours,
    ROUND(MIN(f.resolution_duration_hours), 1) AS min_resolution_hours,
    ROUND(MAX(f.resolution_duration_hours), 1) AS max_resolution_hours,
    p.sla_hours AS target_sla_hours,
    ROUND(100.0 * SUM(f.is_breached) / COUNT(*), 1) AS breach_rate_pct
FROM fact_complaints f
JOIN dim_priority p ON f.priority_key = p.priority_key
GROUP BY p.priority_name, p.sla_hours
ORDER BY p.sla_hours ASC;
