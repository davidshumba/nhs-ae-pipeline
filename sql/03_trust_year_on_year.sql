-- Type 1 4-hour performance per trust: latest month vs the same month a year earlier.
WITH latest AS (SELECT max(month) AS month FROM ae_monthly),
perf AS (
    SELECT
        month,
        org_code,
        org_name,
        att_type1 + att_booked_type1 AS type1_attendances,
        100 * (1 - (over4_type1 + over4_booked_type1) / (att_type1 + att_booked_type1)) AS pct_within_4h
    FROM ae_monthly
    WHERE att_type1 + att_booked_type1 >= 1000
)
SELECT
    now_.org_name,
    round(then_.pct_within_4h, 1) AS pct_year_earlier,
    round(now_.pct_within_4h, 1) AS pct_latest,
    round(now_.pct_within_4h - then_.pct_within_4h, 1) AS change_pts
FROM perf AS now_
JOIN perf AS then_
  ON then_.org_code = now_.org_code
 AND then_.month = now_.month - INTERVAL 12 MONTH
WHERE now_.month = (SELECT month FROM latest)
ORDER BY change_pts DESC;
