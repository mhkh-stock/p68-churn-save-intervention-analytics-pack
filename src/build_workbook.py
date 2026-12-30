"""Live-formula Excel workbook for P68 (SAMPLE, openpyxl).

Dashboard cells are formulas over the Cases sheet — change a data
cell and the headline moves.
"""
import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
HEAD = PatternFill("solid", fgColor="0F766E")
HEAD_FONT = Font(color="FFFFFF", bold=True)
TITLE = Font(size=15, bold=True)
BOLD = Font(bold=True)


def _sheet(wb, title, df, width=18):
    ws = wb.create_sheet(title)
    for j, col in enumerate(df.columns, 1):
        c = ws.cell(row=1, column=j, value=str(col))
        c.fill, c.font = HEAD, HEAD_FONT
        ws.column_dimensions[get_column_letter(j)].width = width
    for i, row in enumerate(df.itertuples(index=False), 2):
        for j, v in enumerate(row, 1):
            ws.cell(row=i, column=j,
                    value=v.item() if hasattr(v, "item") else v)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    return ws


def build():
    s = json.loads((OUT / "churn_save_summary_SAMPLE.json").read_text())
    cases = pd.read_csv(OUT / "clean_cases_SAMPLE.csv").fillna("")
    keep = ["case_id", "request_date", "request_month", "channel",
            "plan", "monthly_price_pkr", "tenure_months", "tenure_band",
            "cancel_reason", "risk_score", "risk_band", "offer_type",
            "saved_flag", "repeat_churn_date", "days_to_repeat_churn",
            "retained_30d_flag", "retained_60d_flag",
            "retained_90d_flag", "repeat_churn_90d_flag",
            "gross_retained_value_90d_pkr", "retained_revenue_90d_pkr",
            "offer_concession_cost_pkr", "handling_cost_pkr",
            "net_retained_value_90d_pkr", "retained_mrr_day90_pkr"]
    cases = cases[keep]
    by_offer = pd.read_csv(OUT / "save_by_offer_SAMPLE.csv")
    band = pd.read_csv(OUT / "save_by_risk_band_offer_SAMPLE.csv")
    std = pd.read_csv(OUT / "standardised_comparison_SAMPLE.csv")
    surv = pd.read_csv(OUT / "survival_by_offer_SAMPLE.csv")
    reason = pd.read_csv(OUT / "save_by_reason_SAMPLE.csv")
    monthly = pd.read_csv(OUT / "monthly_trend_SAMPLE.csv")
    recs = pd.read_csv(OUT / "recommendations_SAMPLE.csv").fillna("")
    dq = pd.read_csv(OUT / "data_quality_SAMPLE.csv").fillna("")

    wb = Workbook()
    ws = wb.active
    ws.title = "ReadMe"
    ws.column_dimensions["A"].width = 105
    lines = [
        "P68 — Churn-Save Intervention Analytics Pack "
        "(SutlejStream Media SAMPLE, fictional)",
        "SAMPLE delivery on synthetic data — never real client work.",
        f"Requests {s['period_start']} to {s['period_end']}, "
        f"90-day follow-up complete, money PKR.",
        "Dashboard cells are LIVE formulas over the Cases sheet — "
        "change a data cell and the headline moves.",
        "WARNING: offers were not assigned at random. Compare offers "
        "on the Standardised sheet (risk-band standardised), never "
        "on raw save rate alone. See docs/method.md.",
        f"Verification checks: {s['verification_checks']} "
        "(src/checks.py, independent recomputation).",
    ]
    for i, line in enumerate(lines, 1):
        c = ws.cell(row=i, column=1, value=line)
        c.alignment = Alignment(wrap_text=True)
        if i == 1:
            c.font = TITLE

    _sheet(wb, "Cases", cases, 16)
    _sheet(wb, "ByOffer", by_offer, 17)
    _sheet(wb, "RiskBandOffer", band, 17)
    _sheet(wb, "Standardised", std, 20)
    _sheet(wb, "Survival", surv, 17)
    _sheet(wb, "ByReason", reason, 17)
    _sheet(wb, "Monthly", monthly, 17)
    _sheet(wb, "Recommendations", recs, 42)
    _sheet(wb, "DataQuality", dq, 46)

    col = {name: get_column_letter(i + 1)
           for i, name in enumerate(cases.columns)}
    n = len(cases) + 1

    def rng(name):
        return f"Cases!{col[name]}2:{col[name]}{n}"

    dash = wb.create_sheet("Dashboard", 1)
    dash.column_dimensions["A"].width = 48
    dash.column_dimensions["B"].width = 24
    dash.column_dimensions["C"].width = 54
    rows = [
        ("Clean cases", f"=COUNTA({rng('case_id')})", "live count"),
        ("Saves", f"=SUM({rng('saved_flag')})", ""),
        ("Overall save rate %", "=100*B3/B2", "saves / cases"),
        ("At-risk MRR PKR", f"=SUM({rng('monthly_price_pkr')})", ""),
        ("Retained revenue 90d PKR",
         f"=SUM({rng('retained_revenue_90d_pkr')})", "collected"),
        ("Offer concession cost PKR",
         f"=SUM({rng('offer_concession_cost_pkr')})", ""),
        ("Handling cost PKR", f"=SUM({rng('handling_cost_pkr')})", ""),
        ("Net retained value 90d PKR",
         f"=SUM({rng('net_retained_value_90d_pkr')})",
         "collected minus handling"),
        ("Retained MRR at day 90 PKR",
         f"=SUM({rng('retained_mrr_day90_pkr')})", ""),
        ("Repeat churn within 90d (saves)",
         f"=SUM({rng('repeat_churn_90d_flag')})", ""),
        ("Survival 90d of saves %",
         f"=100*SUM({rng('retained_90d_flag')})/B3", ""),
    ]
    for offer in ("discount_30_3mo", "pause_2mo", "downgrade",
                  "no_offer_control"):
        rows.append((
            f"Save rate % — {offer} (raw, not comparable)",
            f"=100*SUMIFS({rng('saved_flag')},{rng('offer_type')},"
            f"\"{offer}\")/COUNTIF({rng('offer_type')},\"{offer}\")",
            "raw; use Standardised sheet for comparison"))
        rows.append((
            f"Net retained value PKR — {offer}",
            f"=SUMIF({rng('offer_type')},\"{offer}\","
            f"{rng('net_retained_value_90d_pkr')})", ""))
    dash.cell(row=1, column=1,
               value="Dashboard — SAMPLE (live formulas)").font = TITLE
    for i, (label, formula, note) in enumerate(rows, 2):
        dash.cell(row=i, column=1, value=label).font = BOLD
        c = dash.cell(row=i, column=2, value=formula)
        c.number_format = '#,##0.00'
        dash.cell(row=i, column=3, value=note)

    path = OUT / "churn_save_workbook_SAMPLE.xlsx"
    wb.save(path)
    return path


if __name__ == "__main__":
    print(build())
