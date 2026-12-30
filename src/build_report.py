"""PDF report for P68 (SAMPLE, reportlab)."""
import json
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"


def _table(data, widths=None):
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F766E")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#F1F5F9")]),
    ]))
    return t


def build():
    s = json.loads((OUT / "churn_save_summary_SAMPLE.json").read_text())
    t, o = s["total"], s["by_offer"]
    styles = getSampleStyleSheet()
    h1, h2, body = styles["Title"], styles["Heading2"], styles["BodyText"]
    story = [
        Paragraph("Churn-Save Intervention Analytics Pack", h1),
        Paragraph("SutlejStream Media — SAMPLE delivery on synthetic "
                  "data (fictional company, seed 68). Never real "
                  "client work.", body),
        Spacer(1, 4 * mm),
        Paragraph(
            f"{s['clean_rows']:,} clean save-desk cases "
            f"({s['period_start']} to {s['period_end']}, 90-day "
            f"follow-up complete) after quarantining "
            f"{s['quarantine_rows']} defective rows of "
            f"{s['raw_rows']:,} raw. Overall save rate "
            f"{t['save_rate_pct']:.2f}% ({int(t['saves']):,} saves); "
            f"net retained value over 90 days PKR "
            f"{t['net_retained_value_90d_pkr']:,.0f}; retained MRR "
            f"at day 90 PKR {t['retained_mrr_day90_pkr']:,.0f}.", body),
        Spacer(1, 3 * mm),
        Paragraph("Selection bias warning", h2),
        Paragraph(
            "Offers were NOT assigned at random: high-risk and "
            "high-value customers were steered to discounts, "
            "low-usage customers to pause, and the no-offer control "
            "skews low-risk. Raw save rates are therefore not "
            "comparable. This report compares offers within risk "
            "bands and standardises every offer to the same risk "
            "mix. Even then, unobserved differences (agent judgement, "
            "customer intent) can bias the comparison — the honest "
            "fix is a randomised holdout, which this pack recommends "
            "and the assignment logging in recommendation 5 enables.",
            body),
        Spacer(1, 3 * mm),
        Paragraph("Offers compared (raw vs risk-standardised)", h2),
    ]
    std = pd.read_csv(OUT / "standardised_comparison_SAMPLE.csv")
    data = [["Offer", "Cases", "Raw save %", "Standardised %",
             "vs control (pp)", "Adj. net/case PKR"]]
    for r in std.itertuples():
        data.append([r.offer_label, f"{int(r.cases):,}",
                     f"{r.raw_save_rate_pct:.2f}",
                     f"{r.risk_standardised_save_rate_pct:.2f}",
                     f"{r.adjusted_save_rate_vs_control_pp:+.2f}",
                     f"{r.risk_standardised_net_per_case_pkr:,.0f}"])
    story += [_table(data), Spacer(1, 3 * mm),
              Paragraph("Save economics by offer (90 days)", h2)]
    offer = pd.read_csv(OUT / "save_by_offer_SAMPLE.csv")
    data = [["Offer", "Saves", "Collected PKR", "Concession PKR",
             "Cost/save PKR", "Net PKR", "MRR day90 PKR"]]
    for r in offer.itertuples():
        data.append([r.offer_label, f"{int(r.saves):,}",
                     f"{r.retained_revenue_90d_pkr:,.0f}",
                     f"{r.offer_concession_cost_pkr:,.0f}",
                     f"{r.offer_cost_per_save_pkr:,.0f}",
                     f"{r.net_retained_value_90d_pkr:,.0f}",
                     f"{r.retained_mrr_day90_pkr:,.0f}"])
    story += [_table(data), Spacer(1, 3 * mm),
              Paragraph("Post-save survival", h2)]
    surv = pd.read_csv(OUT / "survival_by_offer_SAMPLE.csv")
    data = [["Offer", "Saves", "30d %", "60d %", "90d %",
             "Repeat churn %"]]
    for r in surv.itertuples():
        data.append([r.offer_label, f"{int(r.saves):,}",
                     f"{r.survival_30d_of_saves_pct:.2f}",
                     f"{r.survival_60d_of_saves_pct:.2f}",
                     f"{r.survival_90d_of_saves_pct:.2f}",
                     f"{r.repeat_churn_rate_of_saves_pct:.2f}"])
    story += [_table(data), Spacer(1, 4 * mm)]
    for img in ("save_rate_raw_vs_standardised_SAMPLE.png",
                "post_save_survival_SAMPLE.png",
                "retained_value_vs_cost_SAMPLE.png",
                "save_rate_by_risk_band_SAMPLE.png"):
        story += [Image(str(OUT / img), width=170 * mm,
                        height=83 * mm), Spacer(1, 3 * mm)]
    story += [Paragraph("Recommendations", h2)]
    recs = pd.read_csv(OUT / "recommendations_SAMPLE.csv").fillna("")
    for r in recs.itertuples():
        story.append(Paragraph(
            f"<b>{int(r.rank)}.</b> {r.recommendation} "
            f"Basis: {r.basis}. Assumption: {r.assumption}.", body))
        story.append(Spacer(1, 2 * mm))
    story += [
        Paragraph("Definitions and limits", h2),
        Paragraph(
            "Save = customer stays at the intervention. Retained "
            "revenue is collected over 90 days, pro-rata by days "
            "survived (pause months collect PKR 0; discount collects "
            "70% of list; downgrade collects the lower plan price). "
            "Concession = list value over the survived period minus "
            "collected revenue. Net retained value = collected "
            "revenue minus PKR 350 handling per case; the concession "
            "is already inside collected revenue and is never "
            "subtracted twice. Survival is of saves; churn exactly "
            "on day 30/60/90 counts as not retained at that horizon. "
            "Limits: SAMPLE data with planted assignment bias and "
            "offer effects, 90-day horizon only (discount expiry "
            "churn after day 90 is not observed), no win-back, no "
            "cost of capital, standardisation adjusts only for "
            "observed risk band. Verification: "
            f"{s['verification_checks']} independent checks "
            "(dict-loop, SQL, hand-computed variants).", body),
    ]
    path = OUT / "churn_save_report_SAMPLE.pdf"
    SimpleDocTemplate(str(path), pagesize=A4,
                      title="P68 Churn-Save Intervention Analytics "
                            "(SAMPLE)").build(story)
    return path


if __name__ == "__main__":
    print(build())
