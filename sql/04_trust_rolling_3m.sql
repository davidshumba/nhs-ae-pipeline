-- Rolling 3-month Type 1 4-hour performance per trust, using window functions.
-- Rolling on the underlying counts (not averaging percentages) weights each month by its volume.
-- RANGE on the month (not ROWS) means a missing month shortens the window instead of reaching further back.
SELECT
    month,
    org_name,
    round(100 * (1 - sum(over4_type1 + over4_booked_type1) OVER w
                   / sum(att_type1 + att_booked_type1) OVER w), 1) AS rolling_3m_pct_within_4h,
    count(*) OVER w AS months_in_window
FROM ae_monthly
WHERE att_type1 + att_booked_type1 > 0
WINDOW w AS (PARTITION BY org_code ORDER BY month RANGE BETWEEN INTERVAL 2 MONTH PRECEDING AND CURRENT ROW)
ORDER BY org_name, month;
