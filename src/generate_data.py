"""Deterministic SAMPLE data for P68 (seed 68).

SutlejStream Media is a fictional subscription streaming service.
Planted patterns, stated openly:
- Offer assignment is NOT random (selection bias): high-risk and
  high-value customers are steered to discounts, low-usage/moving
  customers to pause, price-sensitive customers to discount or
  downgrade, and the no-offer control skews low-risk/short-tenure.
  Raw save rates by offer are therefore not comparable; the pack
  compares offers within risk bands and standardises to one
  risk mix, with honest causal limits.
- Each offer genuinely helps most for the reason it fits
  (pause for low usage/moving, discount/downgrade for price).
- Saved customers can churn again inside 90 days; repeat churn
  is highest for high-risk saves and discount saves.
- Planted defective rows are appended and ledgered; the pipeline
  must quarantine them openly, never silently drop them.
"""
import csv
from datetime import date, timedelta
from pathlib import Path

import numpy as np

import save_model as sm

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
N_CASES = 2400
START = date(2025, 1, 1)
END = date(2025, 9, 30)          # +90 days stays inside 2025
OBS_END = date(2025, 12, 31)

FIELDS = ["case_id", "customer_id", "request_date", "channel",
          "plan", "monthly_price_pkr", "tenure_months",
          "cancel_reason", "risk_score", "offer_type",
          "saved_flag", "repeat_churn_date"]


def _choice(rng, items, probs):
    return items[int(rng.choice(len(items), p=probs))]


def _offer(rng, plan, reason, risk, tenure):
    """Non-random assignment: the planted selection bias."""
    w = {"discount_30_3mo": 1.0, "pause_2mo": 0.7,
         "downgrade": 0.6, "no_offer_control": 0.8}
    if risk >= 70:
        w["discount_30_3mo"] *= 2.6
        w["no_offer_control"] *= 0.35
    elif risk < 40:
        w["no_offer_control"] *= 1.9
        w["discount_30_3mo"] *= 0.55
    if plan in ("Premium", "Family"):
        w["discount_30_3mo"] *= 1.7
        w["downgrade"] *= 1.5
    if reason in ("low_usage", "moving"):
        w["pause_2mo"] *= 3.2
    if reason == "price":
        w["discount_30_3mo"] *= 2.0
        w["downgrade"] *= 2.2
    if reason in ("content", "competitor"):
        w["pause_2mo"] *= 0.4
        w["no_offer_control"] *= 1.3
    if tenure >= 24:
        w["discount_30_3mo"] *= 1.4
    if tenure < 3:
        w["no_offer_control"] *= 1.5
    if plan == "Basic":
        w["downgrade"] = 0.0
    offers = list(w)
    probs = np.array([w[o] for o in offers], dtype=float)
    return _choice(rng, offers, probs / probs.sum())


def _save_prob(offer, reason, risk, tenure, channel):
    p = 0.34 - 0.0038 * risk + min(tenure, 36) * 0.0035
    p += {"phone": 0.06, "chat": 0.03, "email": -0.02,
          "web_cancel_flow": -0.05}[channel]
    p += {"discount_30_3mo": 0.17, "pause_2mo": 0.10,
          "downgrade": 0.12, "no_offer_control": 0.0}[offer]
    if offer == "pause_2mo" and reason in ("low_usage", "moving"):
        p += 0.16
    if offer == "discount_30_3mo" and reason == "price":
        p += 0.10
    if offer == "downgrade" and reason == "price":
        p += 0.12
    if offer == "pause_2mo" and reason in ("content", "competitor"):
        p -= 0.08
    if reason == "duplicate_account":
        p -= 0.18
    return float(min(0.92, max(0.03, p)))


def _repeat_churn_day(rng, offer, reason, risk):
    """Day of repeat churn inside 90 days, or None if retained."""
    p = 0.10 + 0.0028 * risk
    p += {"discount_30_3mo": 0.09, "pause_2mo": 0.02,
          "downgrade": 0.04, "no_offer_control": -0.03}[offer]
    if reason in ("content", "competitor"):
        p += 0.07
    if rng.random() >= min(0.85, max(0.02, p)):
        return None
    # Discount saves re-churn late (discount ending); pause saves
    # re-churn when billing resumes around day 60.
    if offer == "discount_30_3mo":
        day = int(rng.normal(74, 16))
    elif offer == "pause_2mo":
        day = int(rng.normal(63, 12))
    else:
        day = int(rng.normal(48, 24))
    return int(min(90, max(2, day)))


