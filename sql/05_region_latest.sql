-- Type 1 4-hour performance by NHS England region in the latest month.
SELECT
    region,
    count(*) AS trusts,
    sum(att_type1 + att_booked_type1) AS type1_attendances,
    round(100 * (1 - sum(over4_type1 + over4_booked_type1)
                   / sum(att_type1 + att_booked_type1)), 1) AS pct_within_4h
FROM ae_monthly
WHERE month = (SELECT max(month) FROM ae_monthly)
  AND att_type1 + att_booked_type1 > 0
GROUP BY region
ORDER BY pct_within_4h DESC;
