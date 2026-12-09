# Sapphire AI: Product Intelligence Dashboard

> **Please read first.** Every number in this project comes from a **simulated** dataset built by a seeded Python generator. Nothing here is real Sapphire Magazine sales, campaign or customer data. The project is a working prototype that shows the method. The same pipeline can run on real campaign exports that use the same columns.

Sapphire Magazine is deciding which of three products to sell to its audience: **specialty coffee**, **fine jewelry** or **replacement lenses for luxury eyeglasses**. This project is an analytics system built to answer that decision with data. It uses SQL, Python, statistical modeling, a Monte Carlo simulator, an automatic alert system, an AI assistant and a seven page report published in Power BI Service.

## The answer in one minute

| Question | Answer from the data |
|---|---|
| Which product should Sapphire invest in? | **Luxury Replacement Lenses**. It has the best return on ad spend (ROAS 4.19x) and the best ROI (175%), and it makes 68.6% of all contribution profit on 34.0% of the ad spend. |
| How much? | About **$56,000 per month**, which is **$336,000 over 6 months**. Lenses currently get about $28,000 per month, so this doubles the budget and no more. |
| What return can it expect? | A median ROI of **145%** in the base scenario (80% range 119% to 173%), **101%** in the conservative scenario and **175%** in the optimistic one. Median contribution profit in the base scenario is about **$487,000**. |

The whole period covers May 1, 2025 to Nov 22, 2026 (18.7 months). Across it the simulated business spent **$1,540,988** on ads and earned **$5,010,113** in net revenue and **$1,335,533** in contribution profit. That is a blended ROAS of **3.25x** and an ROI of **86.7%**.

How the main metrics are defined in this project:

* **Net revenue**: gross revenue minus refunds.
* **Contribution profit**: net revenue minus product cost (COGS), shipping and ad spend.
* **ROAS** (return on ad spend): net revenue divided by ad spend.
* **ROI**: contribution profit divided by ad spend. A value of 100% means each ad dollar came back with one extra dollar of profit.
* **CAC** (customer acquisition cost): ad spend divided by conversions.

## The Power BI report

The report has **seven pages** and is published in **Power BI Service**. The semantic model has 18 tables, 83 DAX measures and 12 relationships. The images below are real screenshots taken from the published report, not drawings. Power BI Service shows some cards in a rounded form (for example "$2M" for the $1.54M ad spend), so exact values are given in the text under each image.

### 1. Executive Overview

![Executive Overview page in Power BI Service](images/powerbi/01_ExecutiveOverview.png)

*Net revenue, ad spend, ROAS and ROI at the top, the recommendation underneath, and a channel filter.*

**What a manager learns:** the headline in ten seconds. Net revenue is $5.01M on $1.54M of spend (ROAS 3.25x, ROI 86.7%). The ROI bars rank the products: lenses 175.0%, jewelry 53.0%, coffee 22.7%. The line chart shows that jewelry has its sharpest holiday peak in Nov and Dec 2025, while lenses grew through 2026. The cards at the bottom show the recommendation (invest in lenses, $56K per month) and the base scenario ROI.

### 2. Product Comparison

![Product Comparison page](images/powerbi/02_ProductComparison.png)

*Six side by side charts and a unit economics table for the three products.*

**What a manager learns:** why lenses win, and where each product is weak.

* **Lenses:** ROAS 4.19x, CAC $65.57, conversion rate 1.70%, net average order value $286.25, return rate 3.9%.
* **Jewelry:** ROAS 3.01x, CAC $64.26, conversion rate 1.73%, net average order value $211.35, return rate 8.4%, the highest of the three.
* **Coffee:** ROAS 2.37x, CAC $24.14, conversion rate 4.50%, net average order value $58.24, return rate 1.6%. Customers convert easily, but each order is small.

The unit economics table adds the key idea of **break even ROAS**, which is 1 divided by the margin before ads. Lenses need only 1.53x to break even and reach 4.19x, a cushion of 2.67 points. Jewelry needs 1.97x and reaches 3.01x (cushion 1.04). Coffee needs 1.93x and reaches 2.37x (cushion 0.44), so a small drop in performance would erase its profit.

