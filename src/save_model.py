"""Every formula that decides a P68 headline, defined once (SAMPLE).

SutlejStream Media is fictional. Money is PKR. A case is one
cancellation request / save-desk intervention. The 90-day window
after the request date is fully observed for every clean case.
"""
from datetime import date

COMPANY = "SutlejStream Media"
SEED = 68
HANDLING_COST_PKR = 350.0          # agent handling, per clean case
DISCOUNT_RATE = 0.30               # 30% off for 3 months
PAUSE_MONTHS = 2                   # 2 months paused at PKR 0
WINDOW_DAYS = 90

PLANS = {                          # list monthly price, PKR
    "Basic": 499.0,
    "Standard": 899.0,
    "Premium": 1499.0,
    "Family": 1999.0,
}
# Downgrade target plan (Basic has no downgrade path).
DOWNGRADE_TO = {"Standard": "Basic", "Premium": "Standard",
                "Family": "Premium"}
OFFERS = ["discount_30_3mo", "pause_2mo", "downgrade",
          "no_offer_control"]
OFFER_LABELS = {
    "discount_30_3mo": "Discount 30% x 3 months",
    "pause_2mo": "Pause 2 months",
    "downgrade": "Downgrade plan",
    "no_offer_control": "No offer (control)",
}
CHANNELS = ["phone", "chat", "email", "web_cancel_flow"]
REASONS = ["price", "low_usage", "content", "competitor",
           "moving", "technical", "duplicate_account", "other"]


def risk_band(score):
    """Low < 40, Medium 40-69, High >= 70."""
    if score < 40:
        return "Low"
    if score < 70:
        return "Medium"
    return "High"


def tenure_band(months):
    if months < 3:
        return "0-2 mo"
    if months < 12:
        return "3-11 mo"
    if months < 24:
        return "12-23 mo"
    return "24+ mo"


def effective_price(offer, plan, price):
    """Monthly price actually billed in month 1 after a save."""
    if offer == "discount_30_3mo":
        return round(price * (1 - DISCOUNT_RATE), 2)
    if offer == "pause_2mo":
        return 0.0
    if offer == "downgrade":
        return PLANS[DOWNGRADE_TO[plan]]
    return price


def survived_days(request, repeat_churn):
    """Days from request to repeat churn; None if no repeat churn."""
    if repeat_churn is None:
        return None
    return (repeat_churn - request).days


def retained_at(days, horizon):
    """Still subscribed at `horizon` days after the save.

    `days` is days to repeat churn, or None if none observed in the
    fully-observed 90-day window. Churning exactly on the horizon
    day counts as NOT retained at that horizon.
    """
    return days is None or days > horizon


def case_economics(offer, plan, price, saved, days):
    """90-day economics for one case. `days` = days to repeat churn
    (None = still subscribed at day 90). Returns a dict.

    Revenue is pro-rata by days/30, capped at 3 months. Gross value
    is list price over the survived period; the concession is the
    gap between gross and revenue actually collected, so
    gross = collected + concession exactly. Net retained value is
    collected revenue minus handling cost (concession is already
    inside collected revenue and is never subtracted twice).
    """
    if not saved:
        months = 0.0
        gross = collected = 0.0
        mrr90 = 0.0
        gross_mrr90 = 0.0
    else:
        capped = WINDOW_DAYS if days is None else min(days, WINDOW_DAYS)
        months = capped / 30.0
        gross = price * months
        if offer == "discount_30_3mo":
            collected = price * (1 - DISCOUNT_RATE) * months
        elif offer == "pause_2mo":
            collected = price * max(0.0, capped - PAUSE_MONTHS * 30) / 30.0
        elif offer == "downgrade":
            collected = PLANS[DOWNGRADE_TO[plan]] * months
        else:
            collected = gross
        still = retained_at(days, WINDOW_DAYS)
        if still:
            mrr90 = price if offer == "pause_2mo" else \
                effective_price(offer, plan, price)
            gross_mrr90 = price
        else:
            mrr90 = gross_mrr90 = 0.0
    concession = gross - collected
    return {
        "survived_months_90d": months,
        "gross_retained_value_90d_pkr": round(gross, 2),
        "retained_revenue_90d_pkr": round(collected, 2),
        "offer_concession_cost_pkr": round(concession, 2),
        "handling_cost_pkr": HANDLING_COST_PKR,
        "net_retained_value_90d_pkr": round(collected - HANDLING_COST_PKR, 2),
        "retained_mrr_day90_pkr": round(mrr90, 2),
        "gross_retained_mrr_day90_pkr": round(gross_mrr90, 2),
    }


def rate(numerator, denominator):
    """Percentage rate; None on a zero denominator (never faked)."""
    if not denominator:
        return None
    return 100.0 * numerator / denominator


def per_save(total_cost, saves):
    if not saves:
        return None
    return total_cost / saves


def standardised_rate(band_rates, band_weights):
    """Direct standardisation: sum of weight x band rate.

    band_rates / band_weights are dicts keyed by risk band; weights
    must sum to 1. Returns None if any needed band rate is None.
    """
    total = 0.0
    for band, w in band_weights.items():
        r = band_rates.get(band)
        if r is None:
            return None
        total += w * r
    return total
