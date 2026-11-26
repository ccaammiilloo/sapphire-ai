"""Data driven insights and the AI assistant logic (shared by the pipeline and Streamlit).

If OPENAI_API_KEY is set, questions go to the OpenAI API together with a compact,
factual summary of the warehouse. Without a key, a deterministic rules engine answers
from the same numbers, so the demo always works offline.
"""
import os

import duckdb
import pandas as pd

from config import DB_PATH, DISCLAIMER


def load_context(db_path=DB_PATH) -> dict:
    con = duckdb.connect(str(db_path), read_only=True)
    q = lambda s: con.execute(s).df()
    ctx = {
        "kpi": q("SELECT * FROM v_kpi_product ORDER BY roi DESC"),
        "channel": q("SELECT * FROM v_kpi_product_channel"),
        "campaigns": q("SELECT * FROM v_campaign_performance ORDER BY roi DESC"),
        "monthly": q("SELECT * FROM v_monthly_product ORDER BY month_start"),
        "curves": q("SELECT * FROM sim_response_curves"),
        "scenarios": q("SELECT * FROM sim_scenarios"),
        "allocation": q("SELECT * FROM sim_allocation"),
        "rec": q("SELECT * FROM sim_recommendation"),
        "forecast_acc": q("SELECT * FROM forecast_accuracy"),
        "forecast": q("SELECT * FROM forecast_monthly"),
        "alerts": q("SELECT * FROM fact_alerts ORDER BY week_start"),
        "period": q("SELECT MIN(date) AS start, MAX(date) AS finish FROM fact_campaign_daily"),
    }
    con.close()
    return ctx


def _money(x):
    return f"${x:,.0f}"


def key_insights(ctx) -> pd.DataFrame:
    k, rec, sc = ctx["kpi"], ctx["rec"].iloc[0], ctx["scenarios"]
    win = k.iloc[0]
    rows = []
    rows.append(("Which product", f"{win.product_name} has the strongest economics",
                 f"Over the full period it returned {win.roas:.2f}x ROAS and {win.roi:.0%} ROI on ad spend "
                 f"(contribution after COGS, returns and shipping), with CAC of {_money(win.cac)}. "
                 f"Next best: {k.iloc[1].product_name} at {k.iloc[1].roi:.0%} ROI and "
                 f"{k.iloc[2].product_name} at {k.iloc[2].roi:.0%}."))
    rows.append(("How much", f"Invest about {_money(rec.recommended_monthly_budget)} per month in {rec.recommended_product}",
                 f"That is {_money(rec.total_investment)} over {int(rec.horizon_months)} months. It is the most profitable level "
                 f"inside two guardrails: no more than 2x current spend in one step, and at least an 80% chance of profit "
                 f"in the conservative case."))
    for s in ["Conservative", "Base", "Optimistic"]:
        r = sc[(sc.product_name == rec.recommended_product) & (sc.scenario == s)].iloc[0]
        rows.append(("Expected return", f"{s} scenario: median ROI {r.roi_p50:.0%}",
                     f"80% range {r.roi_p10:.0%} to {r.roi_p90:.0%}; median contribution profit "
                     f"{_money(r.profit_p50)} over {int(r.horizon_months)} months; chance of profit {r.prob_profit:.0%}."))
    ch = ctx["channel"]
    best_ch = ch[ch.product_name == rec.recommended_product].sort_values("roi", ascending=False)
    paid = best_ch[best_ch.channel_name != "Email"]
    rows.append(("Channels", f"Best paid channel for {rec.recommended_product}: {paid.iloc[0].channel_name}",
                 f"{paid.iloc[0].channel_name} returned {paid.iloc[0].roas:.2f}x ROAS; the weakest paid channel was "
                 f"{paid.iloc[-1].channel_name} at {paid.iloc[-1].roas:.2f}x. Email is the most efficient channel for every "
                 f"product but has limited scale."))
    coffee = k[k.category == "Coffee"]
    if not coffee.empty and coffee.iloc[0].roi < 0.5:
        rows.append(("Risk", "Coffee is a thin margin play on paid media",
                     f"Coffee ROI is {coffee.iloc[0].roi:.0%}. Paid social for coffee barely breaks even, so keep it to "
                     f"email and search, or treat it as a subscription and measure lifetime value."))
    fa = ctx["forecast_acc"]
    fs = fa[fa.metric.str.startswith("Sales")].sort_values("growth_vs_last_6m", ascending=False)
    for r in fs.itertuples():
        rows.append(("Forecast", f"{r.product_name}: next 6 months sales {r.growth_vs_last_6m:+.0%} vs last 6",
                     f"Forecast {_money(r.next_6m_forecast)} vs {_money(r.last_6m_actual)} actual; underlying trend "
                     f"{r.monthly_trend_pct:+.1%} per month; holdout error (MAPE) {r.mape:.0%}."))
    al = ctx["alerts"]
    if not al.empty:
        last = al[al.week_start == al.week_start.max()]
        for r in last.sort_values("pct_vs_baseline").drop_duplicates(["product_name", "channel_name"]).itertuples():
            rows.append(("Alert", f"{r.severity}: {r.product_name} on {r.channel_name}, {r.metric} {r.pct_vs_baseline:+.0%}",
                         f"Week of {pd.Timestamp(r.week_start):%b %d, %Y}. {r.likely_driver}."))
    df = pd.DataFrame(rows, columns=["category", "headline", "detail"])
    df.insert(0, "insight_id", range(1, len(df) + 1))
    return df


