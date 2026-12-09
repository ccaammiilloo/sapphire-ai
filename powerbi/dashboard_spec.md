# Sapphire AI · Power BI dashboard specification

Canvas 16:9 (1280 x 720). Theme: `powerbi/sapphire_theme.json` (ivory page, navy titles, gold accents, Georgia headings).
Every page has the same header band (navy rectangle, "SAPPHIRE AI" in gold, page title in white) and the
disclaimer card in the footer using the measure `[Disclaimer]`.
Preview mockups of each page, rendered from the same data, are in docs/mockups/. The real Power BI Service screenshots are in images/powerbi/.

## Data model

| Table | Grain | Key relationships (many to one, single direction) |
|---|---|---|
| fact_campaign_daily | campaign by day | date_key to dim_date[date_key]; product_key to dim_product; channel_key to dim_channel; campaign_key to dim_campaign |
| dim_date | day (May 2025 to May 2027, includes forecast months) | mark as date table on `date` |
| dim_product, dim_channel, dim_campaign | one row per member | |
| sim_response_curves | product | product_name to dim_product[product_name] |
| sim_scenarios | product by scenario | product_name to dim_product[product_name] |
| sim_budget_curve | product by scenario by budget level | product_name to dim_product[product_name] |
| sim_allocation | total budget by product (includes a "Reserve" row) | no relationship (standalone) |
| sim_recommendation | one row | no relationship |
| forecast_monthly | product by metric by month | month_start to dim_date[date]; product_name to dim_product[product_name] |
| forecast_accuracy | product by metric | product_name to dim_product[product_name] |
| fact_alerts | alert (product, channel or "All channels", metric, week) | week_start to dim_date[date]; product_name to dim_product[product_name] |
| ai_insights | insight | no relationship |
| Scenario (DAX table) | scenario | disconnected, used by slicers |
| Monthly Budget, Horizon Months (what if parameters) | value | disconnected |

Scenario table (Modeling > New table):

```DAX
Scenario =
DATATABLE (
    "Scenario", STRING, "Level", DOUBLE, "Beta Shift", DOUBLE, "Sort", INTEGER,
    { { "Conservative", 0.85, -0.05, 1 }, { "Base", 1.00, 0.00, 2 }, { "Optimistic", 1.10, 0.03, 3 } }
)
```
Sort `Scenario[Scenario]` by `Scenario[Sort]`.

Formats: currency measures `$#,0`; ROAS `0.00"x"`; CTR, Conversion Rate, ROI, Return Rate, MoM, growth and MAPE as percentage.

---

## Page 1 · Executive Overview
Question answered: which product, how much, what return.
- Row of 6 cards: `[Net Revenue]`, `[Ad Spend]`, `[ROAS]`, `[ROI]`, `[Recommended Product]` (wine color) with subtitle `[Recommended Monthly Budget]`, `[MC ROI P50]` (Base selected) with subtitle from `[Scenario Summary]`.
- Line chart (60% width): X `dim_date[month_start]`, Y `[Net Revenue]`, Legend `dim_product[product_name]`.
- Clustered bar (40%): Y `dim_product[product_name]`, X `[ROI]`, data labels on, tooltip `[ROAS]`, `[CAC]`.
- Smart narrative or a card with `[Recommendation Headline]`.
- Slicers (top right, dropdown): `dim_date[year_month]` range, `dim_channel[channel_name]`.

## Page 2 · Product Comparison
- Six small multiples or six column charts by product: `[ROAS]`, `[CAC]`, `[Conversion Rate]`, `[AOV]`, `[ROI]`, `[Return Rate]`.
- Matrix: rows `dim_product[product_name]`, values `[Net Revenue]`, `[Contribution Profit]`, `[Contribution Margin %]`, `[Break Even ROAS]`, `[ROAS vs Break Even]` with conditional formatting (green above 0, wine below).
- Line: `[ROI Rolling 3M]` by month and product.

