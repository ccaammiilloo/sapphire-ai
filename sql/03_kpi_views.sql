-- 03_kpi_views.sql : KPI views used by the app, the simulator and Power BI.

-- Product scorecard over the full period and the trailing 6 complete months.
CREATE OR REPLACE VIEW v_kpi_product AS
WITH base AS (
  SELECT f.*, f.date >= (SELECT CAST(date_trunc('month', MAX(date)) AS DATE) - INTERVAL 6 MONTH FROM fact_campaign_daily)
              AND f.date < (SELECT CAST(date_trunc('month', MAX(date)) AS DATE) FROM fact_campaign_daily) AS is_t6m
  FROM fact_campaign_daily f
)
SELECT p.product_key, p.product_code, p.product_name, p.category,
       SUM(impressions) AS impressions, SUM(clicks) AS clicks, SUM(conversions) AS conversions,
       SUM(ad_spend) AS ad_spend, SUM(net_revenue) AS net_revenue,
       SUM(gross_profit) AS gross_profit, SUM(contribution_profit) AS contribution_profit,
       SUM(clicks) / NULLIF(SUM(impressions), 0)                AS ctr,
       SUM(conversions) / NULLIF(SUM(clicks), 0)                AS cvr,
       SUM(net_revenue) / NULLIF(SUM(ad_spend), 0)              AS roas,
       SUM(ad_spend) / NULLIF(SUM(conversions), 0)              AS cac,
       SUM(net_revenue) / NULLIF(SUM(conversions - returns), 0) AS aov_net,
       SUM(contribution_profit) / NULLIF(SUM(ad_spend), 0)      AS roi,
       SUM(returns) / NULLIF(SUM(conversions), 0)               AS return_rate,
       SUM(CASE WHEN is_t6m THEN net_revenue END) / NULLIF(SUM(CASE WHEN is_t6m THEN ad_spend END), 0) AS roas_t6m,
       SUM(CASE WHEN is_t6m THEN contribution_profit END) / NULLIF(SUM(CASE WHEN is_t6m THEN ad_spend END), 0) AS roi_t6m,
       SUM(CASE WHEN is_t6m THEN ad_spend END) / 6.0            AS avg_monthly_spend_t6m,
       SUM(CASE WHEN is_t6m THEN net_revenue END) / 6.0         AS avg_monthly_net_revenue_t6m
FROM base JOIN dim_product p USING (product_key)
GROUP BY ALL;

CREATE OR REPLACE VIEW v_kpi_product_channel AS
SELECT p.product_name, ch.channel_name,
       SUM(ad_spend) AS ad_spend, SUM(net_revenue) AS net_revenue, SUM(conversions) AS conversions,
       SUM(clicks) / NULLIF(SUM(impressions), 0)           AS ctr,
       SUM(conversions) / NULLIF(SUM(clicks), 0)           AS cvr,
       SUM(net_revenue) / NULLIF(SUM(ad_spend), 0)         AS roas,
       SUM(ad_spend) / NULLIF(SUM(conversions), 0)         AS cac,
       SUM(contribution_profit) / NULLIF(SUM(ad_spend), 0) AS roi
FROM fact_campaign_daily f
JOIN dim_product p USING (product_key)
JOIN dim_channel ch USING (channel_key)
GROUP BY ALL;

CREATE OR REPLACE VIEW v_monthly_product AS
SELECT d.month_start, d.year_month, p.product_name, p.product_code,
       SUM(impressions) AS impressions, SUM(clicks) AS clicks, SUM(conversions) AS conversions,
       SUM(ad_spend) AS ad_spend, SUM(net_revenue) AS net_revenue,
       SUM(contribution_profit) AS contribution_profit,
       SUM(net_revenue) / NULLIF(SUM(ad_spend), 0) AS roas,
       SUM(contribution_profit) / NULLIF(SUM(ad_spend), 0) AS roi,
       COUNT(DISTINCT d.date) AS days_in_data
FROM fact_campaign_daily f
JOIN dim_date d USING (date_key)
JOIN dim_product p USING (product_key)
GROUP BY ALL;

CREATE OR REPLACE VIEW v_campaign_performance AS
SELECT c.campaign_id, c.campaign_name, c.campaign_type, p.product_name, ch.channel_name,
       SUM(ad_spend) AS ad_spend, SUM(net_revenue) AS net_revenue, SUM(conversions) AS conversions,
       SUM(clicks) / NULLIF(SUM(impressions), 0)           AS ctr,
       SUM(conversions) / NULLIF(SUM(clicks), 0)           AS cvr,
       SUM(net_revenue) / NULLIF(SUM(ad_spend), 0)         AS roas,
       SUM(ad_spend) / NULLIF(SUM(conversions), 0)         AS cac,
       SUM(contribution_profit)                            AS contribution_profit,
       SUM(contribution_profit) / NULLIF(SUM(ad_spend), 0) AS roi
FROM fact_campaign_daily f
JOIN dim_campaign c USING (campaign_key)
JOIN dim_product p ON p.product_key = f.product_key
JOIN dim_channel ch ON ch.channel_key = f.channel_key
GROUP BY ALL;

-- Weekly metric series for the alerts layer (Monday to Sunday weeks, complete weeks only).
-- Two levels: each product by channel, and each product across all channels.
CREATE OR REPLACE VIEW v_alert_series AS
WITH wk AS (
  SELECT d.week_start, p.product_name, ch.channel_name,
         SUM(impressions) AS impressions, SUM(clicks) AS clicks, SUM(conversions) AS conversions,
         SUM(ad_spend) AS ad_spend, SUM(net_revenue) AS net_revenue, COUNT(DISTINCT d.date) AS days
  FROM fact_campaign_daily f
  JOIN dim_date d USING (date_key)
  JOIN dim_product p USING (product_key)
  JOIN dim_channel ch USING (channel_key)
  GROUP BY ALL
), both_levels AS (
  SELECT week_start, product_name, channel_name, impressions, clicks, conversions, ad_spend, net_revenue, days FROM wk
  UNION ALL
  SELECT week_start, product_name, 'All channels', SUM(impressions), SUM(clicks), SUM(conversions),
         SUM(ad_spend), SUM(net_revenue), MIN(days)
  FROM wk GROUP BY week_start, product_name
)
SELECT week_start, product_name, channel_name, impressions, clicks, conversions, ad_spend,
       net_revenue                                   AS revenue,
       clicks / NULLIF(impressions, 0)               AS ctr,
       conversions / NULLIF(clicks, 0)               AS conversion_rate,
       net_revenue / NULLIF(ad_spend, 0)             AS roas
FROM both_levels
WHERE days = 7;
