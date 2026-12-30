"""Independent verification for P68 (SAMPLE).

Headlines are recomputed with plain dict loops over the raw CSV
(no pandas groupby), cross-checked against the SQL in sql/ run on
the SQLite DB, the workbook formulas, and hand-computed variant
inputs. Docs numbers are machine-checked against the summary.
"""
import csv
import json
import sqlite3
from collections import defaultdict
from datetime import date
from pathlib import Path

import save_model as sm

ROOT = Path(__file__).resolve().parent.parent
OUT, RAW = ROOT / "outputs", ROOT / "data" / "raw"
TOL = 0.02
RESULTS = []
AGG_KEYS = ["cases", "saves", "save_rate_pct", "at_risk_mrr_pkr",
            "gross_retained_value_90d_pkr", "retained_revenue_90d_pkr",
            "offer_concession_cost_pkr", "handling_cost_pkr",
            "total_offer_cost_pkr", "net_retained_value_90d_pkr",
            "net_retained_value_per_case_pkr", "offer_cost_per_save_pkr",
            "concession_per_save_pkr", "retained_mrr_day90_pkr",
            "gross_retained_mrr_day90_pkr", "repeat_churn_90d",
            "repeat_churn_rate_of_saves_pct", "retained_30d",
            "survival_30d_of_saves_pct", "retained_30d_of_cases_pct",
            "retained_60d", "survival_60d_of_saves_pct",
            "retained_60d_of_cases_pct", "retained_90d",
            "survival_90d_of_saves_pct", "retained_90d_of_cases_pct"]


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    return ok


def close(name, got, want, tol=TOL):
    if want is None or got is None:
        return check(name, got is None and want is None,
                     f"got {got} want {want}")
    return check(name, abs(float(got) - float(want)) <= tol,
                 f"got {got} want {want}")


