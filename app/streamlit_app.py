"""Sapphire AI: AI assistant, investment simulator, forecast and alerts (Streamlit).

Run:  streamlit run app/streamlit_app.py
Optional: export OPENAI_API_KEY=...  (and OPENAI_MODEL, default gpt-4o-mini)
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from config import DB_PATH, DISCLAIMER  # noqa: E402
from insights import ask, key_insights, load_context  # noqa: E402

NAVY, GOLD, WINE, IVORY = "#0F2A5C", "#B8935A", "#7A1F3D", "#F7F3EC"
PCOL = {"Luxury Replacement Lenses": "#0F52BA", "Sapphire Fine Jewelry": GOLD, "Sapphire Reserve Coffee": "#6F4E37"}
SCEN = {"Conservative": (0.85, -0.05), "Base": (1.0, 0.0), "Optimistic": (1.10, 0.03)}

st.set_page_config(page_title="Sapphire AI", page_icon="💎", layout="wide")
st.markdown(f"""<style>
.stApp {{background:{IVORY};}}
h1, h2, h3 {{font-family: Georgia, serif; color:{NAVY};}}
div[data-testid="stMetricValue"] {{color:{NAVY}; font-family: Georgia, serif;}}
.disclaimer {{color:{WINE}; font-size:0.85rem; font-style:italic;}}
</style>""", unsafe_allow_html=True)

if not DB_PATH.exists():
    st.error("Database not found. Run `python src/run_pipeline.py` first.")
    st.stop()


@st.cache_data
def ctx():
    return load_context()


C = ctx()
rec = C["rec"].iloc[0]
st.markdown(f"<p style='letter-spacing:4px;color:{GOLD};margin-bottom:0'>SAPPHIRE AI</p>", unsafe_allow_html=True)
st.title("Product Intelligence Assistant")
st.markdown(f"<p class='disclaimer'>{DISCLAIMER}</p>", unsafe_allow_html=True)

tabs = st.tabs(["Overview", "AI Assistant", "Investment Simulator", "Forecast", "Alerts"])

# Overview
with tabs[0]:
    k = C["kpi"]
    cols = st.columns(4)
    cols[0].metric("Recommended product", rec.recommended_product.replace("Luxury Replacement ", ""))
    cols[1].metric("Monthly budget", f"${rec.recommended_monthly_budget:,.0f}")
    cols[2].metric("Base case ROI (6 months)", f"{rec.roi_p50_base:.0%}",
                   f"{rec.roi_p10_base:.0%} to {rec.roi_p90_base:.0%}")
    cols[3].metric("Conservative ROI", f"{rec.roi_p50_conservative:.0%}")
    show = k[["product_name", "net_revenue", "ad_spend", "roas", "roi", "cac", "cvr", "aov_net"]].rename(columns={
        "product_name": "Product", "net_revenue": "Net revenue", "ad_spend": "Ad spend", "roas": "ROAS",
        "roi": "ROI", "cac": "CAC", "cvr": "Conversion rate", "aov_net": "Net AOV"})
    st.dataframe(show.style.format({"Net revenue": "${:,.0f}", "Ad spend": "${:,.0f}", "ROAS": "{:.2f}x",
                                    "ROI": "{:.0%}", "CAC": "${:,.0f}", "Conversion rate": "{:.2%}",
                                    "Net AOV": "${:,.0f}"}), hide_index=True, width="stretch")
    m = C["monthly"]
    fig = go.Figure()
    for p, g in m.groupby("product_name"):
        fig.add_scatter(x=g.month_start, y=g.net_revenue, name=p, line=dict(color=PCOL[p], width=3))
    fig.update_layout(title="Monthly net revenue", paper_bgcolor=IVORY, plot_bgcolor="white", height=380)
    st.plotly_chart(fig, width="stretch")
    st.subheader("Key insights")
    for r in key_insights(C).itertuples():
        st.markdown(f"**{r.category}: {r.headline}.** {r.detail}")

# AI assistant
with tabs[1]:
    engine = "OpenAI" if os.getenv("OPENAI_API_KEY") else "Offline rules engine (set OPENAI_API_KEY to use OpenAI)"
    st.caption(f"Engine: {engine}")
    if "chat" not in st.session_state:
        st.session_state.chat = []
    examples = ["Which product should we invest in and how much?", "What ROI can we expect in each scenario?",
                "Which channels work best?", "What does the forecast say?", "Any alerts this week?"]
    ex_cols = st.columns(len(examples))
    clicked = None
    for c, e in zip(ex_cols, examples):
        if c.button(e, width="stretch"):
            clicked = e
    for msg in st.session_state.chat:
        st.chat_message(msg["role"]).markdown(msg["content"])
    question = st.chat_input("Ask Sapphire AI about products, budget, ROI, channels, forecast or alerts") or clicked
    if question:
        st.chat_message("user").markdown(question)
        answer, used = ask(question, C, st.session_state.chat)
        st.chat_message("assistant").markdown(answer + f"\n\n<small>Engine: {used}</small>", unsafe_allow_html=True)
        st.session_state.chat += [{"role": "user", "content": question}, {"role": "assistant", "content": answer}]

# Investment simulator
with tabs[2]:
    curves = C["curves"].set_index("product_name")
    st.markdown("Move the sliders to set a monthly budget per product. The simulator runs a Monte Carlo "
                "using each product's fitted response curve (diminishing returns) and contribution margin.")
    left, right = st.columns([1, 2])
    with left:
        scenario = st.radio("Scenario", list(SCEN), index=1, horizontal=True)
        months = st.slider("Horizon (months)", 3, 12, 6)
        budgets = {}
        for p in curves.index:
            default = float(rec.recommended_monthly_budget) if p == rec.recommended_product else float(
                round(curves.loc[p, "current_monthly_spend"] / 1000) * 1000)
            budgets[p] = st.slider(f"{p} ($/month)", 0, 150_000, int(default), step=1_000)
    rng = np.random.default_rng(7)
    lvl, bshift = SCEN[scenario]
    rows, total_profit_draws = [], 0
    for p, b in budgets.items():
        c = curves.loc[p]
        if b <= 0:
            rows.append(dict(Product=p, Budget=0, Revenue=0, Profit=0, ROI=np.nan, ROI_P10=np.nan, ROI_P90=np.nan))
            continue
        n = 4000
        beta = np.clip(rng.normal(c.beta + bshift, c.beta_se, n), 0.2, 0.95)
        level = lvl * rng.lognormal(0, 0.06, n)
        shocks = rng.normal(0, c.monthly_sigma, (n, months))
        rev = (c.current_monthly_revenue * level * (b / c.current_monthly_spend) ** beta)[:, None] * np.exp(
            shocks - c.monthly_sigma ** 2 / 2)
        rev = rev.sum(axis=1)
        prof = c.contribution_margin * rev - b * months
        roi = prof / (b * months)
        total_profit_draws = total_profit_draws + prof
        rows.append(dict(Product=p, Budget=b, Revenue=np.median(rev), Profit=np.median(prof), ROI=np.median(roi),
                         ROI_P10=np.percentile(roi, 10), ROI_P90=np.percentile(roi, 90)))
    res = pd.DataFrame(rows)
    with right:
        spend = res.Budget.sum() * months
        tp = np.median(total_profit_draws) if spend else 0
        m1, m2, m3 = st.columns(3)
        m1.metric("Total investment", f"${spend:,.0f}")
        m2.metric("Median contribution profit", f"${tp:,.0f}")
        m3.metric("Portfolio ROI", f"{tp / spend:.0%}" if spend else "n/a")
        st.dataframe(res.style.format({"Budget": "${:,.0f}", "Revenue": "${:,.0f}", "Profit": "${:,.0f}",
                                       "ROI": "{:.0%}", "ROI_P10": "{:.0%}", "ROI_P90": "{:.0%}"}),
                     hide_index=True, width="stretch")
        if np.ndim(total_profit_draws):
            fig = go.Figure(go.Histogram(x=total_profit_draws, marker_color=NAVY, nbinsx=60))
            fig.add_vline(x=0, line_color=WINE)
            fig.update_layout(title=f"Distribution of total profit over {months} months ({scenario})",
                              paper_bgcolor=IVORY, plot_bgcolor="white", height=330)
            st.plotly_chart(fig, width="stretch")
            st.caption(f"Chance of profit: {(total_profit_draws > 0).mean():.0%}. "
                       f"Guardrail used for the recommendation: at most 2x current spend per product.")

# Forecast
with tabs[3]:
    fc = C["forecast"]
    metric = st.radio("Metric", fc.metric.unique().tolist(), horizontal=True)
    prod = st.selectbox("Product", list(PCOL))
    g = fc[(fc.product_name == prod) & (fc.metric == metric)].sort_values("month_start")
    a, f = g[~g.is_future], g[g.is_future]
    fig = go.Figure()
    fig.add_scatter(x=f.month_start, y=f.upper_95, line=dict(width=0), showlegend=False)
    fig.add_scatter(x=f.month_start, y=f.lower_95, fill="tonexty", line=dict(width=0), name="95% band",
                    fillcolor="rgba(15,42,92,0.10)")
    fig.add_scatter(x=f.month_start, y=f.upper_80, line=dict(width=0), showlegend=False)
    fig.add_scatter(x=f.month_start, y=f.lower_80, fill="tonexty", line=dict(width=0), name="80% band",
                    fillcolor="rgba(15,42,92,0.22)")
    fig.add_scatter(x=a.month_start, y=a.actual, name="Actual", line=dict(color=PCOL[prod], width=3))
    fig.add_scatter(x=a.month_start, y=a.fitted, name="Model fit", line=dict(color="grey", dash="dot"))
    fig.add_scatter(x=f.month_start, y=f.forecast, name="Forecast", line=dict(color=PCOL[prod], dash="dash", width=3))
    fig.update_layout(paper_bgcolor=IVORY, plot_bgcolor="white", height=420, title=f"{prod}: {metric}")
    st.plotly_chart(fig, width="stretch")
    acc = C["forecast_acc"]
    acc = acc[(acc.product_name == prod) & (acc.metric == metric)].iloc[0]
    c1, c2, c3 = st.columns(3)
    c1.metric("Next 6 months", f"{acc.next_6m_forecast:,.0f}", f"{acc.growth_vs_last_6m:+.0%} vs last 6")
    c2.metric("Trend per month", f"{acc.monthly_trend_pct:+.1%}")
    c3.metric("Holdout error (MAPE)", f"{acc.mape:.1%}")
    st.caption("Model: log linear trend, annual seasonality and a November and December holiday effect, fitted with statsmodels OLS.")

# Alerts
with tabs[4]:
    al = C["alerts"]
    last = al[al.week_start == al.week_start.max()]
    st.markdown(f"**{len(last)} alerts** in the week of {pd.Timestamp(al.week_start.max()):%b %d, %Y} "
                f"({(last.severity == 'High').sum()} high). Rule: at least 25% below the 8 week average and z score of -2 or lower.")
    st.dataframe(last[["severity", "product_name", "channel_name", "metric", "value", "baseline",
                       "pct_vs_baseline", "z_score", "likely_driver"]].style.format(
        {"value": "{:,.3f}", "baseline": "{:,.3f}", "pct_vs_baseline": "{:+.0%}", "z_score": "{:.1f}"}),
        hide_index=True, width="stretch")
    st.caption("Email delivery: `python src/alerts.py` writes a dry run email to outbox/. "
               "Add `--send` with SMTP_HOST, SMTP_USER, SMTP_PASSWORD and ALERT_TO set to deliver it.")
    with st.expander("Alert history"):
        st.dataframe(al, hide_index=True, width="stretch")