def generate():
    rng = np.random.default_rng(sm.SEED)
    RAW.mkdir(parents=True, exist_ok=True)
    plans = list(sm.PLANS)
    rows = []
    span = (END - START).days
    for i in range(1, N_CASES + 1):
        req = START + timedelta(days=int(rng.integers(0, span + 1)))
        plan = _choice(rng, plans, [0.34, 0.33, 0.21, 0.12])
        tenure = int(min(60, max(0, rng.gamma(2.2, 7.0))))
        reason = _choice(rng, sm.REASONS,
                         [0.27, 0.20, 0.14, 0.11, 0.07, 0.08,
                          0.05, 0.08])
        channel = _choice(rng, sm.CHANNELS, [0.36, 0.27, 0.13, 0.24])
        risk = int(min(99, max(1, rng.normal(
            52 + (10 if reason in ("competitor", "content") else 0)
            - min(tenure, 36) * 0.35, 20))))
        offer = _offer(rng, plan, reason, risk, tenure)
        saved = int(rng.random() < _save_prob(
            offer, reason, risk, tenure, channel))
        repeat = ""
        if saved:
            day = _repeat_churn_day(rng, offer, reason, risk)
            if day is not None:
                repeat = (req + timedelta(days=day)).isoformat()
        rows.append({
            "case_id": f"SAVE-{i:05d}",
            "customer_id": f"CUST-{int(rng.integers(100000, 999999))}",
            "request_date": req.isoformat(),
            "channel": channel, "plan": plan,
            "monthly_price_pkr": f"{sm.PLANS[plan]:.2f}",
            "tenure_months": tenure, "cancel_reason": reason,
            "risk_score": risk, "offer_type": offer,
            "saved_flag": saved, "repeat_churn_date": repeat,
        })

    # --- Planted defects (ledgered, quarantined openly) ---
    defects = []

    def add(row, defect):
        rows.append(row)
        defects.append(defect)

    base = dict(rows[0])
    for k in range(14):                      # duplicate case_id
        add(dict(rows[k * 37]), "duplicate_case_id")
    for k in range(10):                      # missing offer
        r = dict(base, case_id=f"SAVE-9{k:04d}", offer_type="")
        add(r, "missing_offer_type")
    for k in range(8):                       # unknown plan
        r = dict(base, case_id=f"SAVE-91{k:03d}", plan="Platinum")
        add(r, "unknown_plan")
    for k in range(7):                       # negative price
        r = dict(base, case_id=f"SAVE-92{k:03d}",
                 monthly_price_pkr="-499.00")
        add(r, "negative_price")
    for k in range(6):                       # risk score > 100
        r = dict(base, case_id=f"SAVE-93{k:03d}", risk_score=140)
        add(r, "invalid_risk_score")
    for k in range(6):                       # repeat churn before request
        r = dict(base, case_id=f"SAVE-94{k:03d}", saved_flag=1,
                 request_date="2025-05-10",
                 repeat_churn_date="2025-05-01")
        add(r, "repeat_churn_before_request")
    for k in range(5):                       # request outside window
        r = dict(base, case_id=f"SAVE-95{k:03d}",
                 request_date="2025-12-15", repeat_churn_date="")
        add(r, "request_outside_window")
    for k in range(5):                       # unsaved with repeat churn
        r = dict(base, case_id=f"SAVE-96{k:03d}", saved_flag=0,
                 request_date="2025-05-10",
                 repeat_churn_date="2025-06-01")
        add(r, "unsaved_with_repeat_churn")

    with open(RAW / "save_cases_SAMPLE.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    from collections import Counter
    ledger = Counter(defects)
    with open(RAW / "planted_defects_SAMPLE.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["defect", "planted_rows"])
        for defect in sorted(ledger):
            w.writerow([defect, ledger[defect]])

    with open(RAW / "offer_catalog_SAMPLE.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["offer_type", "offer_label", "terms",
                    "month1_billing", "day90_billing"])
        w.writerow(["discount_30_3mo", sm.OFFER_LABELS["discount_30_3mo"],
                    "30% off list price for 3 months",
                    "70% of list", "70% of list (month 3)"])
        w.writerow(["pause_2mo", sm.OFFER_LABELS["pause_2mo"],
                    "Billing paused 2 months, then full price",
                    "PKR 0", "100% of list"])
        w.writerow(["downgrade", sm.OFFER_LABELS["downgrade"],
                    "Move to next lower plan at its list price",
                    "Lower plan list", "Lower plan list"])
        w.writerow(["no_offer_control",
                    sm.OFFER_LABELS["no_offer_control"],
                    "No save offer; customer may still stay",
                    "100% of list if saved", "100% of list"])
    return {"raw_rows": len(rows), "planted_defects": sum(ledger.values()),
            "clean_expected": N_CASES}


if __name__ == "__main__":
    print(generate())
