-- =============================================================================
-- stg_leads.sql
-- Staging model: cleanse and type-cast the leads / sign-ups table
-- =============================================================================
-- Source: raw.leads  (CRM + web tracking)
-- Grain: one row per lead (potential merchant)
-- =============================================================================

WITH source AS (
    SELECT * FROM {{ source('raw', 'leads') }}
),

renamed AS (
    SELECT
        lead_id,
        campaign_id,
        LOWER(channel)                                      AS channel,
        UPPER(country)                                      AS country_code,
        LOWER(industry)                                     AS industry,
        LOWER(device)                                       AS device,
        CAST(lead_date AS DATE)                             AS lead_date,
        CAST(activated AS BOOLEAN)                          AS is_activated,
        CAST(activation_date AS DATE)                       AS activation_date,
        CAST(first_txn_date  AS DATE)                       AS first_txn_date,
        CAST(days_to_activate AS INT)                       AS days_to_activate,

        -- Funnel stage classification
        CASE
            WHEN first_txn_date IS NOT NULL THEN 'transacting'
            WHEN activation_date IS NOT NULL THEN 'activated'
            ELSE 'lead_only'
        END                                                 AS funnel_stage,

        -- Cohort month (for retention / cohort analysis)
        DATE_TRUNC('month', CAST(lead_date AS DATE))        AS lead_cohort_month,

        -- Time-to-activation buckets
        CASE
            WHEN days_to_activate <= 1  THEN 'same_day'
            WHEN days_to_activate <= 7  THEN 'within_week'
            WHEN days_to_activate <= 30 THEN 'within_month'
            WHEN days_to_activate IS NOT NULL THEN 'over_30_days'
            ELSE 'not_activated'
        END                                                 AS activation_speed,

        CURRENT_TIMESTAMP                                   AS _loaded_at

    FROM source
    WHERE lead_id IS NOT NULL
      AND lead_date IS NOT NULL
)

SELECT * FROM renamed
