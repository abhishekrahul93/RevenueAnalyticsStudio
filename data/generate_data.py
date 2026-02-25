"""
Revenue Analytics Studio — Synthetic Data Generator
====================================================
Simulates a realistic B2SMB marketing funnel for a payments company.
Generates: campaigns, leads, activations, transactions, and CRM events.

Usage:
    python generate_data.py
    python generate_data.py --rows 10000 --seed 99
"""

import argparse
import random
import csv
import os
from datetime import datetime, timedelta

import pandas as pd
import numpy as np

# ── reproducibility ──────────────────────────────────────────────────────────
random.seed(42)
np.random.seed(42)

# ── constants ─────────────────────────────────────────────────────────────────
CHANNELS = {
    "paid_search":   {"cpc": 2.80, "ctr": 0.045, "cvr_lead": 0.12, "cvr_act": 0.38},
    "paid_social":   {"cpc": 1.60, "ctr": 0.021, "cvr_lead": 0.07, "cvr_act": 0.29},
    "email_crm":     {"cpc": 0.20, "ctr": 0.095, "cvr_lead": 0.18, "cvr_act": 0.52},
    "organic_seo":   {"cpc": 0.00, "ctr": 0.000, "cvr_lead": 0.09, "cvr_act": 0.41},
    "display":       {"cpc": 0.85, "ctr": 0.008, "cvr_lead": 0.03, "cvr_act": 0.21},
    "referral":      {"cpc": 0.50, "ctr": 0.000, "cvr_lead": 0.22, "cvr_act": 0.60},
}

COUNTRIES   = ["DE", "GB", "FR", "IT", "ES", "BR", "US", "PL", "NL", "SE"]
INDUSTRIES  = ["retail", "food_beverage", "beauty", "services", "health", "hospitality"]
CAMPAIGNS   = [
    "spring_growth_2024", "q2_acquisition_push", "smb_reactivation",
    "brand_awareness_de", "black_friday_2024", "new_year_offers",
    "email_nurture_series", "competitor_conquest", "upsell_pos_hardware",
]
DEVICES     = ["mobile", "desktop", "tablet"]

START_DATE  = datetime(2024, 1, 1)
END_DATE    = datetime(2024, 12, 31)
DATE_RANGE  = (END_DATE - START_DATE).days


# ── helpers ───────────────────────────────────────────────────────────────────

def rand_date(start=START_DATE, days=DATE_RANGE):
    return start + timedelta(days=random.randint(0, days))

def weighted_country():
    weights = [30, 20, 12, 10, 8, 6, 5, 3, 3, 3]
    return random.choices(COUNTRIES, weights=weights, k=1)[0]


# ── table generators ──────────────────────────────────────────────────────────

def generate_campaigns(n=len(CAMPAIGNS) * 4):
    rows = []
    for i in range(n):
        channel = random.choice(list(CHANNELS.keys()))
        budget  = round(random.uniform(5_000, 80_000), 2)
        spend   = round(budget * random.uniform(0.72, 1.05), 2)
        start   = rand_date(days=250)
        end     = start + timedelta(days=random.randint(14, 90))
        rows.append({
            "campaign_id":     f"camp_{i+1:04d}",
            "campaign_name":   random.choice(CAMPAIGNS),
            "channel":         channel,
            "country":         weighted_country(),
            "budget_eur":      budget,
            "spend_eur":       spend,
            "start_date":      start.date(),
            "end_date":        end.date(),
            "impressions":     int(spend / CHANNELS[channel]["cpc"] * 100) if CHANNELS[channel]["cpc"] else random.randint(50_000, 500_000),
            "clicks":          int(spend / max(CHANNELS[channel]["cpc"], 0.01)),
            "status":          "completed" if end < END_DATE else "active",
        })
    return pd.DataFrame(rows)


def generate_leads(campaigns_df, n_leads=8_000):
    rows = []
    for i in range(n_leads):
        camp    = campaigns_df.sample(1).iloc[0]
        channel = camp["channel"]
        cvr_l   = CHANNELS[channel]["cvr_lead"]

        lead_date  = rand_date()
        activated  = random.random() < CHANNELS[channel]["cvr_act"]
        act_date   = lead_date + timedelta(days=random.randint(1, 30)) if activated else None
        first_txn  = act_date  + timedelta(days=random.randint(0, 14)) if activated and random.random() < 0.82 else None

        rows.append({
            "lead_id":            f"lead_{i+1:06d}",
            "campaign_id":        camp["campaign_id"],
            "channel":            channel,
            "country":            camp["country"],
            "industry":           random.choice(INDUSTRIES),
            "device":             random.choice(DEVICES),
            "lead_date":          lead_date.date(),
            "activated":          activated,
            "activation_date":    act_date.date() if act_date else None,
            "first_txn_date":     first_txn.date() if first_txn else None,
            "days_to_activate":   (act_date - lead_date).days if act_date else None,
        })
    return pd.DataFrame(rows)