### 3. Campaign Performance

![Campaign Performance page](images/powerbi/03_CampaignPerformance.png)

*ROAS by channel and product, campaigns ranked by ROI, and a campaign detail table.*

**What a manager learns:** where the money works and where it does not.

* **Email is the most efficient channel for every product.** Lenses reach 12.83x ROAS on email, jewelry 9.37x and coffee 7.15x. Email is also only 5.0% of total spend, so it has limited room to scale.
* **The best paid channel for lenses is Google Search (4.16x). The weakest is TikTok (3.16x).**
* **Best campaign:** "LEN | Email | Abandoned Cart" with ROAS 18.97x and ROI 1,143.1% on $10,769 of spend.
* **Three campaigns lost money:** the coffee prospecting campaigns on Meta Ads, Instagram and TikTok. Together they spent $162,648 and lost $14,313 of contribution profit.

### 4. Investment Simulator

![Investment Simulator page](images/powerbi/04_InvestmentSimulator.png)

*What if controls (scenario, product, monthly budget, horizon), result cards, profit curves by scenario and the best split of a total budget.*

**What a manager learns:** how much to invest and how risky it is. The cards show the recommended investment ($336,000 over six months) and the Monte Carlo result: ROI of 119.3% at the 10th percentile, 145.0% at the median and 173.0% at the 90th percentile, a median profit of $487,162 and a 100.0% chance of profit. The line chart shows profit against monthly budget for each scenario. The curves flatten as spend grows, which is diminishing returns, and the conservative curve even turns down at high budgets. The stacked bars show how the simulator splits a total budget of $50K to $150K between products.

Known issue in this capture: the Monthly budget and Horizon boxes look empty in Power BI Service even though the what if numbers underneath are calculated. The Monte Carlo cards come from the Python model and do not depend on those boxes.

### 5. Forecast

![Forecast page](images/powerbi/05_Forecast.png)

*Product filter, six month forecast with 80% and 95% bands for sales and for engagement (clicks), and a forecast accuracy table.*

**What a manager learns:** what to expect next. With all products selected, forecast sales for the next six months (Nov 2026 to Apr 2027) are 11.3% higher than the last six complete months (May to Oct 2026), about $1.85M in total. The accuracy table shows the holdout error (MAPE) per product and metric: for sales it is 2% for lenses, 5% for jewelry and 3% for coffee, and the page card shows the average, 3.4%. The forecast is best read as a planning range, and the bands show how wide that range is.

### 6. Alerts

![Automatic Alerts page](images/powerbi/06_Alerts.png)

*Status, this week's alerts, alerts per week by severity and alerts by likely driver.*

**What a manager learns:** what needs attention right now. The latest week (starting 2026-11-16) has **6 alerts, all high severity**, and there were **22 alerts in the last 12 weeks**. The three problems are: jewelry on TikTok (ROAS down 76%, conversion rate fell while CTR held), lenses on Google Search (conversions down 65% and revenue down 63%, delivery or budget drop) and coffee on Meta Ads (CTR down 46%, creative fatigue). These incidents were planted in the synthetic data on purpose, so the alert logic has something to find.

### 7. AI Insights

![AI Insights page](images/powerbi/07_AIInsights.png)

*The recommendation sentence, a table of generated insights with category, headline and detail, and a pointer to the AI assistant.*

**What a manager learns:** the findings in plain English, without reading charts. The 13 insights cover which product, how much, expected return in three scenarios, the best channel, the coffee risk, forecasts per product and the latest alerts. Each sentence is generated from the model outputs, so it always agrees with the numbers on the other pages. The next sections explain how.

## Key insights

All numbers below were recomputed from the full simulated dataset (17,130 daily campaign rows, 30 campaigns, 5 channels, 3 products).

