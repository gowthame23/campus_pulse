-- 03_sla_breach_factors_and_workload.sql
-- Analyzes SLA breach rates grouped by Department and Hour of Day.

SELECT 
    d.department_name,
    COUNT(*) AS total_complaints,
    SUM(f.is_breached) AS total_breaches,
    ROUND(100.0 * SUM(f.is_breached) / COUNT(*), 2) AS breach_rate_pct,
    ROUND(AVG(f.resolution_duration_hours), 1) AS avg_duration_hours,
    SUM(f.reopen_count) AS total_reopens,
    SUM(f.escalated) AS total_escalations
FROM fact_complaints f
JOIN dim_department d ON f.department_key = d.department_key
GROUP BY d.department_name
ORDER BY breach_rate_pct DESC;
