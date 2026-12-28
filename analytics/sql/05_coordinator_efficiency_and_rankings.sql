-- 05_coordinator_efficiency_and_rankings.sql
-- Evaluates coordinator workload volume, resolution speed, and SLA performance ranking.

SELECT 
    u.coordinator_name,
    u.department_id,
    COUNT(*) AS total_assigned,
    SUM(CASE WHEN f.status IN ('Closed', 'Closed (Auto Closed)', 'Resolved') THEN 1 ELSE 0 END) AS resolved_count,
    SUM(f.is_breached) AS total_breaches,
    ROUND(100.0 * (COUNT(*) - SUM(f.is_breached)) / COUNT(*), 1) AS sla_compliance_pct,
    ROUND(AVG(f.resolution_duration_hours), 1) AS avg_resolution_hours,
    CASE 
        WHEN ROUND(100.0 * (COUNT(*) - SUM(f.is_breached)) / COUNT(*), 1) >= 88.0 AND AVG(f.resolution_duration_hours) < 30.0 THEN 'Top Performer'
        WHEN ROUND(100.0 * (COUNT(*) - SUM(f.is_breached)) / COUNT(*), 1) < 80.0 OR AVG(f.resolution_duration_hours) > 40.0 THEN 'Needs Operational Support'
        ELSE 'Satisfactory'
    END AS operational_tier
FROM fact_complaints f
JOIN dim_coordinator u ON f.coordinator_key = u.coordinator_key
GROUP BY u.coordinator_name, u.department_id
ORDER BY total_assigned DESC;