1. **Lenses are the clear winner.** ROAS 4.19x and ROI 175%, against 3.01x and 53% for jewelry and 2.37x and 23% for coffee. Lenses take 34.0% of ad spend and produce 68.6% of contribution profit. Jewelry takes 40.4% of spend and produces 24.7% of profit. Coffee takes 25.6% of spend and produces 6.7%.
2. **Margin is a big part of the reason.** Before ads, lenses keep 65.6% of net revenue as profit, jewelry 50.7% and coffee 51.7%. Lenses also have a much lower return rate than jewelry (3.9% against 8.4%).
3. **Lenses are the only product with a clear upward trend.** The forecast model finds growth of about 1.9% per month for lenses and about 0.2% and 0.1% for jewelry and coffee.
4. **Doubling lenses spend is the safe move, not the biggest one.** The unconstrained profit maximum for lenses is about $230K per month. The recommendation stops at $56K because the data only shows spend near $28K, and the guardrails prevent betting on numbers the model has never seen.
5. **Each extra dollar earns less than the last.** The fitted spend elasticity is about 0.66 for lenses, 0.71 for jewelry and 0.67 for coffee. An elasticity below 1 means diminishing returns.
6. **Email is the best channel and the smallest.** Email ROAS is 12.83x for lenses, 9.37x for jewelry and 7.15x for coffee, but it receives only 5.0% of spend. It is the first place to look for cheap growth, for example with abandoned cart and newsletter campaigns.
7. **Coffee is a thin margin product on paid media.** ROI is 22.7%, and all three coffee prospecting campaigns on paid social lose money. Coffee sells the most units (16,356 conversions against 9,688 for jewelry and 7,985 for lenses), but at a net average order value of $58.24.
8. **Even the conservative case makes money.** For lenses at $56K per month, the conservative median ROI is 101% (80% range 80% to 124%) and the chance of profit is 100%.
9. **Suggested split of a $100K monthly budget:** $56K for lenses, $34K for jewelry and $10K for coffee.
10. **Forecast, next six months against the last six:** lenses sales +5% (holdout error 2%), jewelry +17% because of the holiday season (5%), coffee +20% (3%).
11. **Alerts:** 6 high severity alerts in the latest week across three product and channel pairs, and 22 alerts in the last 12 weeks (16 of them high severity).

## How the AI and ML pieces work

Four pieces of the project use statistics, machine learning methods or AI. Here is what the code in `src/` actually does for each one. No number in the report is written by a language model.

### AI Insights page (`src/insights.py`)

The insights are produced by a **rules based text generator**. The function `key_insights` reads the warehouse tables (KPIs, channel results, the simulator output, forecast accuracy and the alerts table) and fills sentence templates with the computed values. For example, it picks the product with the highest ROI, reads the recommended budget and the three scenario ROIs, finds the best and weakest paid channel for the winner, adds a risk note if coffee ROI is under 50%, adds one forecast line per product and one line per alert in the latest week. The output is written to the table `ai_insights` (13 rows), exported to CSV and shown on page 7. Because the text is generated from the same tables as the charts, it cannot disagree with them.

The same file also powers the **Sapphire AI assistant** in the Streamlit app (`app/streamlit_app.py`). It has two modes:

* **With an OpenAI key** (`OPENAI_API_KEY`): the question goes to the OpenAI chat API (default model `gpt-4o-mini`, temperature 0.2) together with a compact summary of the warehouse and the key insights. The system prompt tells it to answer only from that summary, to give specific numbers and a recommendation, and to remind the reader that the data is simulated. If the call fails, the app falls back to the offline mode.
* **Without a key:** a deterministic rules engine (`rule_answer`) matches keywords in the question (budget, forecast, alerts, channels and so on) and answers from the same insights. This is the default mode, so the demo works offline.

### Automatic alerts (`src/alerts.py` and `sql/03_kpi_views.sql`)

This is a small anomaly detection system that runs on weekly data.

