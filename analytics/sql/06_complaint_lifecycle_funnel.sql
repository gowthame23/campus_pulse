-- 06_complaint_lifecycle_funnel.sql
-- 4-Stage Campus Issue Resolution Funnel: Raised -> Going On -> Fixed -> Closed.

WITH stage_counts AS (
    SELECT 
        COUNT(*) AS total_raised,
        SUM(CASE WHEN status NOT IN ('Submitted', 'Pending', 'Rejected', 'Cancelled') THEN 1 ELSE 0 END) AS stage_going_on,
        SUM(CASE WHEN status IN ('Resolved', 'Waiting for Verification', 'Pending Warden Verification', 'Closed', 'Closed (Auto Closed)') THEN 1 ELSE 0 END) AS stage_fixed,
        SUM(CASE WHEN status IN ('Closed', 'Closed (Auto Closed)') THEN 1 ELSE 0 END) AS stage_closed
    FROM fact_complaints
)
SELECT 
    '1. Complaint Raised' AS funnel_stage,
    total_raised AS complaints_count,
    100.0 AS retention_pct,
    0.0 AS dropoff_pct
FROM stage_counts
UNION ALL
SELECT 
    '2. Going On (Assigned / In Progress)',
    stage_going_on,
    ROUND(100.0 * stage_going_on / total_raised, 2),
    ROUND(100.0 * (total_raised - stage_going_on) / total_raised, 2)
FROM stage_counts
UNION ALL
SELECT 
    '3. Fixed (Resolved / Awaiting Verification)',
    stage_fixed,
    ROUND(100.0 * stage_fixed / total_raised, 2),
    ROUND(100.0 * (stage_going_on - stage_fixed) / total_raised, 2)
FROM stage_counts
UNION ALL
SELECT 
    '4. Closed (Verified / Auto-Closed)',
    stage_closed,
    ROUND(100.0 * stage_closed / total_raised, 2),
    ROUND(100.0 * (stage_fixed - stage_closed) / total_raised, 2)
FROM stage_counts;
