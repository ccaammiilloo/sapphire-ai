-- 01_staging.sql : load raw synthetic CSV files into staging tables.
-- {RAW_DIR} is replaced by build_warehouse.py with the absolute raw data path.
CREATE OR REPLACE TABLE stg_products  AS SELECT * FROM read_csv_auto('{RAW_DIR}/products.csv', header = true);
CREATE OR REPLACE TABLE stg_channels  AS SELECT * FROM read_csv_auto('{RAW_DIR}/channels.csv', header = true);
CREATE OR REPLACE TABLE stg_campaigns AS SELECT * FROM read_csv_auto('{RAW_DIR}/campaigns.csv', header = true);
CREATE OR REPLACE TABLE stg_campaign_daily AS
SELECT CAST(date AS DATE) AS date, campaign_key, impressions, clicks, conversions,
       gross_revenue, returns, refund_amount, ad_spend, COALESCE(incident, '') AS incident
FROM read_csv_auto('{RAW_DIR}/campaign_daily.csv', header = true);