1. The SQL view `v_alert_series` builds one weekly series (Monday to Sunday, complete weeks only) for each product by channel and for each product across all channels. There are 81 weeks.
2. For five metrics (revenue, conversions, conversion rate, ROAS and CTR), every week is compared with the **average of the previous 8 weeks**.
3. A week is flagged when the metric is **at least 25% below that baseline and the z score is -2 or lower**. The z score measures how many standard deviations the value is from the baseline, using the standard deviation of the same 8 weeks. Requiring both conditions avoids alerts on small moves and on noisy series.
4. Severity is **High** when the drop is 35% or more, or the z score is -3 or lower. Otherwise it is **Medium**.
5. A rule then labels the **likely driver** by checking the other metrics of the same series, in this order: impressions down 25% or more means delivery or budget drop; CTR down 20% or more means creative or audience fatigue; conversion rate down 20% or more means a conversion issue on site, checkout or tracking; anything else is demand softness.
6. Results go to the table `fact_alerts`, which feeds page 6. In total the history has 167 alerts (122 high and 45 medium).
7. The script also writes an **HTML email and an .eml file** with the latest week to `outbox/`. It is a **dry run by default** and sends nothing. Real sending needs the `--send` flag and SMTP settings in environment variables.

The data generator plants three incidents in the last week of data (a checkout pixel outage, creative fatigue and a budget cap from a billing issue) so the alert layer has something to find. The detector does not know about them: it finds them from the numbers.

### Forecast (`src/forecast.py`)

The forecast is a deliberately small statistical model, fitted separately for each product and for two metrics, sales (net revenue) and engagement (clicks).

* **Model:** ordinary least squares regression on the **logarithm** of the monthly metric, with a linear trend, one annual seasonal cycle (a sine and a cosine term) and a dummy for November and December to capture the holiday gifting peak.
* **Training data:** complete months only (at least 28 days of data). That gives 18 months, May 2025 to Oct 2026. With so little history, a small model is safer than a flexible one.
* **Output:** six months ahead (Nov 2026 to Apr 2027), with **80% and 95% prediction bands** from the regression, transformed back from the log scale.
* **Accuracy check:** the model is refit without the last 3 complete months and asked to predict them. The average percentage error is the holdout MAPE. For sales it is 2.3% for lenses, 4.7% for jewelry and 3.2% for coffee. R squared for the sales models is 0.68, 0.73 and 0.57.
* **Results:** forecast sales for the next six months are $837,271 for lenses (+5% against the last six months), $670,056 for jewelry (+17%) and $339,745 for coffee (+20%).

### Monte Carlo investment simulator (`src/simulate.py`)

The simulator answers "how much should we invest and what could happen". It works in four steps.

1. **Learn how sales respond to spend.** For each product, a **Poisson regression** (a count model from statsmodels) explains daily conversions with the logarithm of ad spend. It adds a fixed effect for every campaign and month, so seasonality and planned budget changes do not bias the result. The incident week is excluded. The coefficient is the **elasticity**: 0.66 for lenses, 0.71 for jewelry and 0.67 for coffee, each with a standard error (0.04, 0.04 and 0.03).
2. **Build a response curve.** Monthly revenue is modeled as `a × spend^elasticity`, anchored to the average of the last six complete months. The curve captures diminishing returns. The product's margin before ads turns revenue into profit.
3. **Run 10,000 simulated six month futures** for each of three scenarios. Each draw samples (a) the elasticity from a normal distribution around the fitted value, (b) a random demand level around the scenario level and (c) a random shock for each month, sized from how much real monthly revenue moved around the curve. The scenarios are:

   | Scenario | Demand level | Elasticity shift |
   |---|---|---|
   | Conservative | 0.85 | minus 0.05 |
   | Base | 1.00 | none |
   | Optimistic | 1.10 | plus 0.03 |

   Each draw gives revenue, profit and ROI for the six months. The report shows the **median (P50)** and the **10th to 90th percentile range (80% range)**, plus the share of draws that made a profit.
4. **Pick the budget with guardrails.** The recommended monthly budget is the most profitable one that also passes two rules: **never more than 2x current spend** in one step, and **at least an 80% chance of profit in the conservative scenario**. For lenses the 2x cap binds, which gives $56,000 per month. A greedy allocator also splits any total budget across products by marginal profit, with the same cap. That is where the $56K, $34K and $10K split of a $100K budget comes from.

Results for lenses at $56,000 per month for six months ($336,000 invested):

