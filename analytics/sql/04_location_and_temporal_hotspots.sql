-- 04_location_and_temporal_hotspots.sql
-- Evaluates location risk skew, failure frequencies, and repeat-offender facilities.

SELECT 
    l.location_name,
    l.location_type,
    COUNT(*) AS total_complaints,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM fact_complaints), 2) AS complaint_share_pct,
    SUM(f.is_breached) AS total_breaches,
    ROUND(100.0 * SUM(f.is_breached) / COUNT(*), 2) AS breach_rate_pct,
    SUM(f.reopen_count) AS total_reopens,
    SUM(CASE WHEN f.reopen_count > 1 THEN 1 ELSE 0 END) AS multi_reopened_complaints
FROM fact_complaints f
JOIN dim_location l ON f.location_key = l.location_key
GROUP BY l.location_name, l.location_type
ORDER BY total_complaints DESC;
