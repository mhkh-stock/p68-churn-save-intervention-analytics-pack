# P68 — Churn-Save Intervention Analytics Pack: which save offer really keeps customers, and what is a save worth after the offer cost?

**Client (SAMPLE):** SutlejStream Media — fictional subscription
streaming service · **Data:** 2,400 clean save-desk cases
(1 Jan–30 Sep 2025 requests, 90-day follow-up complete),
851 saves · **Status: SAMPLE delivery on DEMO data**
**Tools:** Python (pandas) · SQLite SQL · Excel live formulas ·
reportlab · matplotlib
**Deliverable:** save rate, retained revenue/MRR, offer cost per
save and net retained value by offer (discount, pause, downgrade,
no-offer control); post-save survival at 30/60/90 days and repeat
churn; segments by tenure, plan, channel and cancel reason; a
risk-band stratified + standardised comparison that corrects the
planted selection bias; and a data-quality quarantine — as CSVs +
summary JSON + `outputs/churn_save_workbook_SAMPLE.xlsx`
(live-formula dashboard) + `outputs/churn_save_report_SAMPLE.pdf`
+ 4 charts + rerunnable pipeline with an independent verification
suite (2652 checks)

> ⚠️ **What this is and is not.** SutlejStream Media is a fictional
> company and every number comes from synthetic data (seed 68)
> with openly planted patterns: offers are **not random** —
> high-risk/high-value customers are steered to discounts,
> low-usage/moving customers to pause, price-sensitive customers
> to discount or downgrade, and the no-offer control skews
> low-risk — each offer helps most for the reason it fits, and
> saved customers can churn again inside 90 days (discount saves
> most, late in the window). Planted defects (duplicate case IDs,
> missing offer, unknown plan, negative price, invalid risk
> score, repeat churn before request, requests outside the
> window, unsaved cases with a repeat-churn date) are quarantined
> openly. This is never claimed as real client work and no real
> customer is described.

Every headline is computed three ways — pandas, the SQL in `sql/`
run against the SQLite database, and a plain dict-loop
recomputation in `src/checks.py` — plus hand-computed variant
inputs (zero denominators, band boundaries, survival boundary
days, per-offer revenue arithmetic, standardisation by hand).

## Business question it answers

> "When a customer asks to cancel, which save offer actually
> keeps them — discount, pause, downgrade or nothing — what does
> each save cost, how many are still with us at 30/60/90 days,
> and are we just giving discounts to people who would have
> stayed anyway?"

## Findings (computed from the SAMPLE data)

- **Scale & data quality:** 2,461 raw rows → **2,400** clean cases
  after quarantining **61** defective rows (14 duplicate case IDs,
  10 missing offer, 8 unknown plan, 7 negative price, 6 invalid
  risk score, 6 repeat churn before request, 5 requests outside
  the window, 5 unsaved with repeat-churn date). At-risk MRR in
  the cases is PKR 2,473,200/month.
- **Overall:** save rate **35.46%** (851 saves). Collected retained
  revenue over 90 days is PKR 1,528,673 against PKR 891,042 of
  offer concessions and PKR 840,000 handling (PKR 350/case), so
  **net retained value is PKR 688,673** (PKR 287 per case; total
  offer cost PKR 2,034 per save). Retained MRR at day 90 is
  **PKR 529,689**/month (gross list value PKR 638,781).
- **Selection bias changes the ranking:** raw save rates —
  pause 43.14%, discount 37.83%, downgrade 34.98%, control
  24.92% — are not comparable because assignment was not random.
  Standardising every offer to the same risk mix (Low 33.29% /
  Medium 50.04% / High 16.67%): pause **41.58%**, discount
  **41.10%**, downgrade 34.15%, control **21.28%**. The discount
  arm was carrying the hardest cases; its true gap over control
  is +19.82pp, pause +20.31pp, downgrade +12.87pp. Within every
  risk band each offer beats control (e.g. High risk: discount
  24.16% vs control 8.33%).
