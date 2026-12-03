# NHS A&E Performance Pipeline

![tests](https://github.com/davidshumba/nhs-ae-pipeline/actions/workflows/tests.yml/badge.svg)

A tested data pipeline for NHS England's monthly A&E performance data, built to answer one question properly:

> **How does performance against the 4-hour A&E standard vary across NHS trusts, and how has it changed over time?**

The NHS standard is that 95% of A&E patients are admitted, transferred or discharged within 4 hours. This project ingests 19 months of published data (April 2025 to October 2026), validates every file, stores it in DuckDB and analyses it in SQL.

![England 4-hour performance and every trust's major A&E in October 2026](docs/ae_4hr_summary.png)

---

## Findings (October 2026)

- **74.0% of A&E patients in England were seen within 4 hours**, against a 95% standard. That is no better than a year earlier (74.2% in October 2025). In major (Type 1) A&E departments it was **60.1%**, exactly the same as October 2025.
- **Where you go matters more than when.** Across 120 trusts with major A&E departments, 4-hour performance ranged from **36.9% to 87.8%**. The median trust managed 59.4%. **None came close to 95%.**
- **In 21 of those 120 trusts, fewer than half of major A&E patients were seen within 4 hours.**
- **More trusts got worse than better.** Comparing October 2026 with October 2025, 68 trusts' major A&E performance fell and 51 improved.
- **The longest waits grew.** 57,840 patients waited 12+ hours from the decision to admit them to actually being admitted, up 6.5% on October 2025 (54,326).
- Over the 19 months, England's performance peaked at 77.1% in March 2026 and dipped to 72.5% in January 2026: a 4.6-point swing on a 21-point gap to the standard.
- By region, the South East and London led on major A&E performance (62.9%); the North West was lowest (57.7%).

The two highest-performing trusts are specialist children's hospitals; the highest general trust was 82.9%.

**Cross-check:** the England figures match NHS England's own published headline for October 2026 (74.0%), September 2026 (74.4%) and October 2025 (74.2%).

---

## How it works

```
NHS England monthly CSVs (19 files)
        │
        ▼
   ingest  (Python)     read each file exactly as published, all columns as text
        │
        ▼
  validate (Python)     10 rules, including reconciliation to NHS England's own TOTAL row
        │
        ▼
    store  (DuckDB)     one table, one row per provider per month; re-runs replace revised months
        │
        ▼
  analyse  (SQL)        England trend, trust ranking, year-on-year, rolling 3-month, regions
```

| Layer | Tool | Why |
|---|---|---|
| Ingestion & validation | Python, pandas | Readable, testable transformation logic |
| Storage | DuckDB | Fast analytical SQL on a single file, no server to run |
| Analysis | SQL | Window functions and aggregations where they belong |
| Testing | pytest | 35 tests; every validation rule has one |
| CI | GitHub Actions | Tests run on every push, on Python 3.11 and 3.12 |

### Validation rules

Every file must pass all of these, or the pipeline stops and names the file and the problem:

1. Columns match the published contract exactly (nothing missing, nothing unexpected)
2. Exactly one England `TOTAL` row
3. Period, org code and org name present on every row
4. Counts are whole numbers, not blank or text
5. No negative counts
6. One month per file, with a valid period code
7. Each organisation appears once
8. "Over 4 hours" never exceeds the matching attendances
9. **Every column of the provider rows adds up exactly to the published `TOTAL` row**
10. Known harmless quirks are fixed explicitly and documented (trailing spaces in region names)

All 19 real files passed every rule, and every month reconciled exactly to NHS England's published totals.

### Definitions

- **All types**: every A&E attendance, including walk-in centres and urgent treatment centres, plus booked appointments. This is NHS England's headline measure.
- **Type 1 / major A&E**: consultant-led, 24-hour emergency departments. Trust rankings use Type 1 only, so a trust isn't flattered or penalised by its walk-in centres. Trusts with fewer than 1,000 Type 1 attendances in a month are excluded from rankings.
- Percentages are calculated from summed counts, never by averaging percentages.

---

## Project structure

```
src/nhs_ae/
  schema.py     column contract for the published CSV
  ingest.py     read files, parse NHS period codes
  validate.py   the 10 validation rules
  load.py       idempotent load into DuckDB
  pipeline.py   end-to-end run
  download.py   fetch the source files listed in data/sources.csv
  report.py     run the SQL analysis and draw the chart
  carousel.py   draw the findings as one-per-slide images (docs/carousel/)
sql/            analysis queries
tests/          pytest suite with small, hand-checkable sample files
data/sources.csv  the 19 source URLs (raw data itself is not committed)
```

## Run it yourself

```bash
git clone https://github.com/davidshumba/nhs-ae-pipeline.git
cd nhs-ae-pipeline
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev,report]"

pytest                          # 35 tests
python -m nhs_ae.download       # download the 19 monthly CSVs into data/raw/
python -m nhs_ae                # validate and load into data/nhs_ae.duckdb
python -m nhs_ae.report         # run the SQL analysis and redraw the chart
python -m nhs_ae.carousel       # one slide per finding, plus a PDF
```

---

## What I learned

- **Round for display, never before filtering.** My first count of trusts below 50% said 18. Three trusts sat at 49.96–49.99%, and rounding to one decimal had pushed them to 50.0%. The correct answer is 21. The SQL now keeps full precision and rounds only in the output.
- **The published total is a free test.** Reconciling every column to NHS England's own `TOTAL` row catches dropped rows, duplicated rows and bad parsing in a single check. It's the same idea as a finance reconciliation.
- **Read everything as text first.** Converting types inside validation means a bad value is reported with its org code, instead of silently becoming `NaN`.

## What I'd do differently / next

- Pull each new month automatically on a schedule, rather than updating `data/sources.csv` by hand
- Break results down to individual hospital sites, not just trusts
- Look at what explains the gap between trusts (bed occupancy, attendance growth, size), not just describe it
- Move storage to Postgres and expose results through a small API

---

## Data source

[NHS England: A&E Attendances and Emergency Admissions](https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/), monthly provider-level CSVs, April 2025 to October 2026 (latest revisions as of December 2026). Contains public sector information licensed under the Open Government Licence v3.0.

## Licence

MIT
