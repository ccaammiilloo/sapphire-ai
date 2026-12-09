"""Render PNG mockups of the Power BI pages from the real synthetic data."""
import textwrap

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

from config import DB_PATH, DISCLAIMER, PREVIEW_DIR

IVORY, NAVY, GOLD, WINE, INK, GREY, LINE = "#F7F3EC", "#0F2A5C", "#B8935A", "#7A1F3D", "#1B1B1B", "#6B6B6B", "#E4DCCD"
PCOL = {"Luxury Replacement Lenses": "#0F52BA", "Sapphire Fine Jewelry": GOLD, "Sapphire Reserve Coffee": "#6F4E37"}
SHORT = {"Luxury Replacement Lenses": "Lenses", "Sapphire Fine Jewelry": "Jewelry", "Sapphire Reserve Coffee": "Coffee"}
plt.rcParams.update({"font.family": "DejaVu Serif", "axes.edgecolor": LINE, "axes.labelcolor": GREY,
                     "xtick.color": GREY, "ytick.color": GREY, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlesize": 12,
                     "axes.titlecolor": NAVY, "axes.titlelocation": "left", "font.size": 10})
money = mtick.FuncFormatter(lambda x, _: f"${x/1e6:.1f}M" if abs(x) >= 1e6 else f"${x/1e3:.0f}K")


def page(title, subtitle, n):
    fig = plt.figure(figsize=(16, 9), dpi=110, facecolor=IVORY)
    fig.add_artist(plt.Rectangle((0, 0.915), 1, 0.085, color=NAVY, transform=fig.transFigure))
    fig.text(0.02, 0.962, "SAPPHIRE AI", color=GOLD, fontsize=11, weight="bold", va="center")
    fig.text(0.02, 0.932, "Product Intelligence Dashboard", color="white", fontsize=9, va="center")
    fig.text(0.22, 0.952, title, color="white", fontsize=20, va="center")
    fig.text(0.98, 0.952, f"Page {n} of 7", color=GOLD, fontsize=10, va="center", ha="right")
    fig.text(0.22, 0.93, subtitle, color="#C9D3E6", fontsize=9.5, va="center")
    fig.text(0.02, 0.012, DISCLAIMER, color=WINE, fontsize=8.5, style="italic")
    return fig


def card(fig, x, y, w, h, label, value, sub="", vcolor=NAVY):
    ax = fig.add_axes([x, y, w, h]); ax.set_axis_off()
    ax.add_patch(plt.Rectangle((0, 0), 1, 1, color="white", transform=ax.transAxes))
    ax.add_patch(plt.Rectangle((0, 0.94), 1, 0.06, color=GOLD, transform=ax.transAxes))
    ax.text(0.06, 0.72, label.upper(), color=GREY, fontsize=8.5, transform=ax.transAxes)
    ax.text(0.06, 0.33, value, color=vcolor, fontsize=19, weight="bold", transform=ax.transAxes)
    ax.text(0.06, 0.1, sub, color=GREY, fontsize=8, transform=ax.transAxes)


def panel(fig, rect):
    ax = fig.add_axes(rect); ax.set_facecolor("white"); return ax


