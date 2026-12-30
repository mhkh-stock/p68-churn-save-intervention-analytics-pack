-- P68 SAMPLE schema (SQLite). SutlejStream Media is fictional.
CREATE TABLE save_cases (
  case_id TEXT PRIMARY KEY,
  customer_id TEXT,
  request_date TEXT,
  request_month TEXT,
  channel TEXT,
  plan TEXT,
  monthly_price_pkr REAL,
  tenure_months INTEGER,
  tenure_band TEXT,
  cancel_reason TEXT,
  risk_score INTEGER,
  risk_band TEXT,
  offer_type TEXT,
  saved_flag INTEGER,
  repeat_churn_date TEXT,
  days_to_repeat_churn INTEGER,
  retained_30d_flag INTEGER,
  retained_60d_flag INTEGER,
  retained_90d_flag INTEGER,
  repeat_churn_90d_flag INTEGER,
  gross_retained_value_90d_pkr REAL,
  retained_revenue_90d_pkr REAL,
  offer_concession_cost_pkr REAL,
  handling_cost_pkr REAL,
  net_retained_value_90d_pkr REAL,
  retained_mrr_day90_pkr REAL,
  gross_retained_mrr_day90_pkr REAL
);
CREATE TABLE quarantine (
  case_id TEXT, customer_id TEXT, request_date TEXT, channel TEXT,
  plan TEXT, monthly_price_pkr TEXT, tenure_months TEXT,
  cancel_reason TEXT, risk_score TEXT, offer_type TEXT,
  saved_flag TEXT, repeat_churn_date TEXT, quarantine_reason TEXT
);
