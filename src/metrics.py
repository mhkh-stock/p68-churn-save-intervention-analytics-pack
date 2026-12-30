"""Clean, load SQLite, and compute P68 metrics with pandas (SAMPLE)."""
import json
import sqlite3
from datetime import date
from pathlib import Path

import pandas as pd

import save_model as sm

ROOT = Path(__file__).resolve().parent.parent
RAW, OUT = ROOT / "data" / "raw", ROOT / "outputs"
DB = ROOT / "data" / "processed" / "sutlejstream_SAMPLE.db"
WINDOW_START, WINDOW_END = date(2025, 1, 1), date(2025, 9, 30)

# Quarantine priority: each defective row is counted once, under the
# first rule it breaks, in this order.
PRIORITY = ["unknown_plan", "request_outside_window", "negative_price",
            "invalid_risk_score", "missing_offer_type",
            "repeat_churn_before_request", "unsaved_with_repeat_churn",
            "duplicate_case_id"]


def _parse_date(v):
    try:
        return date.fromisoformat(str(v)[:10])
    except (ValueError, TypeError):
        return None


def classify(raw):
    """Split raw rows into clean / quarantine with reasons."""
    seen, clean_idx, reasons = set(), [], {}
    for idx, r in raw.iterrows():
        req = _parse_date(r["request_date"])
        rep = _parse_date(r["repeat_churn_date"]) \
            if str(r["repeat_churn_date"]).strip() not in ("", "nan") \
            else None
        price = pd.to_numeric(r["monthly_price_pkr"], errors="coerce")
        risk = pd.to_numeric(r["risk_score"], errors="coerce")
        saved = int(r["saved_flag"]) if str(r["saved_flag"]).strip() \
            in ("0", "1") else -1
        if r["plan"] not in sm.PLANS:
            reason = "unknown_plan"
        elif req is None or not WINDOW_START <= req <= WINDOW_END:
            reason = "request_outside_window"
        elif pd.isna(price) or price <= 0:
            reason = "negative_price"
        elif pd.isna(risk) or not 0 <= risk <= 100:
            reason = "invalid_risk_score"
        elif r["offer_type"] not in sm.OFFERS:
            reason = "missing_offer_type"
        elif rep is not None and req is not None and rep <= req:
            reason = "repeat_churn_before_request"
        elif saved == 0 and rep is not None:
            reason = "unsaved_with_repeat_churn"
        elif r["case_id"] in seen:
            reason = "duplicate_case_id"
        else:
            reason = None
        if reason is None:
            seen.add(r["case_id"])
            clean_idx.append(idx)
        else:
            reasons[idx] = reason
    clean = raw.loc[clean_idx].copy()
    quarantine = raw.loc[list(reasons)].copy()
    quarantine["quarantine_reason"] = [reasons[i] for i in quarantine.index]
    return clean, quarantine


def enrich(clean):
    """Add bands, survival flags and 90-day economics per case."""
    df = clean.copy()
    df["request_date"] = pd.to_datetime(df["request_date"]).dt.date
    df["monthly_price_pkr"] = df["monthly_price_pkr"].astype(float)
    df["tenure_months"] = df["tenure_months"].astype(int)
    df["risk_score"] = df["risk_score"].astype(int)
    df["saved_flag"] = df["saved_flag"].astype(int)
    df["risk_band"] = df["risk_score"].map(sm.risk_band)
    df["tenure_band"] = df["tenure_months"].map(sm.tenure_band)
    df["request_month"] = [d.strftime("%Y-%m") for d in df["request_date"]]
    df["offer_label"] = df["offer_type"].map(sm.OFFER_LABELS)
    econ, days_list = [], []
    for r in df.itertuples():
        rep = _parse_date(r.repeat_churn_date) \
            if str(r.repeat_churn_date).strip() not in ("", "nan") else None
        days = (rep - r.request_date).days if rep else None
        days_list.append(days if r.saved_flag else None)
        econ.append(sm.case_economics(r.offer_type, r.plan,
                                      r.monthly_price_pkr,
                                      bool(r.saved_flag), days))
    # Flags from the original list: pandas would turn None (no repeat
    # churn) into NaN in the numeric column and break retained_at.
    saved_list = list(df["saved_flag"])
    for h in (30, 60, 90):
        df[f"retained_{h}d_flag"] = [
            int(bool(s) and sm.retained_at(d, h))
            for s, d in zip(saved_list, days_list)]
    df["repeat_churn_90d_flag"] = [
        int(bool(s) and d is not None and d <= 90)
        for s, d in zip(saved_list, days_list)]
    df["days_to_repeat_churn"] = days_list
    for key in econ[0]:
        df[key] = [e[key] for e in econ]
    df["at_risk_mrr_pkr"] = df["monthly_price_pkr"]
    return df


