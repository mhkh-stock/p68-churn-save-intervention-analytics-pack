# Data dictionary — P68 (SAMPLE)

Money is PKR. One row = one save-desk case (cancellation request).

## Inputs (`data/raw/`)

### `save_cases_SAMPLE.csv` (2,461 raw rows)
| Column | Meaning |
|---|---|
| `case_id` | Case identifier (SAVE-#####) |
| `customer_id` | SAMPLE customer identifier |
| `request_date` | Cancellation request date, 2025-01-01..2025-09-30 |
| `channel` | phone / chat / email / web_cancel_flow |
| `plan` | Basic / Standard / Premium / Family |
| `monthly_price_pkr` | List monthly price of the plan |
| `tenure_months` | Customer tenure at request, months |
| `cancel_reason` | price / low_usage / content / competitor / moving / technical / duplicate_account / other |
| `risk_score` | Churn-risk score 0–100 at request |
| `offer_type` | discount_30_3mo / pause_2mo / downgrade / no_offer_control |
| `saved_flag` | 1 = stayed at the intervention, 0 = churned |
| `repeat_churn_date` | Date a save churned again (blank if retained/unsaved) |

### `offer_catalog_SAMPLE.csv`
`offer_type`, `offer_label`, `terms`, `month1_billing`,
`day90_billing` — the four arms and their billing terms.

### `planted_defects_SAMPLE.csv`
`defect`, `planted_rows` — ledger the quarantine must match.

## Outputs (`outputs/`)

| File | Contents |
|---|---|
| `churn_save_summary_SAMPLE.json` | All headlines, machine-readable |
| `save_by_offer_SAMPLE.csv` | Save rate, retained revenue/MRR, concession, cost per save, net value, survival per offer |
| `save_by_risk_band_offer_SAMPLE.csv` | Same, stratified by risk band × offer |
| `standardised_comparison_SAMPLE.csv` | Raw vs risk-standardised save rate and net/case, vs control |
| `survival_by_offer_SAMPLE.csv` | Survival 30/60/90 and repeat churn per offer |
| `save_by_tenure_SAMPLE.csv` / `save_by_plan_SAMPLE.csv` / `save_by_channel_SAMPLE.csv` / `save_by_reason_SAMPLE.csv` | Segment cuts |
| `monthly_trend_SAMPLE.csv` | Monthly cases, saves, net value |
| `clean_cases_SAMPLE.csv` | Clean cases with bands, flags and per-case economics |
| `quarantine_SAMPLE.csv` | Quarantined rows with reason |
| `data_quality_SAMPLE.csv` | DQ rules, PASS/FAIL |
| `recommendations_SAMPLE.csv` | Ranked recommendations, basis, value, assumption |
| `churn_save_workbook_SAMPLE.xlsx` | Live-formula workbook (Dashboard, Cases, offer/band/standardised/survival/reason/monthly, recommendations, DQ) |
| `churn_save_report_SAMPLE.pdf` | PDF report |
| `*_SAMPLE.png` (4) | Raw vs standardised save rate, post-save survival, retained value vs cost, save rate by risk band |

### Key output columns
- `save_rate_pct` — saves ÷ cases × 100.
- `at_risk_mrr_pkr` — sum of list monthly price over cases.
- `gross_retained_value_90d_pkr`, `retained_revenue_90d_pkr`
  (collected), `offer_concession_cost_pkr` (gross − collected),
  `handling_cost_pkr` (PKR 350/case), `total_offer_cost_pkr`,
  `net_retained_value_90d_pkr` (collected − handling),
  `net_retained_value_per_case_pkr`, `offer_cost_per_save_pkr`,
  `concession_per_save_pkr`.
- `retained_mrr_day90_pkr` (effective price) and
  `gross_retained_mrr_day90_pkr` (list price) for saves still
  subscribed at day 90.
- `retained_30d/60d/90d`, `survival_*_of_saves_pct`,
  `retained_*_of_cases_pct`, `repeat_churn_90d`,
  `repeat_churn_rate_of_saves_pct`.
- Standardised: `risk_standardised_save_rate_pct`,
  `risk_standardised_net_per_case_pkr`,
  `adjusted_save_rate_vs_control_pp`,
  `adjusted_net_vs_control_per_case_pkr`.
