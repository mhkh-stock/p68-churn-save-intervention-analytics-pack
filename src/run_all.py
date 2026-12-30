"""Rebuild everything deterministically, then verify (P68 SAMPLE).

Order: data -> metrics -> DQ -> charts -> workbook -> report ->
checks -> record check count -> rebuild workbook/report -> checks.
First pass tolerates only the check-count checks (the count is
recorded from that pass); final pass must be fully green. README's
check count must be updated to the recorded total if it changes.
"""
import json
from pathlib import Path

import pandas as pd

import build_report
import build_workbook
import charts
import checks
import data_quality
import generate_data
import metrics

ROOT = Path(__file__).resolve().parent.parent
COUNT_CHECKS = ("summary verification_checks", "readme check count")


def main():
    print("data:", generate_data.generate(), flush=True)
    metrics.build()
    raw, clean, quarantine = metrics.load()
    ledger = pd.read_csv(ROOT / "data/raw/planted_defects_SAMPLE.csv")
    dq = data_quality.run(raw, clean, quarantine, ledger)
    dq.to_csv(ROOT / "outputs/data_quality_SAMPLE.csv", index=False)
    print(f"data quality: {(dq['status'] == 'PASS').sum()} PASS, "
          f"{(dq['status'] == 'FAIL').sum()} FAIL", flush=True)
    if (dq["status"] == "FAIL").any():
        raise SystemExit(1)
    print("charts:", charts.build(), flush=True)
    print("workbook:", build_workbook.build().name, flush=True)
    print("report:", build_report.build().name, flush=True)
    passed, total, failures = checks.run_checks()
    print(f"checks: {passed}/{total}")
    real = [f for f in failures if not f.startswith(COUNT_CHECKS)]
    for f in failures:
        print("FAIL:", f)
    if real:
        raise SystemExit(1)
    sp = ROOT / "outputs/churn_save_summary_SAMPLE.json"
    summary = json.loads(sp.read_text())
    summary["verification_checks"] = total
    sp.write_text(json.dumps(summary, indent=2) + "\n")
    build_workbook.build()
    build_report.build()
    passed, total, failures = checks.run_checks()
    print(f"final checks: {passed}/{total}")
    for f in failures:
        print("FAIL:", f)
    if failures:
        raise SystemExit(1)
    s, t = summary, summary["total"]
    print(f"PASS {passed}/{total} checks | save rate "
          f"{t['save_rate_pct']:.2f}% | net retained PKR "
          f"{t['net_retained_value_90d_pkr']:,.0f} | MRR day90 PKR "
          f"{t['retained_mrr_day90_pkr']:,.0f}")


if __name__ == "__main__":
    main()
