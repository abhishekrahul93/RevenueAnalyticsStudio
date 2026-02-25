# Revenue Analytics Studio 📊

> **Full-funnel marketing & engagement analytics platform** — built to demonstrate end-to-end data analyst capabilities across SQL, Python, dbt, and BI visualisation.

![Dashboard Preview](docs/dashboard_preview.png)

---

## 🎯 Project Overview

This project simulates the analytics stack of a **B2SMB payments company** (think: SumUp, Square, iZettle) and demonstrates how a Revenue Analytics team turns raw marketing, CRM, and transaction data into **actionable commercial insights**.

It covers the complete analytics workflow:

```
Raw Data  →  Staging (SQL/dbt)  →  Marts  →  Dashboard  →  Insights
```

---

## 🗂️ Repository Structure

```
RevenueAnalyticsStudio/
│
├── 📁 data/
│   └── generate_data.py          # Synthetic data generator (Python)
│
├── 📁 sql/
│   ├── staging/
│   │   ├── stg_campaigns.sql     # Normalise campaign data
│   │   ├── stg_leads.sql         # Funnel stage classification
│   │   └── stg_transactions.sql  # Transaction cleaning + take-rate
│   └── marts/
│       ├── fct_marketing_funnel.sql    # 🌟 Core funnel KPI table
│       ├── fct_channel_attribution.sql # Channel ROI & efficiency scoring
│       └── fct_crm_engagement.sql      # CRM open/click/CTOR rates
│
├── 📁 dbt/
│   ├── dbt_project.yml           # Project config, materialization strategy
│   └── models/schema.yml         # Data quality tests & documentation
│
├── 📁 dashboard/
│   └── index.html                # 🌟 Interactive BI dashboard (5 tabs)
│
└── 📁 docs/
    └── data_dictionary.md        # Field definitions & business logic
```

---

## 🚀 Quick Start

### 1. Generate synthetic data

```bash
pip install pandas numpy

# Default: 8,000 leads · 25,000 transactions · 20,000 CRM events
python data/generate_data.py

# Custom scale
python data/generate_data.py --leads 50000 --txn 150000 --crm 80000
```

This outputs 5 CSVs into `data/generated/`:

| File | Description | Grain |
|------|-------------|-------|
| `campaigns.csv` | Marketing campaigns across 6 channels | 1 row / campaign |
| `leads.csv` | Merchant sign-up + activation journey | 1 row / lead |
| `transactions.csv` | Payment transactions with GMV & fees | 1 row / transaction |
| `crm_events.csv` | Email / Push / SMS engagement events | 1 row / event |
| `brand_metrics.csv` | Monthly brand survey & share-of-voice | 1 row / country / month |

### 2. Load into DuckDB (recommended for local dev)

```python
import duckdb, glob

con = duckdb.connect('analytics.duckdb')
for csv in glob.glob('data/generated/*.csv'):
    name = csv.split('/')[-1].replace('.csv','')
    con.execute(f"CREATE TABLE {name} AS SELECT * FROM read_csv_auto('{csv}')")
    print(f"✅ Loaded {name}")
```

### 3. Run dbt models

```bash
cd dbt
pip install dbt-duckdb

dbt run          # Run all models
dbt test         # Data quality checks
dbt docs serve   # Browse lineage + documentation
```

### 4. Open the dashboard

```bash
open dashboard/index.html
# or: python -m http.server 8080 && open http://localhost:8080/dashboard/
```

---

## 📊 Dashboard — 5 Analytical Views

### Tab 1 · Overview
High-level KPIs (GMV, Revenue, Active Merchants, ROAS) with monthly trend and channel mix.

### Tab 2 · Marketing Funnel
Full funnel from **Impressions → Clicks → Leads → Activated → Transacting** with conversion rates at every stage, cohort analysis, and time-to-activation breakdown.

### Tab 3 · Channel Attribution
Last-touch attribution with **ROAS, Cost per Lead, Cost per Activation** per channel. Includes composite efficiency scoring and budget reallocation insights.