- **Save rate is not value:** pause saves the most customers but
  collects PKR 0 for two months, so its 90-day net retained value
  is **−PKR 6,479** (risk-standardised −PKR 25/case, below
  control's +PKR 206/case) — while leaving the highest day-90
  MRR per arm (PKR 177,316, back on full price). Discount has the
  best standardised net value, **PKR 456/case**, then downgrade
  PKR 422/case. Judging pause on a 90-day cash window alone
  would kill the best retention offer; it must be judged on
  day-90 MRR and a longer horizon.
- **Survival after the save:** of 851 saves, 98.35% are still
  subscribed at 30 days, 90.60% at 60 days and **72.74% at 90
  days**; repeat churn inside 90 days is 232 saves (27.26%).
  Discount saves repeat-churn most (36.52%, survival-90 63.48% —
  they leave as the discount ends), pause 23.01%, downgrade
  22.64%, control saves least (15.33%, survival-90 84.67% —
  they stayed without being bought). A "save" is not retained
  revenue until it survives.
- **Segments:** save rate rises with tenure (0–2 mo 33.61%,
  3–11 mo 30.59%, 12–23 mo 36.53%, 24+ mo 45.43%); by reason,
  price (41.86%) and low usage (40.86%) save best,
  duplicate_account worst (12.84% — correctly, most should just
  be closed); by channel, chat 38.69% and phone 38.43% beat
  email 32.14% and the web cancel flow 29.09%; plan makes little
  difference (34.44–36.12%).

## Definitions that decide the numbers

One row = one cancellation request handled by the save desk.
**Save rate** = saves ÷ cases. **Retained revenue (90d)** is
revenue actually collected in the 90 days after the request,
pro-rata by days survived (days/30, capped at 3 months): discount
collects 70% of list, pause collects PKR 0 for 60 days then full
price, downgrade collects the next-lower plan's list price,
control collects full list. **Gross retained value** is list
price over the survived period; **offer concession cost** =
gross − collected, so gross = collected + concession exactly.
**Net retained value** = collected − handling (PKR 350/case);
the concession is already inside collected revenue and is never
subtracted twice. **Offer cost per save** = (concession +
handling) ÷ saves. **Retained MRR at day 90** is the effective
monthly price of customers still subscribed at day 90 (pause back
to full price, discount still at 70%). **Survival at 30/60/90**
is of saves; churning exactly on the horizon day counts as not
retained. **Risk bands:** Low <40, Medium 40–69, High ≥70.
**Standardised save rate** reweights each offer's within-band
rates to the overall risk mix (direct standardisation).
Quarantine priority: unknown plan → request outside window →
negative price → invalid risk score → missing offer → repeat
churn before request → unsaved with repeat churn → duplicate
case ID; each bad row counted once. Full definitions:
`docs/method.md`.

## Structure

```
data/raw/       SAMPLE save cases + offer catalog + defect ledger
data/processed/ SQLite DB (rebuildable, not shipped)
sql/            00 schema, 01 save economics, 02 segments/survival, 03 quarantine
src/            save_model, generate_data, metrics, data_quality,
                charts, build_workbook, build_report, checks, run_all
outputs/        summary JSON, CSVs, workbook, PDF report, 4 charts
docs/           data_dictionary.md, method.md
```

## How to run

```bash
cd src && python run_all.py
```

Regenerates the SAMPLE data deterministically (seed 68), rebuilds
the SQLite DB, metrics, charts, workbook and PDF, then runs the
independent verification suite; it must finish fully green.

## Limits

SAMPLE data with planted assignment bias and offer effects;
90-day horizon only (post-discount churn after day 90 and pause
value after billing resumes are truncated — pause looks worst on
90-day cash and best on day-90 MRR for exactly this reason);
standardisation adjusts only for observed risk band, so
unobserved agent/customer differences can still bias offer
comparisons — only a randomised holdout proves causality; no
win-back, referral or cost-of-capital effects; handling cost is
a flat PKR 350 assumption. On real data the same pipeline runs
on the client's save-desk extract once definitions are confirmed:
what counts as a save, offer terms, handling cost, and the
follow-up horizon.
