# Data Dictionary — Revenue Analytics Studio

## Table: `fct_marketing_funnel`

| Field | Type | Description |
|-------|------|-------------|
| `channel` | VARCHAR | Marketing channel: `paid_search`, `paid_social`, `email_crm`, `organic_seo`, `display`, `referral` |
| `country_code` | CHAR(2) | ISO 3166-1 alpha-2 country code |
| `month` | DATE | First day of the calendar month (cohort grain) |
| `spend_eur` | NUMERIC | Total campaign spend in EUR for this channel/country/month |
| `impressions` | BIGINT | Total ad impressions served |
| `clicks` | BIGINT | Total clicks on ads |
| `avg_ctr` | FLOAT | Average click-through rate across campaigns |
| `avg_cpc` | FLOAT | Average cost per click in EUR |
| `leads` | INT | Merchant sign-ups attributed to this channel/country/month |
| `activated_merchants` | INT | Leads that completed activation (KYC + first device pairing) |
| `transacting_merchants` | INT | Activated merchants that processed ≥1 transaction |
| `avg_days_to_activate` | FLOAT | Mean days between sign-up and activation |
| `transactions` | INT | Total payment transactions processed |
| `gmv_eur` | NUMERIC | Gross Merchandise Value in EUR |
| `revenue_eur` | NUMERIC | Platform revenue (transaction fees) in EUR |
| `avg_basket_size_eur` | FLOAT | Mean transaction value in EUR |
| `avg_take_rate_pct` | FLOAT | Mean fee as % of GMV |
| **`cost_per_lead`** | NUMERIC | `spend_eur / leads` — primary acquisition efficiency KPI |
| **`cost_per_activation`** | NUMERIC | `spend_eur / activated_merchants` |
| **`lead_to_activation_rate`** | FLOAT | `activated_merchants / leads` — funnel conversion |
| **`activation_to_txn_rate`** | FLOAT | `transacting_merchants / activated_merchants` |
| **`roas`** | FLOAT | `revenue_eur / spend_eur` — return on ad spend |
| **`gmv_roas`** | FLOAT | `gmv_eur / spend_eur` — GMV-level ROAS |

---

## Table: `fct_channel_attribution`

| Field | Type | Description |
|-------|------|-------------|
| `channel` | VARCHAR | Marketing channel (grain — one row per channel) |
| `total_spend_eur` | NUMERIC | Cumulative spend across all months |
| `total_gmv_eur` | NUMERIC | Total GMV driven by this channel |
| `total_revenue_eur` | NUMERIC | Total platform revenue |
| `roas` | FLOAT | Portfolio-level ROAS for this channel |
| `composite_efficiency_rank` | FLOAT | Average of ROAS rank, CPL rank, activation rate rank, speed rank. **Lower = better** |
| `spend_share` | FLOAT | This channel's % of total portfolio spend |
| `revenue_share` | FLOAT | This channel's % of total portfolio revenue |

---

## Table: `fct_crm_engagement`

| Field | Type | Description |
|-------|------|-------------|
| `email_open_rate` | FLOAT | `emails_opened / emails_sent` |
| `email_click_rate` | FLOAT | `emails_clicked / emails_sent` |
| `email_ctor` | FLOAT | Click-to-open rate: `emails_clicked / emails_opened` |
| `unique_open_rate` | FLOAT | Unique opens / unique recipients (deduped by lead_id) |
| `push_open_rate` | FLOAT | `push_opened / push_sent` |
| `sms_ctr` | FLOAT | `sms_clicked / sms_sent` |
| `segment` | VARCHAR | CRM lifecycle segment: `new_lead`, `onboarding`, `inactive_90d`, `high_value`, `churned` |

---

## Business Logic Notes

### Activation definition
A lead is `activated` when they complete identity verification (KYC) and pair their first payment device. This is tracked via `activation_date` in the leads table.

### Attribution model
All tables use **last-touch attribution**: the lead's originating channel (from their sign-up referral) receives full credit for all downstream activations and revenue.

### Take rate
Calculated as `fee_eur / gmv_eur`. Normal range: 1.3%–2.5%. Values outside this range may indicate test transactions or special merchant agreements.

### ROAS vs GMV ROAS
- `roas` = platform revenue (fees) / spend — measures direct monetisation efficiency
- `gmv_roas` = gross transaction volume / spend — measures market volume driven

### CRM segments
| Segment | Definition |
|---------|-----------|
| `new_lead` | Sign-up within last 30 days, not yet activated |
| `onboarding` | Activated within last 30 days, < 5 transactions |
| `inactive_90d` | No transaction in 90+ days |
| `high_value` | Top 10% by GMV in trailing 90 days |
| `churned` | No transaction in 180+ days |