def load():
    raw = pd.read_csv(RAW / "save_cases_SAMPLE.csv", dtype=str,
                      keep_default_na=False)
    clean_raw, quarantine = classify(raw)
    clean = enrich(clean_raw)
    return raw, clean, quarantine


def _agg(df):
    cases = len(df)
    saves = int(df["saved_flag"].sum())
    concession = float(df["offer_concession_cost_pkr"].sum())
    handling = float(df["handling_cost_pkr"].sum())
    collected = float(df["retained_revenue_90d_pkr"].sum())
    net = float(df["net_retained_value_90d_pkr"].sum())
    out = {
        "cases": cases, "saves": saves,
        "save_rate_pct": sm.rate(saves, cases),
        "at_risk_mrr_pkr": float(df["at_risk_mrr_pkr"].sum()),
        "gross_retained_value_90d_pkr":
            float(df["gross_retained_value_90d_pkr"].sum()),
        "retained_revenue_90d_pkr": collected,
        "offer_concession_cost_pkr": concession,
        "handling_cost_pkr": handling,
        "total_offer_cost_pkr": concession + handling,
        "net_retained_value_90d_pkr": net,
        "net_retained_value_per_case_pkr": net / cases if cases else None,
        "offer_cost_per_save_pkr": sm.per_save(concession + handling, saves),
        "concession_per_save_pkr": sm.per_save(concession, saves),
        "retained_mrr_day90_pkr": float(df["retained_mrr_day90_pkr"].sum()),
        "gross_retained_mrr_day90_pkr":
            float(df["gross_retained_mrr_day90_pkr"].sum()),
        "repeat_churn_90d": int(df["repeat_churn_90d_flag"].sum()),
        "repeat_churn_rate_of_saves_pct":
            sm.rate(int(df["repeat_churn_90d_flag"].sum()), saves),
    }
    for h in (30, 60, 90):
        kept = int(df[f"retained_{h}d_flag"].sum())
        out[f"retained_{h}d"] = kept
        out[f"survival_{h}d_of_saves_pct"] = sm.rate(kept, saves)
        out[f"retained_{h}d_of_cases_pct"] = sm.rate(kept, cases)
    return out


def _by(df, col, order=None):
    rows = []
    groups = df.groupby(col, sort=False)
    keys = order or sorted(groups.groups)
    for key in keys:
        if key not in groups.groups:
            continue
        row = {col: key}
        row.update(_agg(groups.get_group(key)))
        rows.append(row)
    return pd.DataFrame(rows)


