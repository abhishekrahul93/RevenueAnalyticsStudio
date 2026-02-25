-- =============================================================================
-- fct_marketing_funnel.sql
-- Mart: Full-funnel performance by channel, country, and month
-- =============================================================================
-- This is the PRIMARY dashboard table used by Marketing stakeholders.
-- It aggregates from Impressions → Clicks → Leads → Activations → Revenue.
-- =============================================================================

WITH campaigns AS (
    SELECT
        campaign_id,
        channel,
        country_code,
        DATE_TRUNC('month', campaign_start_date)  AS campaign_month,
        spend_eur,
        impressions,
        clicks,
        click_through_rate,
        cost_per_click
    FROM {{ ref('stg_campaigns') }}
),

campaign_agg AS (
    SELECT
        channel,
        country_code,
        campaign_month,
        SUM(spend_eur)     AS total_spend_eur,
        SUM(impressions)   AS total_impressions,
        SUM(clicks)        AS total_clicks,
        AVG(click_through_rate) AS avg_ctr,
        AVG(cost_per_click)     AS avg_cpc
    FROM campaigns
    GROUP BY 1, 2, 3
),

leads AS (
    SELECT
        channel,
        country_code,
        lead_cohort_month                         AS month,
        COUNT(*)                                  AS total_leads,
        SUM(CASE WHEN is_activated THEN 1 ELSE 0 END) AS activated_leads,
        SUM(CASE WHEN funnel_stage = 'transacting' THEN 1 ELSE 0 END) AS transacting_leads,
        AVG(days_to_activate)                     AS avg_days_to_activate
    FROM {{ ref('stg_leads') }}
    GROUP BY 1, 2, 3
),

revenue AS (
    SELECT
        t.channel,
        t.country_code,
        t.transaction_month                       AS month,
        COUNT(DISTINCT t.lead_id)                 AS active_merchants,
        COUNT(t.transaction_id)                   AS total_transactions,
        SUM(t.gmv_eur)                            AS total_gmv_eur,
        SUM(t.fee_eur)                            AS total_revenue_eur,
        AVG(t.gmv_eur)                            AS avg_basket_size_eur,
        AVG(t.take_rate_pct)                      AS avg_take_rate_pct
    FROM {{ ref('stg_transactions') }} t
    GROUP BY 1, 2, 3
),

joined AS (
    SELECT
        COALESCE(c.channel,  l.channel,  r.channel)         AS channel,
        COALESCE(c.country_code, l.country_code, r.country_code) AS country_code,
        COALESCE(c.campaign_month, l.month, r.month)        AS month,

        -- Spend & reach
        COALESCE(c.total_spend_eur, 0)                      AS spend_eur,
        COALESCE(c.total_impressions, 0)                    AS impressions,
        COALESCE(c.total_clicks, 0)                         AS clicks,
        c.avg_ctr,
        c.avg_cpc,

        -- Lead funnel
        COALESCE(l.total_leads, 0)                          AS leads,
        COALESCE(l.activated_leads, 0)                      AS activated_merchants,
        COALESCE(l.transacting_leads, 0)                    AS transacting_merchants,
        l.avg_days_to_activate,

        -- Revenue
        COALESCE(r.total_transactions, 0)                   AS transactions,
        COALESCE(r.total_gmv_eur, 0)                        AS gmv_eur,
        COALESCE(r.total_revenue_eur, 0)                    AS revenue_eur,
        r.avg_basket_size_eur,
        r.avg_take_rate_pct

    FROM campaign_agg    c
    FULL OUTER JOIN leads     l ON c.channel = l.channel
                               AND c.country_code = l.country_code
                               AND c.campaign_month = l.month
    FULL OUTER JOIN revenue   r ON COALESCE(c.channel, l.channel) = r.channel
                               AND COALESCE(c.country_code, l.country_code) = r.country_code
                               AND COALESCE(c.campaign_month, l.month) = r.month
),

with_kpis AS (
    SELECT
        *,

        -- Cost efficiency
        CASE WHEN leads > 0
            THEN ROUND(spend_eur / leads, 2)
            ELSE NULL
        END                                                 AS cost_per_lead,

        CASE WHEN activated_merchants > 0
            THEN ROUND(spend_eur / activated_merchants, 2)
            ELSE NULL
        END                                                 AS cost_per_activation,

        -- Conversion rates
        CASE WHEN leads > 0
            THEN ROUND(CAST(activated_merchants AS FLOAT) / leads, 4)
            ELSE NULL
        END                                                 AS lead_to_activation_rate,

        CASE WHEN activated_merchants > 0
            THEN ROUND(CAST(transacting_merchants AS FLOAT) / activated_merchants, 4)
            ELSE NULL
        END                                                 AS activation_to_txn_rate,

        -- ROAS
        CASE WHEN spend_eur > 0
            THEN ROUND(revenue_eur / spend_eur, 4)
            ELSE NULL
        END                                                 AS roas,

        -- GMV ROAS
        CASE WHEN spend_eur > 0
            THEN ROUND(gmv_eur / spend_eur, 4)
            ELSE NULL
        END                                                 AS gmv_roas

    FROM joined
)

SELECT * FROM with_kpis
ORDER BY month, channel, country_code
