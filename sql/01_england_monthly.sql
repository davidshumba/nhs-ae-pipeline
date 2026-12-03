-- England-level A&E performance by month.
-- "All types" includes walk-in centres and urgent treatment centres; Type 1 is major emergency departments.
SELECT
    month,
    sum(att_type1 + att_type2 + att_other + att_booked_type1 + att_booked_type2 + att_booked_other)
        AS attendances,
    round(100 * (1 - sum(over4_type1 + over4_type2 + over4_other
                         + over4_booked_type1 + over4_booked_type2 + over4_booked_other)
                   / sum(att_type1 + att_type2 + att_other
                         + att_booked_type1 + att_booked_type2 + att_booked_other)), 1)
        AS pct_within_4h_all,
    round(100 * (1 - sum(over4_type1 + over4_booked_type1)
                   / sum(att_type1 + att_booked_type1)), 1)
        AS pct_within_4h_type1,
    sum(dta_12plus_hrs) AS waits_12h_plus_from_decision_to_admit
FROM ae_monthly
GROUP BY month
ORDER BY month;
