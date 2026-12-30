"""Charts for P68 (SAMPLE). Every chart is labelled SAMPLE."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
TEAL, AMBER, GREY, RED = "#0F766E", "#D97706", "#64748B", "#B91C1C"
COLORS = [TEAL, AMBER, "#2563EB", GREY]


def _save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=150)
    plt.close(fig)
    return name


def build():
    s = json.loads((OUT / "churn_save_summary_SAMPLE.json").read_text())
    made = []
    std = pd.read_csv(OUT / "standardised_comparison_SAMPLE.csv")
    labels = [l.replace(" (", "\n(") for l in std["offer_label"]]
    fig, ax = plt.subplots(figsize=(9, 4.4))
    x = range(len(std))
    ax.bar([i - 0.2 for i in x], std["raw_save_rate_pct"], 0.4,
           label="Raw save rate % (not comparable)", color=GREY)
    ax.bar([i + 0.2 for i in x],
           std["risk_standardised_save_rate_pct"], 0.4,
           label="Risk-standardised save rate %", color=TEAL)
    for i, r in enumerate(std.itertuples()):
        ax.annotate(f"{r.risk_standardised_save_rate_pct:.1f}%",
                    (i + 0.2, r.risk_standardised_save_rate_pct),
                    ha="center", va="bottom", fontsize=9)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("Save rate %")
    ax.set_title("Raw vs risk-standardised save rate by offer — SAMPLE\n"
                 "SutlejStream Media (fictional); offers not random")
    ax.legend(fontsize=8)
    made.append(_save(fig, "save_rate_raw_vs_standardised_SAMPLE.png"))

    surv = pd.read_csv(OUT / "survival_by_offer_SAMPLE.csv")
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    for i, r in enumerate(surv.itertuples()):
        ax.plot([0, 30, 60, 90],
                [100, r.survival_30d_of_saves_pct,
                 r.survival_60d_of_saves_pct,
                 r.survival_90d_of_saves_pct],
                marker="o", linewidth=2, color=COLORS[i],
                label=r.offer_label)
    ax.set_xlabel("Days after save")
    ax.set_ylabel("% of saves still subscribed")
    ax.set_xticks([0, 30, 60, 90])
    ax.set_title("Post-save survival at 30/60/90 days — SAMPLE")
    ax.legend(fontsize=8)
    made.append(_save(fig, "post_save_survival_SAMPLE.png"))

    offer = pd.read_csv(OUT / "save_by_offer_SAMPLE.csv")
    fig, ax = plt.subplots(figsize=(9, 4.4))
    x = range(len(offer))
    ax.bar([i - 0.2 for i in x],
           offer["retained_revenue_90d_pkr"] / 1e6, 0.4,
           label="Retained revenue 90d (collected)", color=TEAL)
    ax.bar([i + 0.2 for i in x],
           offer["total_offer_cost_pkr"] / 1e6, 0.4,
           label="Offer cost (concession + handling)", color=RED)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("PKR million (90-day window)")
    ax.set_title("Retained revenue vs offer cost by offer — SAMPLE\n"
                 f"net retained value PKR "
                 f"{s['total']['net_retained_value_90d_pkr']:,.0f} "
                 "(collected − handling;\nconcession already inside "
                 "collected revenue)")
    ax.legend(fontsize=8)
    made.append(_save(fig, "retained_value_vs_cost_SAMPLE.png"))

    band = pd.read_csv(OUT / "save_by_risk_band_offer_SAMPLE.csv")
    fig, ax = plt.subplots(figsize=(9, 4.4))
    bands = ["Low", "Medium", "High"]
    width = 0.19
    for i, offer_type in enumerate(
            ["discount_30_3mo", "pause_2mo", "downgrade",
             "no_offer_control"]):
        sub = band[band["offer_type"] == offer_type].set_index("risk_band")
        vals = [sub.loc[b, "save_rate_pct"] for b in bands]
        label = sub["offer_type"].iloc[0]
        from save_model import OFFER_LABELS
        ax.bar([j + (i - 1.5) * width for j in range(3)], vals, width,
               label=OFFER_LABELS[offer_type], color=COLORS[i])
    ax.set_xticks(range(3))
    ax.set_xticklabels([f"{b} risk" for b in bands])
    ax.set_ylabel("Save rate % within band")
    ax.set_title("Save rate by risk band x offer (stratified) — SAMPLE")
    ax.legend(fontsize=8)
    made.append(_save(fig, "save_rate_by_risk_band_SAMPLE.png"))
    return made


if __name__ == "__main__":
    print(build())