def main():
    PREVIEW_DIR.mkdir(exist_ok=True)
    con = duckdb.connect(str(DB_PATH), read_only=True)
    q = lambda s: con.execute(s).df()
    kpi = q("SELECT * FROM v_kpi_product ORDER BY roi DESC")
    mon = q("SELECT * FROM v_monthly_product ORDER BY month_start")
    mon = mon[mon.days_in_data >= 28]
    ch = q("SELECT * FROM v_kpi_product_channel")
    camp = q("SELECT * FROM v_campaign_performance ORDER BY roi DESC")
    rec = q("SELECT * FROM sim_recommendation").iloc[0]
    scen = q("SELECT * FROM sim_scenarios")
    grid = q("SELECT * FROM sim_budget_curve")
    alloc = q("SELECT * FROM sim_allocation")
    fc = q("SELECT * FROM forecast_monthly ORDER BY month_start")
    fca = q("SELECT * FROM forecast_accuracy")
    alerts = q("SELECT * FROM fact_alerts ORDER BY week_start")
    ins = q("SELECT * FROM ai_insights ORDER BY insight_id")
    series = q("SELECT * FROM v_alert_series")
    tot = kpi[["ad_spend", "net_revenue", "contribution_profit", "conversions"]].sum()
    out = []

    # 1. Executive overview
    fig = page("Executive Overview", "Which product should Sapphire Magazine invest in, how much, and what return to expect", 1)
    cards = [("Net revenue", f"${tot.net_revenue/1e6:.2f}M", "May 2025 to Nov 2026"),
             ("Ad spend", f"${tot.ad_spend/1e6:.2f}M", "5 channels, 30 campaigns"),
             ("Blended ROAS", f"{tot.net_revenue/tot.ad_spend:.2f}x", "net revenue / ad spend"),
             ("ROI on ad spend", f"{tot.contribution_profit/tot.ad_spend:.0%}", "contribution / ad spend"),
             ("Recommended", SHORT[rec.recommended_product], f"${rec.recommended_monthly_budget/1e3:.0f}K per month", WINE),
             ("Base case ROI", f"{rec.roi_p50_base:.0%}", f"range {rec.roi_p10_base:.0%} to {rec.roi_p90_base:.0%}", WINE)]
    for i, c in enumerate(cards):
        card(fig, 0.02 + i * 0.163, 0.76, 0.15, 0.13, *c)
    ax = panel(fig, [0.05, 0.1, 0.55, 0.58])
    for p, g in mon.groupby("product_name"):
        ax.plot(pd.to_datetime(g.month_start), g.net_revenue, color=PCOL[p], lw=2.4, label=SHORT[p], marker="o", ms=3)
    ax.yaxis.set_major_formatter(money); ax.set_title("Monthly net revenue by product"); ax.legend(frameon=False)
    ax2 = panel(fig, [0.66, 0.1, 0.31, 0.58])
    k = kpi.sort_values("roi")
    bars = ax2.barh([SHORT[p] for p in k.product_name], k.roi, color=[PCOL[p] for p in k.product_name])
    ax2.xaxis.set_major_formatter(mtick.PercentFormatter(1.0)); ax2.set_title("ROI on ad spend by product")
    for b, v, r in zip(bars, k.roi, k.roas):
        ax2.text(b.get_width() + 0.03, b.get_y() + b.get_height() / 2, f"{v:.0%}  ({r:.2f}x ROAS)", va="center", color=INK)
    ax2.set_xlim(0, k.roi.max() * 1.6)
    out.append(("01_executive_overview.png", fig))

    # 2. Product comparison
    fig = page("Product Comparison", "Coffee vs jewelry vs luxury replacement lenses on the metrics that matter", 2)
    metrics = [("roas", "ROAS", "{:.2f}x"), ("cac", "CAC", "${:.0f}"), ("cvr", "Conversion rate", "{:.2%}"),
               ("aov_net", "Net AOV", "${:.0f}"), ("roi", "ROI", "{:.0%}"), ("return_rate", "Return rate", "{:.1%}")]
    for i, (col, lab, f) in enumerate(metrics):
        ax = panel(fig, [0.05 + (i % 3) * 0.32, 0.53 - (i // 3) * 0.41, 0.26, 0.31])
        ax.bar([SHORT[p] for p in kpi.product_name], kpi[col], color=[PCOL[p] for p in kpi.product_name], width=0.55)
        for x, v in enumerate(kpi[col]):
            ax.text(x, v, f.format(v), ha="center", va="bottom", color=INK, fontsize=10)
        ax.set_title(lab); ax.set_yticks([])
    out.append(("02_product_comparison.png", fig))

    # 3. Campaign performance
    fig = page("Campaign Performance", "Channel efficiency and the best and worst campaigns", 3)
    ax = panel(fig, [0.09, 0.12, 0.33, 0.72])
    pv = ch.pivot(index="channel_name", columns="product_name", values="roas")
    im = ax.imshow(pv.values, cmap="YlOrBr", aspect="auto")
    ax.set_xticks(range(len(pv.columns)), [SHORT[c] for c in pv.columns]); ax.set_yticks(range(len(pv.index)), pv.index)
    for i in range(pv.shape[0]):
        for j in range(pv.shape[1]):
            v = pv.values[i, j]
            ax.text(j, i, f"{v:.2f}x", ha="center", va="center", fontsize=11,
                    color="white" if v > np.nanpercentile(pv.values, 80) else INK)
    ax.set_title("ROAS by channel and product")
    ax = panel(fig, [0.64, 0.12, 0.33, 0.72])
    top = pd.concat([camp.head(6), camp.tail(6)])
    ax.barh(top.campaign_name[::-1], top.roi[::-1], color=[WINE if v < 0.3 else NAVY for v in top.roi[::-1]])
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(1.0)); ax.set_title("Top 6 and bottom 6 campaigns by ROI")
    ax.tick_params(axis="y", labelsize=8.5)
    out.append(("03_campaign_performance.png", fig))

    # 4. Investment simulator
    fig = page("Investment Simulator", "Monte Carlo (10,000 draws, 6 month horizon) with what if budget and scenario", 4)
    r = scen[scen.product_name == rec.recommended_product].set_index("scenario")
    for i, s in enumerate(["Conservative", "Base", "Optimistic"]):
        card(fig, 0.02 + i * 0.163, 0.76, 0.15, 0.13, f"{s} ROI", f"{r.loc[s].roi_p50:.0%}",
             f"80% range {r.loc[s].roi_p10:.0%} to {r.loc[s].roi_p90:.0%}", [WINE, NAVY, "#2E7D4F"][i])
    card(fig, 0.509, 0.76, 0.15, 0.13, "Monthly budget", f"${rec.recommended_monthly_budget/1e3:.0f}K", SHORT[rec.recommended_product])
    card(fig, 0.672, 0.76, 0.15, 0.13, "6 month investment", f"${rec.total_investment/1e3:.0f}K", "recommended")
    card(fig, 0.835, 0.76, 0.145, 0.13, "Base profit (P50)", f"${r.loc['Base'].profit_p50/1e3:.0f}K", "contribution, 6 months")
    ax = panel(fig, [0.05, 0.1, 0.5, 0.58])
    g = grid[grid.product_name == rec.recommended_product]
    for s, c in [("Conservative", WINE), ("Base", NAVY), ("Optimistic", "#2E7D4F")]:
        gg = g[g.scenario == s]
        ax.plot(gg.monthly_budget, gg.profit_p50, color=c, lw=2.2, label=s)
        ax.fill_between(gg.monthly_budget, gg.profit_p10, gg.profit_p90, color=c, alpha=0.10)
    ax.axvline(rec.recommended_monthly_budget, color=GOLD, ls="--"); ax.axhline(0, color=GREY, lw=0.8)
    ax.text(rec.recommended_monthly_budget, ax.get_ylim()[1] * 0.92, "  recommended", color=GOLD)
    ax.xaxis.set_major_formatter(money); ax.yaxis.set_major_formatter(money); ax.legend(frameon=False)
    ax.set_xlabel("Monthly ad budget"); ax.set_title(f"{SHORT[rec.recommended_product]}: 6 month profit vs monthly budget (P10 to P90 band)")
    ax = panel(fig, [0.62, 0.1, 0.35, 0.58])
    piv = alloc.pivot(index="total_monthly_budget", columns="product_name", values="allocated_budget")
    bottom = np.zeros(len(piv))
    for p in ["Luxury Replacement Lenses", "Sapphire Fine Jewelry", "Sapphire Reserve Coffee", "Reserve (unallocated)"]:
        if p in piv:
            ax.bar([f"${t/1e3:.0f}K" for t in piv.index], piv[p], bottom=bottom, color=PCOL.get(p, LINE), label=SHORT.get(p, "Reserve"))
            bottom += piv[p].values
    ax.yaxis.set_major_formatter(money); ax.legend(frameon=False, fontsize=8)
    ax.set_title("Optimal split of a total monthly budget"); ax.set_xlabel("Total monthly budget")
    out.append(("04_investment_simulator.png", fig))

    # 5. Forecast
    fig = page("Sales and Engagement Forecast", "Trend plus annual seasonality, 6 months ahead with 80% and 95% bands", 5)
    for i, metric in enumerate(["Sales (net revenue)", "Engagement (clicks)"]):
        for j, p in enumerate(PCOL):
            ax = panel(fig, [0.05 + j * 0.32, 0.5 - i * 0.4, 0.27, 0.32])
            g = fc[(fc["product_name"] == p) & (fc["metric"] == metric)]
            a, f = g[~g.is_future], g[g.is_future]
            ax.plot(pd.to_datetime(a.month_start), a.actual, color=PCOL[p], lw=2, marker="o", ms=3, label="Actual")
            fx = pd.to_datetime(pd.concat([a.month_start.tail(1), f.month_start]))
            fy = np.r_[a.actual.tail(1).values, f.forecast.values]
            ax.plot(fx, fy, color=PCOL[p], lw=2, ls="--", label="Forecast")
            ax.fill_between(pd.to_datetime(f.month_start), f.lower_95, f.upper_95, color=PCOL[p], alpha=0.10)
            ax.fill_between(pd.to_datetime(f.month_start), f.lower_80, f.upper_80, color=PCOL[p], alpha=0.20)
            if metric.startswith("Sales"):
                ax.yaxis.set_major_formatter(money)
            else:
                ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"{x/1e3:.0f}K"))
            acc = fca[(fca["product_name"] == p) & (fca["metric"] == metric)].iloc[0]
            ax.set_title(f"{SHORT[p]} · {metric.split(' (')[0]}  (next 6m {acc.growth_vs_last_6m:+.0%}, MAPE {acc.mape:.0%})", fontsize=10.5)
            ax.tick_params(axis="x", labelsize=7.5, rotation=30)
    out.append(("05_forecast.png", fig))

    # 6. Alerts
    fig = page("Automatic Alerts", "Weekly drops vs the 8 week baseline (change of 25% or more and z score of -2 or lower)", 6)
    last_wk = alerts.week_start.max()
    latest = alerts[alerts.week_start == last_wk]
    card(fig, 0.02, 0.76, 0.15, 0.13, "Alerts this week", f"{len(latest)}", f"week of {pd.Timestamp(last_wk):%b %d, %Y}", WINE)
    card(fig, 0.183, 0.76, 0.15, 0.13, "High severity", f"{(latest.severity == 'High').sum()}", "needs action today", WINE)
    card(fig, 0.346, 0.76, 0.15, 0.13, "Alerts, last 12 weeks", f"{(pd.to_datetime(alerts.week_start) > pd.Timestamp(last_wk) - pd.Timedelta(weeks=12)).sum()}", "all products and channels")
    ax = panel(fig, [0.02, 0.07, 0.48, 0.62]); ax.set_axis_off()
    ax.set_title("This week's alerts", loc="left")
    cols = ["Severity", "Product / channel", "Metric", "Change", "Likely driver"]
    xs = [0.0, 0.11, 0.42, 0.6, 0.7]
    for x, c in zip(xs, cols):
        ax.text(x, 0.95, c, weight="bold", color=NAVY, fontsize=9)
    for i, rr in enumerate(latest.sort_values("pct_vs_baseline").itertuples()):
        y = 0.86 - i * 0.12
        ax.text(0.0, y, rr.severity, color=WINE if rr.severity == "High" else GOLD, weight="bold", fontsize=9)
        ax.text(0.11, y, f"{SHORT[rr.product_name]} / {rr.channel_name}", fontsize=9)
        ax.text(0.42, y, rr.metric, fontsize=9)
        ax.text(0.6, y, f"{rr.pct_vs_baseline:+.0%}", color=WINE, fontsize=9)
        ax.text(0.7, y, "\n".join(textwrap.wrap(rr.likely_driver.split(" (")[0], 24)), fontsize=8, va="top")
    sel = latest.sort_values("pct_vs_baseline").iloc[0]
    s = series[(series.product_name == sel.product_name) & (series.channel_name == sel.channel_name)].sort_values("week_start").tail(20)
    col = {"Revenue": "revenue", "Conversions": "conversions", "Conversion rate": "conversion_rate", "ROAS": "roas", "CTR": "ctr"}[sel.metric]
    ax = panel(fig, [0.56, 0.42, 0.41, 0.3])
    ax.plot(pd.to_datetime(s.week_start), s[col], color=NAVY, marker="o", ms=3)
    ax.plot(pd.to_datetime(s.week_start), s[col].shift(1).rolling(8).mean(), color=GOLD, ls="--", label="8 week baseline")
    ax.scatter([pd.Timestamp(last_wk)], [s[col].iloc[-1]], color=WINE, s=80, zorder=5, label="alert")
    ax.legend(frameon=False, fontsize=8); ax.set_title(f"{SHORT[sel.product_name]} / {sel.channel_name}: weekly {sel.metric}")
    ax.tick_params(axis="x", labelsize=7.5, rotation=20)
    ax = panel(fig, [0.56, 0.07, 0.41, 0.27])
    wk = alerts.assign(week=pd.to_datetime(alerts.week_start)).groupby(["week", "severity"]).size().unstack(fill_value=0).tail(26)
    ax.bar(wk.index, wk.get("Medium", 0), width=5, color=GOLD, label="Medium")
    ax.bar(wk.index, wk.get("High", 0), width=5, bottom=wk.get("Medium", 0), color=WINE, label="High")
    ax.legend(frameon=False, fontsize=8); ax.set_title("Alerts per week, last 26 weeks"); ax.tick_params(axis="x", labelsize=7.5, rotation=20)
    out.append(("06_alerts.png", fig))

    # 7. AI insights
    fig = page("AI Insights", "Generated from the data by the Sapphire AI assistant (offline rules engine; OpenAI when a key is set)", 7)
    ax = fig.add_axes([0.03, 0.05, 0.94, 0.84]); ax.set_axis_off()
    cats = {"Which product": NAVY, "How much": NAVY, "Expected return": "#2E7D4F", "Channels": GOLD,
            "Risk": WINE, "Forecast": "#0F52BA", "Alert": WINE}
    y = 0.97
    for rr in ins.itertuples():
        ax.add_patch(plt.Rectangle((0, y - 0.055), 0.006, 0.05, color=cats.get(rr.category, GREY), transform=ax.transAxes))
        ax.text(0.015, y - 0.012, rr.category.upper(), fontsize=7.5, color=GREY, transform=ax.transAxes)
        ax.text(0.12, y - 0.012, rr.headline.replace("$", r"\$"), fontsize=10.5, weight="bold", color=INK, transform=ax.transAxes)
        ax.text(0.12, y - 0.04, textwrap.shorten(rr.detail, 190).replace("$", r"\$"), fontsize=8.5, color=GREY, transform=ax.transAxes)
        y -= 0.074
    out.append(("07_ai_insights.png", fig))

    for name, f in out:
        f.savefig(PREVIEW_DIR / name, facecolor=IVORY)
        plt.close(f)
        print(f"  docs/mockups/{name}")
    con.close()


if __name__ == "__main__":
    main()
