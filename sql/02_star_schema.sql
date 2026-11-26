-- 02_star_schema.sql : star schema for analytics and Power BI.

CREATE OR REPLACE TABLE dim_product AS
SELECT product_key, product_code, product_name, category,
       avg_order_value, cogs_pct, return_rate, shipping_cost_per_order, planned_monthly_budget
FROM stg_products;

CREATE OR REPLACE TABLE dim_channel AS
SELECT channel_key, channel_name, channel_type, base_cpm, base_ctr FROM stg_channels;

CREATE OR REPLACE TABLE dim_campaign AS
SELECT c.campaign_key, c.campaign_id, c.campaign_name, c.product_key, c.channel_key,
       c.campaign_type, c.objective, c.base_daily_budget, CAST(c.start_date AS DATE) AS start_date
FROM stg_campaigns c;

CREATE OR REPLACE TABLE dim_date AS
WITH d AS (
  SELECT CAST(range AS DATE) AS date
  FROM range((SELECT MIN(date) FROM stg_campaign_daily),
             -- extend six months past the data so forecast months join to the calendar
             CAST(date_trunc('month', (SELECT MAX(date) FROM stg_campaign_daily)) AS DATE) + INTERVAL 7 MONTH,
             INTERVAL 1 DAY)
)
SELECT CAST(strftime(date, '%Y%m%d') AS INTEGER) AS date_key,
       date,
       year(date)                         AS year,
       quarter(date)                      AS quarter,
       'Q' || quarter(date)               AS quarter_label,
       month(date)                        AS month,
       strftime(date, '%b')               AS month_name,
       strftime(date, '%Y-%m')            AS year_month,
       CAST(date_trunc('month', date) AS DATE) AS month_start,
       CAST(date_trunc('week', date) AS DATE)  AS week_start,
       isodow(date)                       AS day_of_week,
       strftime(date, '%a')               AS day_name,
       isodow(date) >= 6                  AS is_weekend,
       date > (SELECT MAX(date) FROM stg_campaign_daily) AS is_future
FROM d;

-- Grain: one row per campaign per day.
CREATE OR REPLACE TABLE fact_campaign_daily AS
SELECT CAST(strftime(f.date, '%Y%m%d') AS INTEGER) AS date_key,
       f.date,
       f.campaign_key,
       c.product_key,
       c.channel_key,
       f.impressions,
       f.clicks,
       f.conversions,
       f.returns,
       f.ad_spend,
       f.gross_revenue,
       f.refund_amount,
       f.gross_revenue - f.refund_amount                                   AS net_revenue,
       ROUND((f.gross_revenue - f.refund_amount) * p.cogs_pct, 2)          AS cogs,
       ROUND((f.conversions - f.returns) * p.shipping_cost_per_order, 2)   AS shipping_cost,
       ROUND((f.gross_revenue - f.refund_amount) * (1 - p.cogs_pct)
             - (f.conversions - f.returns) * p.shipping_cost_per_order, 2) AS gross_profit,
       ROUND((f.gross_revenue - f.refund_amount) * (1 - p.cogs_pct)
             - (f.conversions - f.returns) * p.shipping_cost_per_order
             - f.ad_spend, 2)                                              AS contribution_profit
FROM stg_campaign_daily f
JOIN dim_campaign c USING (campaign_key)
JOIN dim_product  p ON p.product_key = c.product_key;
