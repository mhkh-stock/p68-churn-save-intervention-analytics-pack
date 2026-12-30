# P68 — Documentation

Churn-Save Intervention Analytics Pack, SAMPLE delivery on
synthetic data for the fictional SutlejStream Media (seed 68).
Never claimed as real client work.

## What it does

1. **Generates** deterministic SAMPLE data (`src/generate_data.py`):
   2,400 save-desk cases with non-random offer assignment
   (selection bias), reason-fit offer effects, repeat churn
   inside 90 days, and 61 planted defective raw rows.
2. **Cleans and loads** (`src/metrics.py`): quarantine by priority
   (unknown plan → request outside window → negative price →
   invalid risk score → missing offer → repeat churn before
   request → unsaved with repeat churn → duplicate case ID),
   SQLite DB built from `sql/00_schema.sql` (rebuildable, not
   shipped).
3. **Measures** save rate, retained revenue/MRR, concession and
   handling cost, cost per save and net retained value by offer;
   survival at 30/60/90 days and repeat churn; tenure/plan/
   channel/reason/month segments; and a risk-band stratified +
   direct-standardised comparison against the no-offer control.
4. **Reports**: summary JSON, tidy CSVs, 4 charts, a live-formula
   Excel workbook (Dashboard formulas over the Cases sheet) and a
   PDF report in `outputs/`.
5. **Verifies** (`src/checks.py`): independent dict-loop
   recomputation from the raw CSV, SQL recomputation against the
   SQLite DB, workbook formula checks, hand-computed variant
   inputs, and docs numbers machine-checked against the summary.

## How to run

```bash
cd src && python run_all.py
```

Requires the pinned packages in `requirements.txt` (Python 3.12).
The run must finish fully green; it prints the check count and
the headline save-rate / net-retained-value / day-90 MRR line.

## Key files

| Path | What |
|---|---|
| `src/save_model.py` | Every formula that decides a headline, defined once |
| `sql/` | Schema + save-economics / segment-survival / quarantine recomputation |
| `docs/method.md` | Definitions, formulas, selection-bias handling, limits |
| `docs/data_dictionary.md` | Every input and output column |
| `outputs/churn_save_summary_SAMPLE.json` | Machine-readable headlines |
| `PACKAGE-NOTE.md` | Fiverr-ready tiers ($20 / $65 / $140) |

## Adapting to real client data

Replace the raw CSV with the client's save-desk extract in the
same shape, confirm definitions (save definition, offer terms,
handling cost, horizon), and rerun. The quarantine rules, offer
economics, survival cuts, standardisation and verification suite
carry over unchanged; planted-pattern statements in the README
must be removed for a real delivery, and a randomised holdout
should replace standardisation as the causal comparison.
