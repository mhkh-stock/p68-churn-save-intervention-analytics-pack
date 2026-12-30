"""Data-quality rules as code for P68 (SAMPLE). PASS/FAIL per rule."""
import pandas as pd

import save_model as sm


def run(raw, clean, quarantine, ledger):
    rows = []

    def rule(name, ok, detail):
        rows.append({"rule": name,
                     "status": "PASS" if ok else "FAIL",
                     "detail": detail})

    rule("raw = clean + quarantine",
         len(raw) == len(clean) + len(quarantine),
         f"{len(raw)} = {len(clean)} + {len(quarantine)}")
    counts = quarantine["quarantine_reason"].value_counts().to_dict()
    for _, r in ledger.iterrows():
        rule(f"planted defect {r['defect']} quarantined exactly",
             counts.get(r["defect"], 0) == int(r["planted_rows"]),
             f"quarantined {counts.get(r['defect'], 0)} "
             f"vs planted {int(r['planted_rows'])}")
    rule("no extra quarantine reasons",
         set(counts) == set(ledger["defect"]),
         f"reasons {sorted(counts)}")
    rule("clean case_id unique", clean["case_id"].is_unique,
         f"{clean['case_id'].nunique()} unique of {len(clean)}")
    rule("clean plans known", set(clean["plan"]) <= set(sm.PLANS),
         f"plans {sorted(set(clean['plan']))}")
    rule("clean offers known", set(clean["offer_type"]) <= set(sm.OFFERS),
         f"offers {sorted(set(clean['offer_type']))}")
    rule("clean prices positive and equal plan list price",
         bool((clean["monthly_price_pkr"] > 0).all()) and all(
             sm.PLANS[p] == v for p, v in
             zip(clean["plan"], clean["monthly_price_pkr"])),
         "list prices from save_model.PLANS")
    rule("risk scores in 0-100",
         bool(clean["risk_score"].between(0, 100).all()),
         f"min {clean['risk_score'].min()} max {clean['risk_score'].max()}")
    rule("request dates inside 2025-01-01..2025-09-30",
         str(clean["request_date"].min()) >= "2025-01-01"
         and str(clean["request_date"].max()) <= "2025-09-30",
         f"{clean['request_date'].min()}..{clean['request_date'].max()}")
    rule("90-day window fully observed for every clean case",
         str(clean["request_date"].max()) <= "2025-10-02",
         "last request + 90 days <= 2025-12-31 observation end")
    rule("unsaved cases have no repeat churn",
         int(clean.loc[clean["saved_flag"] == 0,
                       "repeat_churn_90d_flag"].sum()) == 0,
         "repeat churn only defined after a save")
    rule("survival flags nested 30 >= 60 >= 90",
         bool((clean["retained_30d_flag"]
               >= clean["retained_60d_flag"]).all())
         and bool((clean["retained_60d_flag"]
                   >= clean["retained_90d_flag"]).all()),
         "retained at 90 implies retained at 60 and 30")
    rule("retained 90d + repeat churn = saves",
         int(clean["retained_90d_flag"].sum())
         + int(clean["repeat_churn_90d_flag"].sum())
         == int(clean["saved_flag"].sum()),
         f"{int(clean['retained_90d_flag'].sum())} + "
         f"{int(clean['repeat_churn_90d_flag'].sum())} = "
         f"{int(clean['saved_flag'].sum())} saves")
    rule("gross = collected + concession per case",
         bool((abs(clean["gross_retained_value_90d_pkr"]
                   - clean["retained_revenue_90d_pkr"]
                   - clean["offer_concession_cost_pkr"]) < 0.02).all()),
         "identity holds to rounding")
    rule("net = collected - handling per case",
         bool((abs(clean["net_retained_value_90d_pkr"]
                   - clean["retained_revenue_90d_pkr"]
                   + clean["handling_cost_pkr"]) < 0.02).all()),
         "concession never subtracted twice")
    rule("all four offer arms present incl. no-offer control",
         set(clean["offer_type"]) == set(sm.OFFERS),
         f"arms {sorted(set(clean['offer_type']))}")
    rule("every risk band x offer cell populated",
         len(clean.groupby(["risk_band", "offer_type"])) == 12,
         "3 bands x 4 offers, standardisation defined")
    return pd.DataFrame(rows)
