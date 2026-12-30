# Method — P68 (SAMPLE)

## Data generation (planted patterns, stated openly)

Seed 68. 2,400 clean cases, requests 2025-01-01..2025-09-30,
observation end 2025-12-31 (every 90-day window complete).
Plans Basic PKR 499 / Standard 899 / Premium 1,499 / Family
1,999 per month. Offer assignment is deliberately **not random**:
high risk (≥70) and Premium/Family steer to discount, low usage
and moving steer to pause, price steers to discount/downgrade,
and the no-offer control skews low-risk and short-tenure. Save
probability rises with tenure and reason-fit (pause for low
usage/moving, discount/downgrade for price), falls with risk
score. Repeat churn inside 90 days rises with risk and is
highest for discount saves (timed late, as the discount ends)
and pause saves (timed near billing resumption).

## Selection bias and the comparison

Because assignment depends on risk, plan, reason and tenure, raw
save rates by offer compare different customers, not just
different offers. The pack therefore:

1. **Stratifies** by risk band (Low <40, Medium 40–69, High ≥70)
   — `save_by_risk_band_offer_SAMPLE.csv` shows every offer
   against control inside the same band.
2. **Standardises** (direct standardisation): each offer's
   within-band save rates and net value per case are reweighted
   to the overall risk mix (Low 33.29%, Medium 50.04%, High
   16.67%), so all offers are scored as if they faced the same
   customers. Differences vs the no-offer control are reported
   in percentage points (save rate) and PKR per case (net).

**Causal limits, stated plainly:** standardisation adjusts only
for the observed risk band. Agent judgement, customer intent,
tenure/reason mix inside a band and anything unlogged can still
bias the comparison. It is a fairer descriptive comparison, not
causal proof. The honest fix is a randomised holdout (a small
share of eligible customers randomly get no offer), which the
recommendations propose; assignment-reason logging is the
prerequisite.

## Offer economics (90-day window)

Revenue is pro-rata by days survived (days/30, capped at 3
months; churn day = repeat-churn date minus request date).

- **Gross retained value** = list price × survived months (saves
  only; unsaved cases collect nothing).
- **Collected retained revenue**: discount 70% of gross; pause
  PKR 0 for the first 60 days then full price; downgrade at the
  next-lower plan's list price; control at full list.
- **Offer concession cost** = gross − collected. Identity:
  gross = collected + concession, per case and in total.
- **Handling cost** = PKR 350 per clean case, all arms (stated
  assumption; confirm on real data).
- **Net retained value** = collected − handling. The concession
  is already inside collected revenue and is never subtracted
  twice — subtracting it again is the classic double-count this
  pack guards against in code and checks.
- **Offer cost per save** = (concession + handling) ÷ saves;
  concession per save is also reported alone.
- **Retained MRR at day 90** = effective monthly price of saves
  still subscribed at day 90 (pause back to full list, discount
  still 70%, downgrade at lower plan, control full list); gross
  day-90 MRR uses list price for the same customers.

## Survival and repeat churn

Survival at 30/60/90 days is of saves: still subscribed at that
horizon. Churning exactly on the horizon day counts as **not**
retained at that horizon. Repeat churn = a save that churns
again within 90 days; survival-90 + repeat-churn rate = 100% of
saves (checked as a data-quality rule). Retained-of-cases rates
(saves surviving ÷ all cases) are reported alongside.

## Data quality

Quarantine priority: unknown plan → request outside
2025-01-01..2025-09-30 → negative price → invalid risk score
(outside 0–100) → missing/unknown offer → repeat churn on or
before request → unsaved case with a repeat-churn date →
duplicate case ID. Each bad row counted once; counts must match
the planted-defect ledger exactly. `src/data_quality.py`
re-checks reconciliation, uniqueness, known plans/offers, list
prices, nested survival flags, the gross/collected/concession
and net identities, and that every risk-band × offer cell is
populated (so standardisation is defined) as PASS/FAIL rules.

## Verification

`src/checks.py` recomputes headlines by plain dict loops over the
raw CSV, reruns the SQL in `sql/` against the SQLite DB, checks
every offer/band/segment/month/survival row, recomputes the
standardisation, checks workbook formulas and output files,
machine-checks README numbers against the summary JSON, and
tests hand-computed variant inputs (zero denominators, risk/
tenure band boundaries, survival boundary days, per-offer
revenue arithmetic, standardisation by hand).

## Limits

SAMPLE data with planted assignment bias and offer effects;
90-day horizon truncates pause value (cash-negative inside the
window, full-price MRR after it) and post-discount churn;
standardisation adjusts for observed risk only; flat handling
cost; no win-back, referral, expansion or cost-of-capital
effects; pro-rata daily revenue instead of billing-cycle
rounding. Real delivery confirms definitions, offer terms and
costs with the client first, and designs a randomised holdout
for causal offer effects.