| Scenario | Median ROI | 80% range | Median contribution profit |
|---|---|---|---|
| Conservative | 101% | 80% to 124% | $339,232 |
| Base | 145% | 119% to 173% | $487,162 |
| Optimistic | 175% | 146% to 207% | $587,561 |

### What these models cannot do

They learn only from simulated data, so they show that the method works, not what real customers would do. The response curve is a simple power law, the forecast has only 18 months of history, and the Monte Carlo ranges describe uncertainty inside the model, not the chance that the model itself is wrong. Before moving real money, the result should be checked with real data and a controlled test.

## Tech stack

| Layer | Tools | What it does |
|---|---|---|
| Synthetic data | Python (NumPy, pandas) | 30 campaigns across Meta Ads, Google Search, TikTok, Instagram and Email, with seasonality, diminishing returns, COGS, shipping and returns |
| Warehouse | SQL on DuckDB | Staging, a star schema and KPI views, each in its own SQL file |
| Modeling | Python (statsmodels, NumPy) | Poisson elasticity model, Monte Carlo simulator, forecast, alert detection |
| AI assistant | Streamlit, OpenAI API (optional) | Chat about the data, simulator sliders, forecast and alerts tabs |
| Dashboard | Power BI Service, DAX, Power Query | Seven page report on a semantic model with 83 measures |

The warehouse in this repo is DuckDB, so the project runs on a laptop with no accounts. The SQL is split into small files (staging, star schema, KPI views, forecast views), which makes it straightforward to move to another warehouse such as Snowflake with small syntax changes.

## Architecture and data model

```mermaid
flowchart LR
    A[generate_data.py<br/>seeded synthetic data] --> B[(data/raw CSV)]
    B --> C[build_warehouse.py<br/>SQL 01 to 03]
    C --> D[(DuckDB<br/>star schema + KPI views)]
    D --> E[simulate.py<br/>elasticity + Monte Carlo]
    D --> F[forecast.py<br/>trend + seasonality + SQL 04]
    D --> G[alerts.py<br/>weekly drop detection]
    E --> D
    F --> D
    G --> D
    G --> H[outbox/ HTML email<br/>SMTP only with --send]
    D --> I[export_powerbi.py<br/>with insights.py]
    I --> J[(data/powerbi CSV)]
    J --> K[Power BI<br/>Power Query + DAX]
    D --> L[Streamlit app<br/>AI assistant + simulator]
    L --> M{OPENAI_API_KEY?}
    M -- yes --> N[OpenAI API]
    M -- no --> O[Offline rules engine]
```

**Star schema.** The fact table `fact_campaign_daily` has one row per campaign per day (17,130 rows) with impressions, clicks, conversions, returns, ad spend, gross and net revenue, COGS, shipping, gross profit and contribution profit. It joins to four dimensions: `dim_date` (761 days), `dim_product` (3), `dim_channel` (5) and `dim_campaign` (30).

**Model output tables.** `sim_response_curves`, `sim_budget_curve`, `sim_scenarios`, `sim_allocation`, `sim_recommendation`, `forecast_monthly`, `forecast_accuracy`, `fact_alerts` and `ai_insights`. Together with the fact table and four dimensions these make 14 tables for Power BI. The Power BI model adds a measures table and three what if parameter tables (scenario, monthly budget, horizon), which gives 18 tables.

## Data in this repo

This branch contains only a **small sample** of the data, in `data/sample/`. The full dataset and the DuckDB file are not committed because they are large and can be rebuilt exactly. The generator uses a fixed seed (`20261125`), so a rebuild reproduces the same numbers every time.

* `data/sample/raw/` and `data/sample/powerbi/` hold every small table in full and a **seeded random sample of 500 rows** from each of the two large daily tables (`campaign_daily.csv` and `fact_campaign_daily.csv`, 17,130 rows each in the full data).
* The samples are for browsing and for checking column formats. The totals in this README come from the full dataset, so they will not match sums over the 500 row samples.
* To rebuild the full dataset, run `python src/run_pipeline.py`. To refresh the sample from it, run `python src/make_sample.py`.

