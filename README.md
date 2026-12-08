# Sapphire AI · Product Intelligence Dashboard

> **Disclaimer.** Every number in this project is **simulated** from a seeded synthetic dataset. Nothing here
> represents real Sapphire Magazine sales, campaigns or results. The project is a prototype that shows the method.

Sapphire Magazine is weighing three products to sell to its audience: **specialty coffee**, **fine jewelry** and
**replacement lenses for luxury eyeglasses**. This project answers three business questions with SQL, Python,
Power BI and AI:

1. **Which product should Sapphire invest in?**
2. **How much should it invest?**
3. **What return can it expect under different scenarios?**

It also watches the campaigns every week and emails an alert when a key metric drops, and it forecasts sales and
engagement for the next six months.

![Executive overview](previews/01_executive_overview.png)

## Try it

* **Live demo:** [sapphire-ai-demo.streamlit.app](https://sapphire-ai-demo.streamlit.app). The AI assistant runs on the offline rules engine, so no OpenAI key is needed. The app may take about a minute to wake up.
* **Project files:** [Google Drive folder](https://drive.google.com/drive/folders/1YYjnFvHfoFpvn_Bix6kPGWLJqhTw35Rw), with a START HERE guide, a one page summary, preview images 01 to 07, and two zip files (`SapphireAI_Everything.zip` and `SapphireAI_PowerBI.zip`).

## What is inside

| Layer | Tools | What it does |
|---|---|---|
| Synthetic data | Python (NumPy, pandas) | 18.7 months of daily results for 30 campaigns across Meta Ads, Google Search, TikTok, Instagram and Email, with seasonality, diminishing returns, COGS, shipping and returns |
| Warehouse | DuckDB, SQL | Staging, a star schema (`fact_campaign_daily`, `dim_date`, `dim_product`, `dim_channel`, `dim_campaign`) and KPI views |
| Investment simulator | Python (statsmodels, NumPy) | Spend elasticity per product, response curves, Monte Carlo ROI for conservative, base and optimistic scenarios, guardrailed budget recommendation and budget allocation |
| Forecast | Python (statsmodels) | Monthly sales and engagement forecast per product with 80% and 95% bands and a holdout accuracy score |
| Alerts | SQL, Python, SMTP | Weekly drop detection on revenue, conversions, conversion rate, ROAS and CTR by product and channel, with an HTML email |
| AI assistant | Streamlit, OpenAI API | Chat about the data, recommendations, live simulator sliders, forecast and alerts tabs. Works offline with a rules engine when no API key is set |
| Dashboard | Power BI, DAX, Power Query | Seven page report: Executive Overview, Product Comparison, Campaign Performance, Investment Simulator, Forecast, Alerts, AI Insights |

## Architecture

```mermaid
flowchart LR
    A[generate_data.py<br/>seeded synthetic data] --> B[(data/raw CSV)]
    B --> C[build_warehouse.py<br/>SQL 01 to 03]
    C --> D[(DuckDB<br/>star schema + KPI views)]
    D --> E[simulate.py<br/>elasticity + Monte Carlo]
    D --> F[forecast.py<br/>trend + seasonality]
    D --> G[alerts.py<br/>weekly drop detection]
    E --> D
    F --> D
    G --> D
    G --> H[outbox/ HTML email<br/>SMTP only with --send]
    D --> I[export_powerbi.py]
    I --> J[(data/powerbi CSV)]
    J --> K[Power BI<br/>Power Query + DAX]
    D --> L[Streamlit app<br/>AI assistant + simulator]
    L --> M{OPENAI_API_KEY?}
    M -- yes --> N[OpenAI API]
    M -- no --> O[Offline rules engine]
    D --> P[render_previews.py<br/>PNG mockups]
```

## Findings from the simulated data

Data period: May 1, 2025 to Nov 22, 2026. Totals: $5.01M net revenue on $1.54M ad spend (3.25x ROAS, 87% ROI on
ad spend, where ROI = contribution profit after COGS, returns, shipping and ad spend, divided by ad spend).

| Product | Net revenue | Ad spend | ROAS | ROI | CAC |
|---|---|---|---|---|---|
| Luxury Replacement Lenses | $2.20M | $0.52M | 4.19x | 175% | $66 |
| Sapphire Fine Jewelry | $1.88M | $0.62M | 3.01x | 53% | $64 |
| Sapphire Reserve Coffee | $0.94M | $0.39M | 2.37x | 23% | $24 |

**1. Which product.** Luxury replacement lenses win on every profit measure: highest ROAS, highest margin (about
66% contribution margin before ads), lowest return rate (3.9%) and the only clear upward trend (about 2% a month).
Jewelry is a solid second with strong holiday peaks. Coffee sells the most units but barely breaks even on paid social.

**2. How much.** Scale lenses from about **$28K to $56K per month** (about **$336K over six months**). This is the most
profitable level inside two guardrails: never more than double current spend in one step, and at least an 80% chance of
profit in the conservative case. The unconstrained profit maximum is much higher, but it would rely on extrapolating far
beyond the observed spend. With a $100K total monthly budget, the allocator suggests $56K lenses, $34K jewelry and $10K coffee.

**3. Expected return at $56K per month for six months (10,000 Monte Carlo draws):**

| Scenario | Median ROI | 80% range | Median contribution profit |
|---|---|---|---|
| Conservative | 101% | 80% to 124% | $339K |
| Base | 145% | 119% to 173% | $487K |
| Optimistic | 175% | 146% to 207% | $588K |

**Channels.** For lenses, Google Search is the best paid channel (4.16x ROAS) and TikTok the weakest (3.16x). Email is
the most efficient channel for every product but has limited scale.

**Forecast (next six months vs the last six).** Lenses sales +5% (holdout error 2%), jewelry +17% thanks to the holiday
season (5%), coffee +20% (3%).

**Alerts.** The latest complete week (Nov 16 to 22, 2026) raised 6 high severity alerts that match three planted
incidents: jewelry on TikTok (conversion rate collapse, likely tracking or checkout), lenses on Google Search
(delivery and budget drop) and coffee on Meta Ads (CTR fall, creative fatigue).

## How to run

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/run_pipeline.py          # data, warehouse, simulator, forecast, alerts (dry run), exports, previews
streamlit run app/streamlit_app.py  # AI assistant and simulator at http://localhost:8501
pytest tests                        # smoke test of the Streamlit app
```

Optional AI: `export OPENAI_API_KEY=...` (and `OPENAI_MODEL`, default `gpt-4o-mini`). Without a key the assistant
answers from the same numbers with a deterministic rules engine.

### Alert emails
`python src/alerts.py` is a **dry run** by default: it writes `outbox/alert_email_<week>.html`, a ready to send `.eml`
and `alerts_latest.csv` / `alerts_history.csv`, and sends nothing. To deliver for real, set `SMTP_HOST`, `SMTP_USER`,
`SMTP_PASSWORD`, `ALERT_TO` (optional `SMTP_PORT`, `ALERT_FROM`, see `.env.example`) and run
`python src/alerts.py --send`. Schedule it weekly with cron or Windows Task Scheduler.
Sample email from the simulated data: `outbox/alert_email_2026-11-16.html`.

### Power BI
The report ships as a ready Power BI Project: `powerbi/SapphireAI.pbip`, generated by `src/build_pbip.py`. It holds
the semantic model (18 tables, 83 measures, 12 relationships, what if parameters) and all seven pages with their visuals.
On Windows: unzip the project, place it at `C:\SapphireAI`, open `SapphireAI.pbip` in Power BI Desktop and click
Refresh. If the folder is somewhere else, set the `DataFolder` parameter to your copy of `data\powerbi\` (keep the
trailing backslash) and refresh. `powerbi/OPEN_ME.md` has the short version of these steps.

`src/validate_pbip.py` checks the project before shipping: JSON schemas from Microsoft, the theme schema, a full load
of the model with the Tabular Object Model, DAX and M parsing, and every field a visual points to. The model was
generated on Linux and has not yet been opened in Desktop, so if a page misbehaves, `powerbi/BUILD_GUIDE.md` still
rebuilds everything by hand from the Power Query scripts, `measures.dax` and the spec.

## Repository layout

```
src/        generate_data, build_warehouse, simulate, forecast, alerts, insights, export_powerbi,
            gen_powerquery, build_pbip, validate_pbip, render_previews, run_pipeline
sql/        01_staging, 02_star_schema, 03_kpi_views (KPIs and alert series), 04_forecast_views
app/        streamlit_app.py
powerbi/    SapphireAI.pbip (+ .Report and .SemanticModel), measures.dax, power_query/*.m,
            dashboard_spec.md, sapphire_theme.json, BUILD_GUIDE.md, OPEN_ME.md
data/       raw/ synthetic CSVs, powerbi/ model tables (the DuckDB file is rebuilt locally)
outbox/     dry run alert email and alert CSVs
previews/   PNG mockups of the seven dashboard pages
docs/       mockups/
tests/      Streamlit smoke test
```

## Dashboard previews

| Executive Overview | Product Comparison |
|---|---|
| ![Executive Overview](previews/01_executive_overview.png) | ![Product Comparison](previews/02_product_comparison.png) |

| Campaign Performance | Investment Simulator |
|---|---|
| ![Campaign Performance](previews/03_campaign_performance.png) | ![Investment Simulator](previews/04_investment_simulator.png) |

| Forecast | Alerts |
|---|---|
| ![Forecast](previews/05_forecast.png) | ![Alerts](previews/06_alerts.png) |

![AI Insights](previews/07_ai_insights.png)

## Method notes
* **Elasticity.** Poisson regression of daily conversions on log ad spend with campaign by month fixed effects, so
  seasonality and budget planning do not bias the estimate. Fitted values are about 0.66 to 0.71 (true value in the
  generator: 0.70), which means each extra dollar returns a bit less than the one before.
* **Monte Carlo.** Samples elasticity uncertainty, scenario demand level and month to month volatility. Scenarios
  shift the demand level (0.85, 1.00, 1.10) and the elasticity (minus 0.05, 0, plus 0.03).
* **Forecast.** OLS on log values with a linear trend, one annual harmonic and a November and December holiday effect.
  Kept small on purpose because there are only 18 complete months.
* **Alerts.** Each week is compared with the mean of the previous 8 weeks; an alert needs a drop of 25% or more and a
  z score of -2 or lower. A simple rule then suggests the likely driver.

## Limitations
Synthetic data cannot capture real customer behavior, brand effects, competition or lifetime value. Before investing,
replace the generator with Sapphire's real campaign exports (same columns) and rerun the pipeline; every downstream
step, including Power BI, works unchanged.

Author: Camilo Gualteros · Data Analyst / Analytics Engineer