def generate_transactions(leads_df, n_txn=25_000):
    activated = leads_df[leads_df["activated"]].copy()
    rows = []
    for i in range(n_txn):
        lead     = activated.sample(1).iloc[0]
        industry = lead["industry"]
        base_gmv = {"retail": 45, "food_beverage": 22, "beauty": 38,
                    "services": 85, "health": 60, "hospitality": 35}.get(industry, 40)
        gmv = round(abs(np.random.normal(base_gmv, base_gmv * 0.4)), 2)
        txn_date = rand_date()

        rows.append({
            "transaction_id":  f"txn_{i+1:07d}",
            "lead_id":         lead["lead_id"],
            "channel":         lead["channel"],
            "country":         lead["country"],
            "industry":        industry,
            "transaction_date": txn_date.date(),
            "gmv_eur":         gmv,
            "fee_eur":         round(gmv * random.uniform(0.013, 0.025), 4),
            "payment_method":  random.choice(["card", "card", "card", "contactless", "qr"]),
            "device_type":     random.choice(["card_reader", "pos_terminal", "mobile_app"]),
        })
    return pd.DataFrame(rows)


def generate_crm_events(leads_df, n_events=20_000):
    rows = []
    event_types = ["email_sent", "email_opened", "email_clicked",
                   "push_sent", "push_opened", "sms_sent", "sms_clicked"]
    weights     = [30, 18, 8, 15, 9, 12, 8]

    for i in range(n_events):
        lead      = leads_df.sample(1).iloc[0]
        event     = random.choices(event_types, weights=weights, k=1)[0]
        evt_date  = rand_date()
        rows.append({
            "event_id":    f"crm_{i+1:07d}",
            "lead_id":     lead["lead_id"],
            "channel":     lead["channel"],
            "country":     lead["country"],
            "event_type":  event,
            "event_date":  evt_date.date(),
            "campaign_id": f"camp_{random.randint(1, 36):04d}",
            "segment":     random.choice(["new_lead", "inactive_90d", "high_value", "onboarding", "churned"]),
        })
    return pd.DataFrame(rows)


def generate_brand_metrics(months=12):
    """Monthly brand survey / share-of-voice data."""
    rows = []
    for m in range(months):
        dt = START_DATE + timedelta(days=30 * m)
        for country in ["DE", "GB", "FR", "IT", "ES"]:
            rows.append({
                "month":            dt.strftime("%Y-%m"),
                "country":          country,
                "aided_awareness":  round(random.uniform(0.45, 0.72), 3),
                "unaided_awareness":round(random.uniform(0.18, 0.35), 3),
                "consideration":    round(random.uniform(0.20, 0.45), 3),
                "nps_score":        round(random.uniform(30, 65), 1),
                "share_of_voice":   round(random.uniform(0.08, 0.28), 3),
                "sov_paid_search":  round(random.uniform(0.10, 0.35), 3),
            })
    return pd.DataFrame(rows)


# ── main ──────────────────────────────────────────────────────────────────────

def main(output_dir="generated", n_leads=8_000, n_txn=25_000, n_crm=20_000):
    os.makedirs(output_dir, exist_ok=True)
    print("🔄  Generating synthetic Revenue Analytics data …")

    campaigns  = generate_campaigns()
    leads      = generate_leads(campaigns, n_leads)
    txns       = generate_transactions(leads, n_txn)
    crm        = generate_crm_events(leads, n_crm)
    brand      = generate_brand_metrics()

    tables = {
        "campaigns":     campaigns,
        "leads":         leads,
        "transactions":  txns,
        "crm_events":    crm,
        "brand_metrics": brand,
    }

    for name, df in tables.items():
        path = os.path.join(output_dir, f"{name}.csv")
        df.to_csv(path, index=False)
        print(f"  ✅  {name:<18} {len(df):>7,} rows  →  {path}")

    print("\n📊  Summary statistics:")
    print(f"  Total campaign spend : €{campaigns['spend_eur'].sum():>12,.0f}")
    print(f"  Total leads          : {len(leads):>12,}")
    print(f"  Activated merchants  : {leads['activated'].sum():>12,}  ({leads['activated'].mean():.1%})")
    print(f"  Total GMV            : €{txns['gmv_eur'].sum():>12,.0f}")
    print(f"  Total revenue (fees) : €{txns['fee_eur'].sum():>12,.0f}")
    print("\n✨  Done! Import CSVs into DuckDB/Postgres or run dbt models.\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate Revenue Analytics synthetic data")
    parser.add_argument("--output", default="generated", help="Output directory")
    parser.add_argument("--leads",  type=int, default=8_000)
    parser.add_argument("--txn",    type=int, default=25_000)
    parser.add_argument("--crm",    type=int, default=20_000)
    parser.add_argument("--seed",   type=int, default=42)
    args = parser.parse_args()

    random.seed(args.seed)
    np.random.seed(args.seed)
    main(args.output, args.leads, args.txn, args.crm)
