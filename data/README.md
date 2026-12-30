# Data (SAMPLE)

All files here are synthetic SAMPLE data for the fictional
SutlejStream Media, generated deterministically by
`src/generate_data.py` (seed 68). No real customer is described.

- `raw/save_cases_SAMPLE.csv` — 2,461 raw save-desk rows: 2,400
  clean cases plus 61 planted defective rows. One row = one
  cancellation request: plan, monthly price, tenure, cancel
  reason, risk score, offer made (discount / pause / downgrade /
  no-offer control), saved flag, repeat-churn date if a save
  churned again inside 90 days.
- `raw/offer_catalog_SAMPLE.csv` — the four offer arms and their
  billing terms.
- `raw/planted_defects_SAMPLE.csv` — ledger of planted defect
  counts; the quarantine must match it exactly.
- `processed/sutlejstream_SAMPLE.db` — SQLite database rebuilt by
  the pipeline from `sql/00_schema.sql`; rebuildable and not
  shipped (gitignored).

Request dates are 2025-01-01 to 2025-09-30 so the 90-day
follow-up is fully observed by the 2025-12-31 observation end.
Money is PKR. Definitions: `../docs/method.md`; columns:
`../docs/data_dictionary.md`.