def build_db(clean, quarantine):
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.executescript((ROOT / "sql" / "00_schema.sql").read_text())
    cols = ["case_id", "customer_id", "request_date", "request_month",
            "channel", "plan", "monthly_price_pkr", "tenure_months",
            "tenure_band", "cancel_reason", "risk_score", "risk_band",
            "offer_type", "saved_flag", "repeat_churn_date",
            "days_to_repeat_churn", "retained_30d_flag",
            "retained_60d_flag", "retained_90d_flag",
            "repeat_churn_90d_flag", "gross_retained_value_90d_pkr",
            "retained_revenue_90d_pkr", "offer_concession_cost_pkr",
            "handling_cost_pkr", "net_retained_value_90d_pkr",
            "retained_mrr_day90_pkr", "gross_retained_mrr_day90_pkr"]
    db = clean.copy()
    db["request_date"] = [d.isoformat() for d in db["request_date"]]
    db[cols].to_sql("save_cases", con, if_exists="append", index=False)
    q = quarantine.copy()
    q.to_sql("quarantine", con, if_exists="append", index=False)
    con.commit()
    con.close()


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    raw, clean, quarantine = load()
    build_db(clean, quarantine)

    by_offer = _by(clean, "offer_type", sm.OFFERS)
    by_offer.insert(1, "offer_label",
                    by_offer["offer_type"].map(sm.OFFER_LABELS))
    by_band_offer = clean.groupby(["risk_band", "offer_type"],
                                  sort=False)
    band_rows = []
    for band in ("Low", "Medium", "High"):
        for offer in sm.OFFERS:
            sub = clean[(clean["risk_band"] == band)
                        & (clean["offer_type"] == offer)]
            row = {"risk_band": band, "offer_type": offer}
            row.update(_agg(sub) if len(sub) else
                       {k: None for k in _agg(clean.iloc[:0])})
            band_rows.append(row)
    by_band_offer = pd.DataFrame(band_rows)
    by_tenure = _by(clean, "tenure_band",
                    ["0-2 mo", "3-11 mo", "12-23 mo", "24+ mo"])
    by_plan = _by(clean, "plan", list(sm.PLANS))
    by_channel = _by(clean, "channel", sm.CHANNELS)
    by_reason = _by(clean, "cancel_reason", sm.REASONS)
    monthly = _by(clean, "request_month")
    survival = by_offer[["offer_type", "offer_label", "cases", "saves",
                         "save_rate_pct", "retained_30d",
                         "survival_30d_of_saves_pct", "retained_60d",
                         "survival_60d_of_saves_pct", "retained_90d",
                         "survival_90d_of_saves_pct",
                         "repeat_churn_90d",
                         "repeat_churn_rate_of_saves_pct"]].copy()

    # Risk-mix standardisation (selection-bias adjustment).
    band_share = clean["risk_band"].value_counts(normalize=True).to_dict()
    weights = {b: float(band_share.get(b, 0.0))
               for b in ("Low", "Medium", "High")}
    std_rows, standardised = [], {}
    for offer in sm.OFFERS:
        sub = by_band_offer[by_band_offer["offer_type"] == offer]
        rates = dict(zip(sub["risk_band"], sub["save_rate_pct"]))
        nets = dict(zip(sub["risk_band"],
                        sub["net_retained_value_per_case_pkr"]))
        adj_rate = sm.standardised_rate(rates, weights)
        adj_net = sm.standardised_rate(nets, weights)
        standardised[offer] = {"adjusted_save_rate_pct": adj_rate,
                               "adjusted_net_per_case_pkr": adj_net}
        raw_row = by_offer[by_offer["offer_type"] == offer].iloc[0]
        std_rows.append({
            "offer_type": offer,
            "offer_label": sm.OFFER_LABELS[offer],
            "cases": int(raw_row["cases"]),
            "raw_save_rate_pct": float(raw_row["save_rate_pct"]),
            "risk_standardised_save_rate_pct": adj_rate,
            "raw_net_per_case_pkr":
                float(raw_row["net_retained_value_per_case_pkr"]),
            "risk_standardised_net_per_case_pkr": adj_net,
        })
    std = pd.DataFrame(std_rows)
    control = standardised["no_offer_control"]
    for offer in sm.OFFERS:
        standardised[offer]["adjusted_save_rate_vs_control_pp"] = \
            standardised[offer]["adjusted_save_rate_pct"] \
            - control["adjusted_save_rate_pct"]
        standardised[offer]["adjusted_net_vs_control_per_case_pkr"] = \
            standardised[offer]["adjusted_net_per_case_pkr"] \
            - control["adjusted_net_per_case_pkr"]
    std["adjusted_save_rate_vs_control_pp"] = [
        standardised[o]["adjusted_save_rate_vs_control_pp"]
        for o in std["offer_type"]]
    std["adjusted_net_vs_control_per_case_pkr"] = [
        standardised[o]["adjusted_net_vs_control_per_case_pkr"]
        for o in std["offer_type"]]

    total = _agg(clean)
    offers_summary = {}
    for r in by_offer.itertuples():
        offers_summary[r.offer_type] = {
            k: (float(getattr(r, k)) if k not in ("cases", "saves")
                else int(getattr(r, k)))
            for k in by_offer.columns
            if k not in ("offer_type", "offer_label")}
        offers_summary[r.offer_type].update(standardised[r.offer_type])

    # Best/worst segment headlines (min 50 cases to avoid noise).
    def _extreme(frame, col, key, largest=True):
        f = frame[frame["cases"] >= 50]
        idx = f[key].idxmax() if largest else f[key].idxmin()
        return str(f.loc[idx, col]), float(f.loc[idx, key])

    summary = {
        "company": sm.COMPANY, "sample": True, "seed": sm.SEED,
        "period_start": str(clean["request_date"].min()),
        "period_end": str(clean["request_date"].max()),
        "observation_end": "2025-12-31",
        "raw_rows": len(raw), "clean_rows": len(clean),
        "quarantine_rows": len(quarantine),
        "quarantine_by_reason":
            quarantine["quarantine_reason"].value_counts().to_dict(),
        "handling_cost_per_case_pkr": sm.HANDLING_COST_PKR,
        "risk_band_weights": weights,
        "total": {k: (float(v) if isinstance(v, float) else v)
                  for k, v in total.items()},
        "by_offer": offers_summary,
        "best_reason_save_rate": _extreme(by_reason, "cancel_reason",
                                          "save_rate_pct"),
        "worst_reason_save_rate": _extreme(by_reason, "cancel_reason",
                                           "save_rate_pct", False),
        "best_channel_save_rate": _extreme(by_channel, "channel",
                                           "save_rate_pct"),
        "verification_checks": 0,
    }
    summary["quarantine_by_reason"] = {
        k: int(v) for k, v in summary["quarantine_by_reason"].items()}

    # Recommendations (quantified, assumptions stated, overlap noted).
    disc = offers_summary["discount_30_3mo"]
    pause = offers_summary["pause_2mo"]
    down = offers_summary["downgrade"]
    ctrl = offers_summary["no_offer_control"]
    recs = pd.DataFrame([
        {"rank": 1, "recommendation":
         "Judge offers on risk-standardised save rate and net value "
         "per case, never raw save rate (assignment is not random)",
         "basis": "Standardised comparison vs no-offer control",
         "value_pkr": None,
         "assumption": "Risk band captures the main selection; "
                       "unobserved differences remain (see method)"},
        {"rank": 2, "recommendation":
         "Keep pause as first offer for low-usage/moving reasons; "
         "its concession is deferred billing, not a price cut",
         "basis": f"Pause adjusted save rate "
                  f"{pause['adjusted_save_rate_pct']:.2f}% vs control "
                  f"{ctrl['adjusted_save_rate_pct']:.2f}%",
         "value_pkr": pause["net_retained_value_90d_pkr"],
         "assumption": "90-day window; paused months collect PKR 0"},
        {"rank": 3, "recommendation":
         "Cap discount saves: highest repeat churn inside 90 days; "
         "test a smaller discount or downgrade-first for price cases",
         "basis": f"Discount repeat churn "
                  f"{disc['repeat_churn_rate_of_saves_pct']:.2f}% of saves, "
                  f"concession/save PKR {disc['concession_per_save_pkr']:,.0f}",
         "value_pkr": disc["offer_concession_cost_pkr"],
         "assumption": "Concession = list value minus collected "
                       "revenue over survived period"},
        {"rank": 4, "recommendation":
         "Use downgrade for price cases on Premium/Family before "
         "discounting; it keeps a paying plan at lower MRR",
         "basis": f"Downgrade adjusted net/case PKR "
                  f"{down['adjusted_net_per_case_pkr']:,.0f} vs discount "
                  f"PKR {disc['adjusted_net_per_case_pkr']:,.0f}",
         "value_pkr": down["net_retained_value_90d_pkr"],
         "assumption": "Downgraded plan held for the 90-day window"},
        {"rank": 5, "recommendation":
         "Fix the save-desk extract: quarantine rules as code on "
         "every export; log offer eligibility and assignment reason",
         "basis": f"{len(quarantine)} defective rows quarantined "
                  f"of {len(raw)} raw",
         "value_pkr": None,
         "assumption": "Assignment logging enables a real randomised "
                       "holdout next quarter"},
    ])

    by_offer.to_csv(OUT / "save_by_offer_SAMPLE.csv", index=False)
    by_band_offer.to_csv(OUT / "save_by_risk_band_offer_SAMPLE.csv",
                         index=False)
    std.to_csv(OUT / "standardised_comparison_SAMPLE.csv", index=False)
    survival.to_csv(OUT / "survival_by_offer_SAMPLE.csv", index=False)
    by_tenure.to_csv(OUT / "save_by_tenure_SAMPLE.csv", index=False)
    by_plan.to_csv(OUT / "save_by_plan_SAMPLE.csv", index=False)
    by_channel.to_csv(OUT / "save_by_channel_SAMPLE.csv", index=False)
    by_reason.to_csv(OUT / "save_by_reason_SAMPLE.csv", index=False)
    monthly.to_csv(OUT / "monthly_trend_SAMPLE.csv", index=False)
    quarantine.to_csv(OUT / "quarantine_SAMPLE.csv", index=False)
    recs.to_csv(OUT / "recommendations_SAMPLE.csv", index=False)
    clean_out = clean.copy()
    clean_out["request_date"] = [d.isoformat()
                                 for d in clean_out["request_date"]]
    clean_out.to_csv(OUT / "clean_cases_SAMPLE.csv", index=False)
    (OUT / "churn_save_summary_SAMPLE.json").write_text(
        json.dumps(summary, indent=2) + "\n")
    return summary


if __name__ == "__main__":
    s = build()
    print(s["clean_rows"], "clean,", s["quarantine_rows"], "quarantined")
