-- P68 headline recomputation: total + by offer (SAMPLE).
-- Query 1: overall totals. Query 2: by offer.
SELECT
  COUNT(*) AS cases,
  SUM(saved_flag) AS saves,
  100.0 * SUM(saved_flag) / COUNT(*) AS save_rate_pct,
  SUM(monthly_price_pkr) AS at_risk_mrr_pkr,
  SUM(gross_retained_value_90d_pkr) AS gross_retained_value_90d_pkr,
  SUM(retained_revenue_90d_pkr) AS retained_revenue_90d_pkr,
  SUM(offer_concession_cost_pkr) AS offer_concession_cost_pkr,
  SUM(handling_cost_pkr) AS handling_cost_pkr,
  SUM(offer_concession_cost_pkr + handling_cost_pkr)
    AS total_offer_cost_pkr,
  SUM(net_retained_value_90d_pkr) AS net_retained_value_90d_pkr,
  SUM(net_retained_value_90d_pkr) / COUNT(*)
    AS net_retained_value_per_case_pkr,
  SUM(offer_concession_cost_pkr + handling_cost_pkr)
    / NULLIF(SUM(saved_flag), 0) AS offer_cost_per_save_pkr,
  SUM(offer_concession_cost_pkr) / NULLIF(SUM(saved_flag), 0)
    AS concession_per_save_pkr,
  SUM(retained_mrr_day90_pkr) AS retained_mrr_day90_pkr,
  SUM(gross_retained_mrr_day90_pkr) AS gross_retained_mrr_day90_pkr,
  SUM(repeat_churn_90d_flag) AS repeat_churn_90d,
  100.0 * SUM(repeat_churn_90d_flag) / NULLIF(SUM(saved_flag), 0)
    AS repeat_churn_rate_of_saves_pct,
  SUM(retained_30d_flag) AS retained_30d,
  100.0 * SUM(retained_30d_flag) / NULLIF(SUM(saved_flag), 0)
    AS survival_30d_of_saves_pct,
  100.0 * SUM(retained_30d_flag) / COUNT(*)
    AS retained_30d_of_cases_pct,
  SUM(retained_60d_flag) AS retained_60d,
  100.0 * SUM(retained_60d_flag) / NULLIF(SUM(saved_flag), 0)
    AS survival_60d_of_saves_pct,
  100.0 * SUM(retained_60d_flag) / COUNT(*)
    AS retained_60d_of_cases_pct,
  SUM(retained_90d_flag) AS retained_90d,
  100.0 * SUM(retained_90d_flag) / NULLIF(SUM(saved_flag), 0)
    AS survival_90d_of_saves_pct,
  100.0 * SUM(retained_90d_flag) / COUNT(*)
    AS retained_90d_of_cases_pct
FROM save_cases;
SELECT offer_type,
  COUNT(*) AS cases,
  SUM(saved_flag) AS saves,
  100.0 * SUM(saved_flag) / COUNT(*) AS save_rate_pct,
  SUM(monthly_price_pkr) AS at_risk_mrr_pkr,
  SUM(gross_retained_value_90d_pkr) AS gross_retained_value_90d_pkr,
  SUM(retained_revenue_90d_pkr) AS retained_revenue_90d_pkr,
  SUM(offer_concession_cost_pkr) AS offer_concession_cost_pkr,
  SUM(handling_cost_pkr) AS handling_cost_pkr,
  SUM(offer_concession_cost_pkr + handling_cost_pkr)
    AS total_offer_cost_pkr,
  SUM(net_retained_value_90d_pkr) AS net_retained_value_90d_pkr,
  SUM(net_retained_value_90d_pkr) / COUNT(*)
    AS net_retained_value_per_case_pkr,
  SUM(offer_concession_cost_pkr + handling_cost_pkr)
    / NULLIF(SUM(saved_flag), 0) AS offer_cost_per_save_pkr,
  SUM(offer_concession_cost_pkr) / NULLIF(SUM(saved_flag), 0)
    AS concession_per_save_pkr,
  SUM(retained_mrr_day90_pkr) AS retained_mrr_day90_pkr,
  SUM(gross_retained_mrr_day90_pkr) AS gross_retained_mrr_day90_pkr,
  SUM(repeat_churn_90d_flag) AS repeat_churn_90d,
  100.0 * SUM(repeat_churn_90d_flag) / NULLIF(SUM(saved_flag), 0)
    AS repeat_churn_rate_of_saves_pct,
  SUM(retained_30d_flag) AS retained_30d,
  100.0 * SUM(retained_30d_flag) / NULLIF(SUM(saved_flag), 0)
    AS survival_30d_of_saves_pct,
  100.0 * SUM(retained_30d_flag) / COUNT(*)
    AS retained_30d_of_cases_pct,
  SUM(retained_60d_flag) AS retained_60d,
  100.0 * SUM(retained_60d_flag) / NULLIF(SUM(saved_flag), 0)
    AS survival_60d_of_saves_pct,
  100.0 * SUM(retained_60d_flag) / COUNT(*)
    AS retained_60d_of_cases_pct,
  SUM(retained_90d_flag) AS retained_90d,
  100.0 * SUM(retained_90d_flag) / NULLIF(SUM(saved_flag), 0)
    AS survival_90d_of_saves_pct,
  100.0 * SUM(retained_90d_flag) / COUNT(*)
    AS retained_90d_of_cases_pct
FROM save_cases
GROUP BY offer_type
ORDER BY CASE offer_type
  WHEN 'discount_30_3mo' THEN 1 WHEN 'pause_2mo' THEN 2
  WHEN 'downgrade' THEN 3 ELSE 4 END;