## How to run

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/run_pipeline.py          # data, warehouse, simulator, forecast, alerts (dry run), exports, Power BI project, mockups
python src/make_sample.py           # optional: refresh data/sample from the full data
streamlit run app/streamlit_app.py  # AI assistant and simulator at http://localhost:8501
pytest tests                        # smoke test of the Streamlit app (needs the pipeline to have run)
```

The pipeline takes well under a minute on a laptop. Optional AI: `export OPENAI_API_KEY=...` (and `OPENAI_MODEL`, default `gpt-4o-mini`). Without a key, the assistant answers from the same numbers with the rules engine.

**Alert emails.** `python src/alerts.py` is a dry run: it writes `outbox/alert_email_<week>.html`, an .eml file and the alert CSVs, and sends nothing. To deliver for real, set `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD` and `ALERT_TO` (see `.env.example`) and run `python src/alerts.py --send`. A sample email from the simulated data is in `outbox/alert_email_2026-11-16.html`.

**Power BI.** The report is a Power BI Project, `powerbi/SapphireAI.pbip`, generated by `src/build_pbip.py` and checked by `src/validate_pbip.py`. After running the pipeline, open it in Power BI Desktop, set the `DataFolder` parameter to your `data/powerbi/` folder (with a trailing slash) and refresh. `powerbi/OPEN_ME.md` has the short steps, and `powerbi/BUILD_GUIDE.md` explains how to rebuild the pages by hand from the Power Query scripts, `measures.dax` and the dashboard spec. The published report in Power BI Service is private to the author's account, so the screenshots above are the public view of it.

## Repository layout

```
src/        generate_data, build_warehouse, simulate, forecast, alerts, insights, export_powerbi,
            gen_powerquery, build_pbip, validate_pbip, render_previews, make_sample, run_pipeline
sql/        01_staging, 02_star_schema, 03_kpi_views (KPIs and alert series), 04_forecast_views
app/        streamlit_app.py (AI assistant, simulator, forecast and alerts tabs)
powerbi/    SapphireAI.pbip (+ .Report and .SemanticModel), measures.dax, power_query/*.m,
            dashboard_spec.md, sapphire_theme.json, BUILD_GUIDE.md, OPEN_ME.md
data/       sample/ (committed sample); raw/, powerbi/ and the DuckDB file are rebuilt locally
images/     powerbi/ real Power BI Service screenshots of the seven pages
outbox/     dry run alert email and alert CSVs
docs/       mockups/ (older matplotlib drawings, not Power BI)
tests/      Streamlit smoke test
```

The older matplotlib drawings in `docs/mockups/` were used as a design target before the report was built. They are generated by `src/render_previews.py` and are not Power BI output.

## Method notes

* **Elasticity.** Fitted values are about 0.66 to 0.71. The true value used by the data generator is 0.70, so the model recovers it closely.
* **Monte Carlo.** Samples elasticity uncertainty, scenario demand level and month to month volatility, 10,000 draws per scenario. The budget curve behind page 4 uses 2,000 draws per point on a grid from $5K to $150K per month.
* **Forecast.** Kept small on purpose, because there are only 18 complete months.
* **Alerts.** Each week is compared with the mean of the previous 8 weeks. An alert needs a drop of 25% or more and a z score of -2 or lower.

## Limitations

Synthetic data cannot capture real customer behavior, brand effects, competition or lifetime value. Before investing, replace the generator with Sapphire's real campaign exports (same columns) and rerun the pipeline. Every downstream step, including Power BI, works unchanged.

## About the author

**Camilo Gualteros** is a data analyst with 4+ years of experience.

* **Data Analyst, Model Evaluation** (contract), Mercor, since May 2026.
* **Data Analyst, Analytics and Machine Learning**, Stee Holdings, June 2022 to May 2026.
* **Skills:** Snowflake, dbt, SQL, Python, Tableau, Power BI, Salesforce.
* **Education:** Data Science and Machine Learning Certificate, Harvard University.
* **LinkedIn:** [linkedin.com/in/camilo-gualteros-00806a338](https://www.linkedin.com/in/camilo-gualteros-00806a338)
