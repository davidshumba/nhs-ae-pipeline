-- Type 1 (major A&E) 4-hour performance by trust in the latest month, ranked.
-- Trusts with fewer than 1,000 Type 1 attendances are excluded so small units don't skew the ranking.
WITH latest AS (SELECT max(month) AS month FROM ae_monthly),
trust AS (
    SELECT
        org_code,
        org_name,
        region,
        att_type1 + att_booked_type1 AS type1_attendances,
        100 * (1 - (over4_type1 + over4_booked_type1) / (att_type1 + att_booked_type1)) AS pct_within_4h
    FROM ae_monthly
    WHERE month = (SELECT month FROM latest)
      AND att_type1 + att_booked_type1 >= 1000
)
SELECT
    rank() OVER (ORDER BY pct_within_4h DESC) AS rank,
    org_name,
    region,
    type1_attendances,
    round(pct_within_4h, 1) AS pct_within_4h
FROM trust
ORDER BY rank;