## Page 3 · Campaign Performance
- Matrix heatmap: rows `dim_channel[channel_name]`, columns `dim_product[product_name]`, value `[ROAS]`, background color scale ivory to gold to navy.
- Bar chart: `dim_campaign[campaign_name]` by `[ROI]`, Top N 12 filter (or two visuals, top 6 and bottom 6).
- Table: campaign, type, `[Ad Spend]`, `[CTR]`, `[CPC]`, `[Conversion Rate]`, `[CAC]`, `[ROAS]`, `[ROI]`, `[Campaign Rank by ROI]`.
- Scatter: X `[CAC]`, Y `[ROAS]`, size `[Ad Spend]`, legend product, details campaign.

## Page 4 · Investment Simulator
- What if parameters: `Monthly Budget` (0 to 150,000 step 1,000, default 56,000) and `Horizon Months` (3 to 12, default 6) shown as slider slicers.
- Scenario slicer (tiles): `Scenario[Scenario]`. Product slicer (single select): `dim_product[product_name]`.
- Live cards: `[WhatIf Investment]`, `[WhatIf Revenue]`, `[WhatIf Profit]`, `[WhatIf ROI]`, `[WhatIf Marginal ROAS]` (above 1 means the next dollar still pays back).
- Monte Carlo cards (from Python, recommended product): `[MC ROI P10]`, `[MC ROI P50]`, `[MC ROI P90]`, `[MC Profit P50]`, `[MC Probability of Profit]`.
- Line chart: X `sim_budget_curve[monthly_budget]`, Y `[Budget Curve Profit P50]`, legend `sim_budget_curve[scenario]` (add P10 and P90 as error bars or extra lines), filtered by the product slicer. Add a constant X line at the recommended budget.
- Stacked column: X `sim_allocation[total_monthly_budget]`, Y sum of `allocated_budget`, legend `product_name`.

## Page 5 · Forecast (sales and engagement)
- Slicers: `forecast_monthly[metric]` (Sales or Engagement, single select), product.
- Line chart: X `dim_date[month_start]`, lines `[Actual Value]`, `[Forecast Value]` (dashed), `[Fitted Value]` (dotted grey). Use the error bars feature (Analytics pane) on `[Forecast Value]` with lower `[Forecast Lower 80]` and upper `[Forecast Upper 80]`, or add `[Forecast Lower 95]` and `[Forecast Upper 95]` as light lines.
- Cards: `[Next 6M Forecast]`, `[Forecast Growth %]`, `[Forecast Trend per Month]`, `[Forecast MAPE]`.
- Table: `forecast_accuracy` (product, metric, MAPE, R squared, growth).
- Note text: "Log linear trend, annual seasonality and a November and December holiday effect (statsmodels OLS). Bands are 80% and 95% prediction intervals."

## Page 6 · Alerts
- Status card: `[Alert Status]` with font color from `[Alert Status Color]` (conditional formatting, field value).
- Cards: `[Alerts Latest Week]`, `[High Alerts Latest Week]`, `[Alerts Last 12 Weeks]`, `[Latest Alert Week]`.
- Table (latest week, visual filter `week_start` = latest, or use a "Latest week" flag): severity, product, channel, metric, value, baseline, pct_vs_baseline, z_score, likely_driver. Conditional format severity text with `[Severity Color]`.
- Stacked column: X `fact_alerts[week_start]`, Y `[Alert Count]`, legend severity (High wine, Medium gold).
- Line chart with drill through from the alert table: weekly metric for the selected product and channel (use `fact_campaign_daily` measures by `dim_date[week_start]`).
- Text box: "Alerts compare each week with the previous 8 weeks: drop of 25% or more and z score of -2 or lower. Email delivery runs from `src/alerts.py`."

## Page 7 · AI Insights
- Table or multi row card from `ai_insights`: category, headline, detail (word wrap on), sorted by insight_id.
- Card: `[Recommendation Headline]`.
- Button "Open Sapphire AI assistant" with a web URL action to the Streamlit app (for example `http://localhost:8501`).
- Optional: Q&A visual on fact tables for natural language questions inside Power BI.
