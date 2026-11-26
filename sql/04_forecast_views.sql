-- 04_forecast_views.sql : combine actuals and the Python forecast table.
-- Run after forecast.py writes table forecast_monthly.
CREATE OR REPLACE VIEW v_forecast_vs_actual AS
SELECT month_start, product_name, metric, 'Actual' AS series_type,
       actual AS value, NULL::DOUBLE AS lower_80, NULL::DOUBLE AS upper_80, NULL::DOUBLE AS lower_95, NULL::DOUBLE AS upper_95
FROM forecast_monthly WHERE actual IS NOT NULL
UNION ALL
SELECT month_start, product_name, metric, 'Forecast', forecast, lower_80, upper_80, lower_95, upper_95
FROM forecast_monthly WHERE is_future;
