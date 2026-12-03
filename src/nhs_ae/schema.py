"""Column contract for NHS England's monthly A&E CSV (provider level)."""

# Source column name -> clean snake_case name, in the order NHS England publishes them.
COLUMN_MAP: dict[str, str] = {
    "Period": "period",
    "Org Code": "org_code",
    "Parent Org": "region",
    "Org name": "org_name",
    "A&E attendances Type 1": "att_type1",
    "A&E attendances Type 2": "att_type2",
    "A&E attendances Other A&E Department": "att_other",
    "A&E attendances Booked Appointments Type 1": "att_booked_type1",
    "A&E attendances Booked Appointments Type 2": "att_booked_type2",
    "A&E attendances Booked Appointments Other Department": "att_booked_other",
    "Attendances over 4hrs Type 1": "over4_type1",
    "Attendances over 4hrs Type 2": "over4_type2",
    "Attendances over 4hrs Other Department": "over4_other",
    "Attendances over 4hrs Booked Appointments Type 1": "over4_booked_type1",
    "Attendances over 4hrs Booked Appointments Type 2": "over4_booked_type2",
    "Attendances over 4hrs Booked Appointments Other Department": "over4_booked_other",
    "Patients who have waited 4-12 hs from DTA to admission": "dta_4_12hrs",
    "Patients who have waited 12+ hrs from DTA to admission": "dta_12plus_hrs",
    "Emergency admissions via A&E - Type 1": "emerg_adm_type1",
    "Emergency admissions via A&E - Type 2": "emerg_adm_type2",
    "Emergency admissions via A&E - Other A&E department": "emerg_adm_other",
    "Other emergency admissions": "emerg_adm_non_ae",
}

TEXT_COLUMNS = ["period", "org_code", "region", "org_name"]
COUNT_COLUMNS = [c for c in COLUMN_MAP.values() if c not in TEXT_COLUMNS]

# Each "over 4 hours" count must be <= the matching attendance count.
OVER4_PAIRS = [
    ("over4_type1", "att_type1"),
    ("over4_type2", "att_type2"),
    ("over4_other", "att_other"),
    ("over4_booked_type1", "att_booked_type1"),
    ("over4_booked_type2", "att_booked_type2"),
    ("over4_booked_other", "att_booked_other"),
]

TOTAL_MARKER = "TOTAL"