def read_csv(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def agg(rows):
    """Dict-loop aggregate over enriched row dicts."""
    cases = len(rows)
    saves = sum(r["saved_flag"] for r in rows)
    concession = sum(r["offer_concession_cost_pkr"] for r in rows)
    handling = sum(r["handling_cost_pkr"] for r in rows)
    net = sum(r["net_retained_value_90d_pkr"] for r in rows)
    out = {
        "cases": cases, "saves": saves,
        "save_rate_pct": sm.rate(saves, cases),
        "at_risk_mrr_pkr": sum(r["monthly_price_pkr"] for r in rows),
        "gross_retained_value_90d_pkr":
            sum(r["gross_retained_value_90d_pkr"] for r in rows),
        "retained_revenue_90d_pkr":
            sum(r["retained_revenue_90d_pkr"] for r in rows),
        "offer_concession_cost_pkr": concession,
        "handling_cost_pkr": handling,
        "total_offer_cost_pkr": concession + handling,
        "net_retained_value_90d_pkr": net,
        "net_retained_value_per_case_pkr": net / cases if cases else None,
        "offer_cost_per_save_pkr": sm.per_save(concession + handling,
                                               saves),
        "concession_per_save_pkr": sm.per_save(concession, saves),
        "retained_mrr_day90_pkr":
            sum(r["retained_mrr_day90_pkr"] for r in rows),
        "gross_retained_mrr_day90_pkr":
            sum(r["gross_retained_mrr_day90_pkr"] for r in rows),
        "repeat_churn_90d": sum(r["repeat_churn_90d_flag"] for r in rows),
    }
    out["repeat_churn_rate_of_saves_pct"] = sm.rate(
        out["repeat_churn_90d"], saves)
    for h in (30, 60, 90):
        kept = sum(r[f"retained_{h}d_flag"] for r in rows)
        out[f"retained_{h}d"] = kept
        out[f"survival_{h}d_of_saves_pct"] = sm.rate(kept, saves)
        out[f"retained_{h}d_of_cases_pct"] = sm.rate(kept, cases)
    return out


def compare_agg(prefix, got, want):
    for k in AGG_KEYS:
        close(f"{prefix} {k}", got.get(k), want.get(k),
              tol=0.01 if k.endswith("_pct") else 1.0)


def run_checks():
    RESULTS.clear()
    s = json.loads((OUT / "churn_save_summary_SAMPLE.json").read_text())
    raw = read_csv(RAW / "save_cases_SAMPLE.csv")
    ledger = {r["defect"]: int(r["planted_rows"])
              for r in read_csv(RAW / "planted_defects_SAMPLE.csv")}

    # --- Independent quarantine + enrichment (dict loop) ---
    seen, clean, quar = set(), [], defaultdict(int)
    for r in raw:
        req = date.fromisoformat(r["request_date"]) \
            if r["request_date"] else None
        rep = date.fromisoformat(r["repeat_churn_date"]) \
            if r["repeat_churn_date"] else None
        price, risk = float(r["monthly_price_pkr"]), float(r["risk_score"])
        saved = int(r["saved_flag"])
        if r["plan"] not in sm.PLANS:
            reason = "unknown_plan"
        elif req is None or not date(2025, 1, 1) <= req <= date(2025, 9, 30):
            reason = "request_outside_window"
        elif price <= 0:
            reason = "negative_price"
        elif not 0 <= risk <= 100:
            reason = "invalid_risk_score"
        elif r["offer_type"] not in sm.OFFERS:
            reason = "missing_offer_type"
        elif rep is not None and rep <= req:
            reason = "repeat_churn_before_request"
        elif saved == 0 and rep is not None:
            reason = "unsaved_with_repeat_churn"
        elif r["case_id"] in seen:
            reason = "duplicate_case_id"
        else:
            reason = None
        if reason:
            quar[reason] += 1
            continue
        seen.add(r["case_id"])
        days = (rep - req).days if rep else None
        econ = sm.case_economics(r["offer_type"], r["plan"], price,
                                 bool(saved), days)
        row = dict(r)
        row.update({
            "monthly_price_pkr": price, "saved_flag": saved,
            "risk_band": sm.risk_band(int(risk)),
            "tenure_band": sm.tenure_band(int(r["tenure_months"])),
            "request_month": r["request_date"][:7],
            "repeat_churn_90d_flag":
                int(bool(saved) and days is not None and days <= 90),
        })
        for h in (30, 60, 90):
            row[f"retained_{h}d_flag"] = int(
                bool(saved) and sm.retained_at(days, h))
        row.update(econ)
        clean.append(row)

    check("raw rows", len(raw) == s["raw_rows"])
    check("clean rows", len(clean) == s["clean_rows"])
    check("quarantine rows", sum(quar.values()) == s["quarantine_rows"])
    check("raw = clean + quarantine",
          len(raw) == len(clean) + sum(quar.values()))
    for defect, planted in ledger.items():
        check(f"ledger {defect}", quar[defect] == planted)
        check(f"summary quarantine {defect}",
              s["quarantine_by_reason"].get(defect) == planted)

    # --- Dict-loop headlines vs summary ---
    compare_agg("dict total", agg(clean), s["total"])
    by_offer = {o: agg([r for r in clean if r["offer_type"] == o])
                for o in sm.OFFERS}
    for offer in sm.OFFERS:
        compare_agg(f"dict {offer}", by_offer[offer], s["by_offer"][offer])

    # --- Every output CSV row vs dict loop ---
    def check_csv(fname, key_cols, group_fn):
        for r in read_csv(OUT / fname):
            rows = group_fn(r)
            want = agg(rows)
            label = fname + " " + "/".join(r[c] for c in key_cols)
            for k in AGG_KEYS:
                if k in r and r[k] != "":
                    close(f"{label} {k}", float(r[k]), want[k],
                          tol=0.01 if k.endswith("_pct") else 1.0)

    check_csv("save_by_offer_SAMPLE.csv", ["offer_type"],
              lambda r: [x for x in clean
                         if x["offer_type"] == r["offer_type"]])
    check_csv("save_by_risk_band_offer_SAMPLE.csv",
              ["risk_band", "offer_type"],
              lambda r: [x for x in clean
                         if x["risk_band"] == r["risk_band"]
                         and x["offer_type"] == r["offer_type"]])
    for fname, col in [("save_by_tenure_SAMPLE.csv", "tenure_band"),
                       ("save_by_plan_SAMPLE.csv", "plan"),
                       ("save_by_channel_SAMPLE.csv", "channel"),
                       ("save_by_reason_SAMPLE.csv", "cancel_reason"),
                       ("monthly_trend_SAMPLE.csv", "request_month")]:
        check_csv(fname, [col],
                  lambda r, c=col: [x for x in clean if x[c] == r[c]])
    check_csv("survival_by_offer_SAMPLE.csv", ["offer_type"],
              lambda r: [x for x in clean
                         if x["offer_type"] == r["offer_type"]])

    # --- Standardisation recomputed by dict loop ---
    weights = {b: sum(1 for r in clean if r["risk_band"] == b)
               / len(clean) for b in ("Low", "Medium", "High")}
    for b, w in weights.items():
        close(f"risk weight {b}", w, s["risk_band_weights"][b], 1e-9)
    adj = {}
    for offer in sm.OFFERS:
        rates, nets = {}, {}
        for b in weights:
            sub = agg([r for r in clean if r["risk_band"] == b
                       and r["offer_type"] == offer])
            rates[b] = sub["save_rate_pct"]
            nets[b] = sub["net_retained_value_per_case_pkr"]
        adj[offer] = (sm.standardised_rate(rates, weights),
                       sm.standardised_rate(nets, weights))
    for offer in sm.OFFERS:
        close(f"std save rate {offer}", adj[offer][0],
              s["by_offer"][offer]["adjusted_save_rate_pct"], 0.01)
        close(f"std net/case {offer}", adj[offer][1],
              s["by_offer"][offer]["adjusted_net_per_case_pkr"], 1.0)
        close(f"std vs control pp {offer}",
              adj[offer][0] - adj["no_offer_control"][0],
              s["by_offer"][offer]["adjusted_save_rate_vs_control_pp"],
              0.01)
    for r in read_csv(OUT / "standardised_comparison_SAMPLE.csv"):
        close(f"std csv rate {r['offer_type']}",
              float(r["risk_standardised_save_rate_pct"]),
              adj[r["offer_type"]][0], 0.01)
        close(f"std csv raw {r['offer_type']}",
              float(r["raw_save_rate_pct"]),
              by_offer[r["offer_type"]]["save_rate_pct"], 0.01)

    # --- SQL recomputation against SQLite ---
    con = sqlite3.connect(ROOT / "data/processed/sutlejstream_SAMPLE.db")
    con.row_factory = sqlite3.Row

    def sql_queries(fname):
        text = (ROOT / "sql" / fname).read_text()
        stmts = [q.strip() for q in text.split(";") if "SELECT" in q]
        return [con.execute(q).fetchall() for q in stmts]

    q1, q2 = sql_queries("01_save_economics.sql")
    compare_agg("sql total", dict(q1[0]), s["total"])
    for row in q2:
        d = dict(row)
        compare_agg(f"sql {d['offer_type']}", d, s["by_offer"][d["offer_type"]])
    seg = sql_queries("02_segments_survival.sql")
    for row in seg[0]:
        d = dict(row)
        want = agg([r for r in clean if r["risk_band"] == d["risk_band"]
                    and r["offer_type"] == d["offer_type"]])
        compare_agg(f"sql band {d['risk_band']}/{d['offer_type']}",
                    d, want)
    for rows, col in zip(seg[1:6], ["tenure_band", "plan", "channel",
                                    "cancel_reason", "request_month"]):
        for row in rows:
            d = dict(row)
            want = agg([r for r in clean if r[col] == d[col]])
            compare_agg(f"sql {col} {d[col]}", d, want)
    for row in seg[6]:
        d = dict(row)
        close(f"sql weight {d['risk_band']}", d["weight"],
              weights[d["risk_band"]], 1e-9)
    q = sql_queries("03_quarantine.sql")
    for row in q[0]:
        check(f"sql quarantine {row['quarantine_reason']}",
              row["rows_quarantined"] == ledger[row["quarantine_reason"]])
    check("sql clean/quarantine counts",
          q[1][0]["clean_rows"] == s["clean_rows"]
          and q[1][0]["quarantine_rows"] == s["quarantine_rows"])
    con.close()

    # --- Workbook formulas live ---
    from openpyxl import load_workbook
    wb = load_workbook(OUT / "churn_save_workbook_SAMPLE.xlsx")
    check("workbook sheets", {"ReadMe", "Dashboard", "Cases", "ByOffer",
                              "RiskBandOffer", "Standardised",
                              "Survival", "ByReason", "Monthly",
                              "Recommendations", "DataQuality"}
          <= set(wb.sheetnames))
    dash = wb["Dashboard"]
    formulas = [str(dash.cell(row=i, column=2).value)
                for i in range(2, 40)
                if isinstance(dash.cell(row=i, column=2).value, str)
                and dash.cell(row=i, column=2).value.startswith("=")]
    check("workbook dashboard formulas >= 15", len(formulas) >= 15,
          f"{len(formulas)} formulas")
    check("workbook uses SUMIFS/COUNTIF over Cases",
          any("SUMIFS" in f and "Cases!" in f for f in formulas)
          and any("COUNTIF" in f for f in formulas))
    check("workbook Cases rows = clean rows",
          wb["Cases"].max_row - 1 == s["clean_rows"])
    readme_ws = " ".join(str(c.value) for c in wb["ReadMe"]["A"]
                         if c.value)
    check("workbook selection-bias warning",
          "not assigned at random" in readme_ws)

    # --- Output files present and non-trivial ---
    for name in ["churn_save_summary_SAMPLE.json",
                 "churn_save_workbook_SAMPLE.xlsx",
                 "churn_save_report_SAMPLE.pdf",
                 "save_rate_raw_vs_standardised_SAMPLE.png",
                 "post_save_survival_SAMPLE.png",
                 "retained_value_vs_cost_SAMPLE.png",
                 "save_rate_by_risk_band_SAMPLE.png",
                 "quarantine_SAMPLE.csv", "data_quality_SAMPLE.csv",
                 "recommendations_SAMPLE.csv", "clean_cases_SAMPLE.csv"]:
        p = OUT / name
        check(f"output {name}", p.exists() and p.stat().st_size > 500,
              f"{p.stat().st_size if p.exists() else 0} bytes")
    dq = read_csv(OUT / "data_quality_SAMPLE.csv")
    check("data quality all PASS",
          all(r["status"] == "PASS" for r in dq) and len(dq) >= 15)

    # --- Hand-computed variants ---
    check("hand rate zero denominator", sm.rate(3, 0) is None)
    check("hand rate", sm.rate(1, 4) == 25.0)
    check("hand per_save zero saves", sm.per_save(1000, 0) is None)
    check("hand per_save", sm.per_save(1000, 4) == 250.0)
    check("hand risk bands", (sm.risk_band(39), sm.risk_band(40),
                              sm.risk_band(69), sm.risk_band(70))
          == ("Low", "Medium", "Medium", "High"))
    check("hand tenure bands",
          (sm.tenure_band(2), sm.tenure_band(3), sm.tenure_band(11),
           sm.tenure_band(12), sm.tenure_band(23), sm.tenure_band(24))
          == ("0-2 mo", "3-11 mo", "3-11 mo", "12-23 mo",
              "12-23 mo", "24+ mo"))
    check("hand retained boundary day 30 not retained",
          sm.retained_at(30, 30) is False
          and sm.retained_at(31, 30) is True
          and sm.retained_at(None, 90) is True
          and sm.retained_at(90, 90) is False)
    # Discount save, Premium 1499, survives full 90d:
    # gross 4497, collected 0.7*4497=3147.90, concession 1349.10,
    # net 3147.90-350=2797.90, day90 MRR 1049.30.
    e = sm.case_economics("discount_30_3mo", "Premium", 1499.0, True, None)
    close("hand discount gross", e["gross_retained_value_90d_pkr"], 4497.0)
    close("hand discount collected", e["retained_revenue_90d_pkr"], 3147.90)
    close("hand discount concession", e["offer_concession_cost_pkr"], 1349.10)
    close("hand discount net", e["net_retained_value_90d_pkr"], 2797.90)
    close("hand discount mrr90", e["retained_mrr_day90_pkr"], 1049.30)
    # Pause save, Standard 899, churns day 75: gross 899*2.5=2247.50,
    # collected 899*(75-60)/30=449.50, concession 1798.00, mrr90 0.
    e = sm.case_economics("pause_2mo", "Standard", 899.0, True, 75)
    close("hand pause gross", e["gross_retained_value_90d_pkr"], 2247.50)
    close("hand pause collected", e["retained_revenue_90d_pkr"], 449.50)
    close("hand pause concession", e["offer_concession_cost_pkr"], 1798.00)
    close("hand pause mrr90 churned", e["retained_mrr_day90_pkr"], 0.0)
    # Pause save surviving: collected one month at full price, MRR back.
    e = sm.case_economics("pause_2mo", "Standard", 899.0, True, None)
    close("hand pause survivor collected",
          e["retained_revenue_90d_pkr"], 899.0)
    close("hand pause survivor mrr90", e["retained_mrr_day90_pkr"], 899.0)
    # Downgrade Family 1999 -> Premium 1499, churns day 45:
    # gross 1999*1.5=2998.50, collected 1499*1.5=2248.50.
    e = sm.case_economics("downgrade", "Family", 1999.0, True, 45)
    close("hand downgrade gross", e["gross_retained_value_90d_pkr"], 2998.50)
    close("hand downgrade collected", e["retained_revenue_90d_pkr"], 2248.50)
    close("hand downgrade concession",
          e["offer_concession_cost_pkr"], 750.0)
    # Control save full price; unsaved case only costs handling.
    e = sm.case_economics("no_offer_control", "Basic", 499.0, True, None)
    close("hand control collected", e["retained_revenue_90d_pkr"], 1497.0)
    close("hand control concession", e["offer_concession_cost_pkr"], 0.0)
    e = sm.case_economics("discount_30_3mo", "Basic", 499.0, False, None)
    close("hand unsaved net = -handling",
          e["net_retained_value_90d_pkr"], -350.0)
    close("hand unsaved collected", e["retained_revenue_90d_pkr"], 0.0)
    # Standardisation by hand: 0.5*10 + 0.3*20 + 0.2*30 = 17.
    close("hand standardised rate",
          sm.standardised_rate({"Low": 10, "Medium": 20, "High": 30},
                               {"Low": 0.5, "Medium": 0.3, "High": 0.2}),
          17.0, 1e-9)
    check("hand standardised missing band is None",
          sm.standardised_rate({"Low": 10}, {"Low": 0.5, "High": 0.5})
          is None)
    check("hand effective prices",
          sm.effective_price("discount_30_3mo", "Premium", 1499.0) == 1049.3
          and sm.effective_price("pause_2mo", "Premium", 1499.0) == 0.0
          and sm.effective_price("downgrade", "Premium", 1499.0) == 899.0
          and sm.effective_price("no_offer_control", "Premium", 1499.0)
          == 1499.0)

    # --- Docs numbers machine-checked ---
    readme = (ROOT / "README.md").read_text()
    t = s["total"]
    needles = [
        f"{s['clean_rows']:,}", f"{s['quarantine_rows']}",
        f"{t['save_rate_pct']:.2f}%",
        f"PKR {t['net_retained_value_90d_pkr']:,.0f}",
        f"PKR {t['retained_mrr_day90_pkr']:,.0f}",
        f"{s['by_offer']['discount_30_3mo']['adjusted_save_rate_pct']:.2f}%",
        f"{s['by_offer']['no_offer_control']['adjusted_save_rate_pct']:.2f}%",
        "SutlejStream Media", "seed 68", "not random",
    ]
    for needle in needles:
        check(f"readme contains {needle!r}", needle in readme)
    check("summary verification_checks",
          s["verification_checks"] == len(RESULTS) + 2)
    check("readme check count",
          f"{s['verification_checks']} checks" in readme
          or f"({s['verification_checks']} checks)" in readme)

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    failures = [f"{n}: {d}" for n, ok, d in RESULTS if not ok]
    return passed, len(RESULTS), failures


if __name__ == "__main__":
    p, total, fails = run_checks()
    print(f"{p}/{total}")
    for f in fails:
        print("FAIL:", f)
