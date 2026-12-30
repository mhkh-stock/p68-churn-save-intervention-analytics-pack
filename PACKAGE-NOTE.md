# P68 — Package Note (Fiverr-ready)

**Gig title:** I will analyse your churn-save offers — save rate,
retained revenue, cost per save and 30/60/90-day survival by
offer, with selection-bias correction, verified three ways

**What the client gets:** from their save-desk / cancellation
export (request date, plan, price, tenure, cancel reason, risk
score, offer made, saved or not, repeat-churn date): save rate,
retained revenue and MRR, offer concession cost, cost per save
and net retained value for each offer (discount, pause,
downgrade, no-offer control); post-save survival at 30/60/90 days
and repeat churn; segments by tenure, plan, channel and cancel
reason; a risk-band stratified and standardised offer comparison
(because offers are never assigned at random, raw save rates
mislead); quantified recommendations with stated assumptions;
and a data-quality quarantine — as a live-formula Excel workbook,
a PDF report, tidy CSVs, SQL that recomputes every headline, and
a rerunnable pipeline with a verification suite.

**Honest note (in the repo, stated plainly):** this is a sample
delivery on synthetic data — SutlejStream Media, a fictional
subscription service, 2,400 save-desk cases (seed 68), planted
assignment bias, offer effects and defects stated openly. The
skill and method are real, the company is not. The sample proves
the method works: 61 defective rows quarantined, overall save
rate 35.46%, raw-vs-standardised rankings shown to differ
(discount 37.83% raw → 41.10% standardised vs control 21.28%),
pause exposed as best for retention but cash-negative inside 90
days, and discount repeat churn of 36.52% quantified.

## Tiers (Hashir's band)

| Tier | Price | Delivery | Includes |
|---|---|---|---|
| Basic | $20 | 2 days | Save-rate and retained-revenue report from the client's save-desk export: save rate and net retained value by offer, tidy CSVs, definitions sheet, reconciliation check |
| Standard | $65 | 4 days | Everything in Basic + cost per save, 30/60/90-day survival and repeat churn, tenure/plan/channel/reason segments, live-formula Excel workbook, PDF report + charts, SQL recomputation of headlines |
| Premium | $140 | 6 days | Everything in Standard + risk-band stratified/standardised selection-bias correction vs no-offer control, quantified recommendations with assumptions, data-quality quarantine rules as code, rerunnable pipeline + verification suite for refresh, and 1 revision round |

**What's NOT included:** retention-campaign execution or CRM/
billing-system setup — work runs on exports the client provides;
causal proof that an offer caused a save (standardisation
adjusts for observed risk only; a randomised holdout is
recommended and designed, not run); churn prediction modelling;
a promise that sample save rates repeat on live customers.

**Delivery time note:** counts from the day the client shares the
save-desk extract and confirms the definitions that decide the
numbers — what counts as a save, offer terms, handling cost,
follow-up horizon — not from order placement.

**Proof this service works:** this repo's SAMPLE — raw = clean +
quarantine reconciles exactly, headlines recomputed independently
by dict-loop, SQL and pandas, every offer/band/segment/month row
checked, hand-computed variant inputs (zero denominators, band
boundaries, survival boundaries, per-offer revenue,
standardisation) checked, workbook formulas live, headline
numbers in the docs machine-checked against the computed
summary, data-quality rules as code over every raw row.