### Tab 4 · CRM & Engagement
Email open/click rates, push open rates, SMS CTR — broken down by segment and trended monthly.

### Tab 5 · Brand & Share of Voice
Aided/unaided awareness, NPS, and SOV trends across top-5 markets.

---

## 🗄️ Key SQL Patterns

### Full-funnel aggregation (from `fct_marketing_funnel.sql`)

```sql
-- ROAS calculation with safe division
CASE WHEN spend_eur > 0
    THEN ROUND(revenue_eur / spend_eur, 4)
    ELSE NULL
END AS roas,

-- Lead → Activation conversion rate
ROUND(CAST(activated_merchants AS FLOAT) / NULLIF(leads, 0), 4)
    AS lead_to_activation_rate
```

### Composite efficiency ranking (from `fct_channel_attribution.sql`)

```sql
RANK() OVER (ORDER BY roas DESC)                           AS roas_rank,
RANK() OVER (ORDER BY cost_per_lead ASC)                   AS cpl_rank,
RANK() OVER (ORDER BY lead_to_activation_rate DESC)        AS activation_rank,
RANK() OVER (ORDER BY avg_days_to_activate ASC NULLS LAST) AS speed_rank,

-- Final composite: lower = better overall channel
ROUND((roas_rank + cpl_rank + activation_rank + speed_rank) / 4.0, 2)
    AS composite_efficiency_rank
```

### CRM CTOR (Click-to-Open Rate) in `fct_crm_engagement.sql`

```sql
ROUND(
    CAST(emails_clicked AS FLOAT) / NULLIF(emails_opened, 0), 4
) AS email_ctor
```

---

## 📐 Data Model

```
                    ┌─────────────────┐
                    │  stg_campaigns  │──────────────┐
                    └─────────────────┘              │
                                                     ▼
  ┌─────────────┐   ┌─────────────┐   ┌─────────────────────────┐
  │  stg_leads  │──▶│             │──▶│  fct_marketing_funnel   │
  └─────────────┘   │   (joins)   │   └─────────────────────────┘
                    │             │
  ┌──────────────┐  │             │   ┌─────────────────────────┐
  │ stg_txns     │──▶             │──▶│ fct_channel_attribution │
  └──────────────┘  └─────────────┘   └─────────────────────────┘
  
  ┌──────────────────┐               ┌─────────────────────────┐
  │ stg_crm_events   │──────────────▶│  fct_crm_engagement     │
  └──────────────────┘               └─────────────────────────┘
```

---

## ✅ dbt Tests Implemented

| Test | Model | Validates |
|------|-------|-----------|
| `unique` + `not_null` | All staging | PK integrity |
| `accepted_values` | `stg_campaigns` | Channel enum |
| `expression_is_true` | `stg_transactions` | GMV > 0, take-rate in 0.5–3.5% |
| `unique_combination_of_columns` | `fct_marketing_funnel` | Grain: channel/country/month |
| Source freshness | All raw tables | Data pipeline SLA monitoring |

---

## 🛠️ Tech Stack

| Layer | Tool |
|-------|------|
| Data Generation | Python (pandas, numpy) |
| Transformation | SQL (dbt-compatible, tested on DuckDB & BigQuery) |
| Orchestration | dbt |
| Version Control | Git |
| Visualisation | HTML5 + Chart.js (Tableau-ready data model) |

---

## 💡 Business Questions Answered

- **Which channel delivers the best ROAS?** → Channel Attribution tab
- **Where in the funnel are we losing merchants?** → Funnel tab
- **How fast are new leads activating?** → Time-to-Activation analysis
- **Which CRM segment responds best to email?** → CRM tab / segment chart
- **Is brand investment driving organic acquisition uplift?** → Brand tab
- **Which country should get more paid budget?** → Funnel + Overview by country

---

## 👤 Author

**Abhishek Rahul**  
Data Analyst · Revenue Analytics · Berlin  
[github.com/abhishekrahul93](https://github.com/abhishekrahul93)

---

*Built to demonstrate full-stack analytical thinking: from raw data modelling to stakeholder-facing dashboards.*