def context_summary(ctx) -> str:
    """Compact factual summary passed to the LLM."""
    ins = key_insights(ctx)
    k = ctx["kpi"][["product_name", "ad_spend", "net_revenue", "roas", "roi", "cac", "cvr", "ctr"]].round(3)
    ch = ctx["channel"][["product_name", "channel_name", "roas", "roi", "cac"]].round(2)
    p = ctx["period"].iloc[0]
    return (f"Data period: {p.start} to {p.finish}. {DISCLAIMER}\n\nProduct KPIs:\n{k.to_string(index=False)}\n\n"
            f"Channel KPIs:\n{ch.to_string(index=False)}\n\nKey insights:\n" +
            "\n".join(f"- {r.headline}. {r.detail}" for r in ins.itertuples()))


def rule_answer(question: str, ctx) -> str:
    q = question.lower()
    ins = key_insights(ctx)
    pick = lambda cat: "\n".join(f"- **{r.headline}.** {r.detail}" for r in ins[ins.category == cat].itertuples())
    rec = ctx["rec"].iloc[0]
    if ("how much" in q or "budget" in q) and any(w in q for w in ["which", "what product", "invest in"]):
        body = pick("Which product") + "\n" + pick("How much") + "\n" + pick("Expected return")
    elif any(w in q for w in ["alert", "drop", "problem", "issue", "wrong", "anomal"]):
        body = pick("Alert") or "No alerts in the latest week."
    elif any(w in q for w in ["forecast", "predict", "future", "next month", "trend", "engagement"]):
        body = pick("Forecast")
    elif any(w in q for w in ["how much", "budget", "spend", "allocate", "allocation"]):
        al = ctx["allocation"]
        lines = [pick("How much"), "", "Suggested split of a $100,000 monthly budget (base scenario):"]
        for r in al[al.total_monthly_budget == 100_000].itertuples():
            lines.append(f"- {r.product_name}: {_money(r.allocated_budget)} ({r.share:.0%})")
        body = "\n".join(lines)
    elif any(w in q for w in ["roi", "return", "scenario", "risk", "profit"]):
        body = pick("Expected return") + "\n" + pick("Risk")
    elif any(w in q for w in ["channel", "meta", "google", "tiktok", "instagram", "email"]):
        ch = ctx["channel"].sort_values(["product_name", "roas"], ascending=[True, False])
        body = pick("Channels") + "\n\n" + "\n".join(
            f"- {r.product_name} / {r.channel_name}: ROAS {r.roas:.2f}x, CAC {_money(r.cac)}" for r in ch.itertuples())
    elif any(w in q for w in ["coffee", "jewel", "lens", "compare", "which", "best", "invest", "product"]):
        k = ctx["kpi"]
        body = pick("Which product") + "\n\n" + "\n".join(
            f"- {r.product_name}: revenue {_money(r.net_revenue)}, ROAS {r.roas:.2f}x, ROI {r.roi:.0%}, CAC {_money(r.cac)}"
            for r in k.itertuples())
    else:
        body = (f"Short answer: invest in **{rec.recommended_product}**, about {_money(rec.recommended_monthly_budget)} "
                f"per month for {int(rec.horizon_months)} months.\n\n" + pick("Expected return") +
                "\n\nTry asking about budget, scenarios, channels, the forecast or this week's alerts.")
    return body + f"\n\n_{DISCLAIMER}_"


SYSTEM_PROMPT = ("You are Sapphire AI, a concise marketing analytics advisor for Sapphire Magazine. "
                 "Answer only from the data summary provided. Use specific numbers, give a clear recommendation "
                 "and one or two next steps. Always remind the reader the data is simulated.")


def ask(question: str, ctx, history=None) -> tuple[str, str]:
    """Return (answer, engine)."""
    key = os.getenv("OPENAI_API_KEY")
    if key:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=key)
            msgs = [{"role": "system", "content": SYSTEM_PROMPT + "\n\nDATA SUMMARY:\n" + context_summary(ctx)}]
            msgs += (history or [])[-6:]
            msgs.append({"role": "user", "content": question})
            resp = client.chat.completions.create(model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                                                  messages=msgs, temperature=0.2)
            return resp.choices[0].message.content, "OpenAI " + os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        except Exception as e:  # fall back gracefully
            return rule_answer(question, ctx) + f"\n\n(OpenAI call failed: {e}. Showing the offline answer.)", "Offline rules"
    return rule_answer(question, ctx), "Offline rules (no OPENAI_API_KEY)"


if __name__ == "__main__":
    c = load_context()
    print(key_insights(c).to_string())
    print(ask("Which product should we invest in and how much?", c)[0])
