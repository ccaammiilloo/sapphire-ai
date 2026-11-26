"""Investment simulator: response curves, Monte Carlo ROI scenarios and budget allocation.

Method
1. Estimate each product's spend elasticity (beta) with a Poisson regression of daily
   conversions on log(ad spend), using campaign by month fixed effects so seasonality
   and budget planning do not bias the estimate.
2. Calibrate a monthly response curve  revenue = a * spend^beta  to the trailing six
   complete months.
3. Monte Carlo (10,000 draws) over a six month horizon for three scenarios, sampling
   beta uncertainty, scenario demand level and month to month volatility.
4. Optimal budget per product solves marginal contribution = 1, and a greedy
   allocator splits any total budget across products by marginal profit.
5. The recommended budget is the most profitable level inside two guardrails:
   at most 2x current spend, and at least an 80% chance of profit in the
   conservative scenario.
"""
import duckdb
import numpy as np
import pandas as pd
import statsmodels.api as sm

from config import DB_PATH, SEED, write_table

HORIZON_MONTHS = 6
N_DRAWS = 10_000
SCENARIOS = {  # demand level multiplier on the response curve, beta shift
    "Conservative": (0.85, -0.05),
    "Base": (1.00, 0.00),
    "Optimistic": (1.10, 0.03),
}
BUDGET_GRID = np.arange(5_000, 150_001, 5_000)
MAX_SCALE_UP = 2.0          # guardrail: never more than double current spend in one step
MIN_PROB_PROFIT_CONS = 0.80  # guardrail: 80% chance of profit even in the conservative case


def estimate_elasticity(con, product_key):
    df = con.execute("""
        SELECT f.campaign_key, strftime(f.date, '%Y-%m') AS ym, f.conversions, f.ad_spend
        FROM fact_campaign_daily f WHERE product_key = ? AND ad_spend > 0
          AND f.date < DATE '2026-11-16'   -- exclude incident week
    """, [product_key]).df()
    df["fe"] = df.campaign_key.astype(str) + "_" + df.ym
    X = pd.get_dummies(df.fe, drop_first=False, dtype=float)
    X.insert(0, "log_spend", np.log(df.ad_spend))
    model = sm.GLM(df.conversions, X, family=sm.families.Poisson()).fit()
    return float(model.params["log_spend"]), float(model.bse["log_spend"])


def response_curves(con):
    prods = con.execute("SELECT product_key, product_name FROM dim_product ORDER BY product_key").df()
    monthly = con.execute("""
        SELECT product_name, month_start, ad_spend, net_revenue, days_in_data
        FROM v_monthly_product ORDER BY month_start""").df()
    complete = monthly[monthly.days_in_data >= 28]
    rows = []
    for _, p in prods.iterrows():
        beta, se = estimate_elasticity(con, int(p.product_key))
        m = complete[complete.product_name == p.product_name]
        t6 = m.tail(6)
        spend, rev = t6.ad_spend.mean(), t6.net_revenue.mean()
        a = rev / spend ** beta
        margin = con.execute("""
            SELECT SUM(gross_profit) / SUM(net_revenue) FROM fact_campaign_daily f
            JOIN dim_date d USING (date_key)
            WHERE product_key = ? AND d.month_start >= ? """, [int(p.product_key), t6.month_start.min()]).fetchall()[0][0]
        resid = np.log(m.net_revenue / (a * m.ad_spend ** beta))
        sigma = float(np.std(resid - resid.mean(), ddof=1))
        s_opt = (margin * a * beta) ** (1 / (1 - beta))
        rows.append(dict(product_name=p.product_name, beta=beta, beta_se=se, a=a,
                         contribution_margin=margin, monthly_sigma=sigma,
                         current_monthly_spend=spend, current_monthly_revenue=rev,
                         optimal_monthly_budget=s_opt))
    return pd.DataFrame(rows)


def monte_carlo(curve, budget, scenario, rng, n=N_DRAWS, months=HORIZON_MONTHS):
    lvl, bshift = SCENARIOS[scenario]
    beta = np.clip(rng.normal(curve.beta + bshift, curve.beta_se, n), 0.2, 0.95)
    shocks = rng.normal(0, curve.monthly_sigma, (n, months))
    # anchor the curve at current spend so beta uncertainty widens bands only when we move away from it
    level = lvl * rng.lognormal(0, 0.06, n)  # uncertainty around the scenario level itself
    revenue = (curve.current_monthly_revenue * level * (budget / curve.current_monthly_spend) ** beta)[:, None] * np.exp(shocks - curve.monthly_sigma ** 2 / 2)
    revenue = revenue.sum(axis=1)
    spend = budget * months
    profit = curve.contribution_margin * revenue - spend
    return revenue, profit, profit / spend


def allocate(curves, total, step=1_000):
    """Greedy marginal allocation of a monthly budget across products (base scenario).
    Each product is capped at MAX_SCALE_UP x current spend; money with no profitable
    home inside the guardrails is held in reserve."""
    alloc = {r.product_name: 0.0 for r in curves.itertuples()}
    cap = {r.product_name: r.current_monthly_spend * MAX_SCALE_UP for r in curves.itertuples()}
    def profit(r, s):
        return r.contribution_margin * r.a * s ** r.beta - s if s > 0 else 0.0
    for _ in range(int(total // step)):
        best, gain = None, -np.inf
        for r in curves.itertuples():
            if alloc[r.product_name] + step > cap[r.product_name]:
                continue
            g = profit(r, alloc[r.product_name] + step) - profit(r, alloc[r.product_name])
            if g > gain:
                best, gain = r.product_name, g
        if best is None or gain <= 0:
            break
        alloc[best] += step
    return alloc




def recommended_budget(c, rng):
    """Profit maximizing monthly budget inside the risk guardrails."""
    hi = min(c.optimal_monthly_budget, c.current_monthly_spend * MAX_SCALE_UP)
    candidates = np.arange(5_000, max(hi, 5_000) + 1, 1_000)
    best, best_profit = candidates[0], -np.inf
    for b in candidates:
        _, prof_c, _ = monte_carlo(c, b, "Conservative", rng, n=1_000)
        if (prof_c > 0).mean() < MIN_PROB_PROFIT_CONS:
            continue
        exp_profit = c.contribution_margin * c.a * b ** c.beta - b
        if exp_profit > best_profit:
            best, best_profit = b, exp_profit
    return float(best)


def main():
    rng = np.random.default_rng(SEED)
    con = duckdb.connect(str(DB_PATH))
    curves = response_curves(con)

    grid_rows, scen_rows = [], []
    for c in curves.itertuples():
        rec_budget = recommended_budget(c, rng)
        for scen in SCENARIOS:
            for b in BUDGET_GRID:
                rev, prof, roi = monte_carlo(c, b, scen, rng, n=2_000)
                grid_rows.append(dict(product_name=c.product_name, scenario=scen, monthly_budget=float(b),
                                      revenue_p50=np.median(rev), profit_p10=np.percentile(prof, 10),
                                      profit_p50=np.median(prof), profit_p90=np.percentile(prof, 90),
                                      roi_p10=np.percentile(roi, 10), roi_p50=np.median(roi),
                                      roi_p90=np.percentile(roi, 90), prob_profit=(prof > 0).mean()))
            rev, prof, roi = monte_carlo(c, rec_budget, scen, rng)
            scen_rows.append(dict(product_name=c.product_name, scenario=scen,
                                  recommended_monthly_budget=rec_budget, horizon_months=HORIZON_MONTHS,
                                  total_investment=rec_budget * HORIZON_MONTHS,
                                  revenue_p50=np.median(rev), profit_p10=np.percentile(prof, 10),
                                  profit_p50=np.median(prof), profit_p90=np.percentile(prof, 90),
                                  roi_p10=np.percentile(roi, 10), roi_p50=np.median(roi),
                                  roi_p90=np.percentile(roi, 90), prob_profit=(prof > 0).mean()))
    grid, scen = pd.DataFrame(grid_rows), pd.DataFrame(scen_rows)

    alloc_rows = []
    for total in [50_000, 75_000, 100_000, 125_000, 150_000]:
        a = allocate(curves, total)
        for c in curves.itertuples():
            s = a[c.product_name]
            rev = c.a * s ** c.beta if s > 0 else 0
            alloc_rows.append(dict(total_monthly_budget=total, product_name=c.product_name,
                                   allocated_budget=s, share=s / total, expected_monthly_revenue=rev,
                                   expected_monthly_profit=c.contribution_margin * rev - s))
        reserve = total - sum(a.values())
        alloc_rows.append(dict(total_monthly_budget=total, product_name="Reserve (unallocated)",
                               allocated_budget=reserve, share=reserve / total,
                               expected_monthly_revenue=0.0, expected_monthly_profit=0.0))
    alloc = pd.DataFrame(alloc_rows)

    base = scen[scen.scenario == "Base"].sort_values("profit_p50", ascending=False)
    win = base.iloc[0]
    rec = pd.DataFrame([dict(
        recommended_product=win.product_name,
        recommended_monthly_budget=win.recommended_monthly_budget,
        horizon_months=HORIZON_MONTHS,
        total_investment=win.total_investment,
        **{f"roi_p50_{s.lower()}": scen[(scen.product_name == win.product_name) & (scen.scenario == s)].roi_p50.iloc[0] for s in SCENARIOS},
        **{f"roi_p10_{s.lower()}": scen[(scen.product_name == win.product_name) & (scen.scenario == s)].roi_p10.iloc[0] for s in SCENARIOS},
        **{f"roi_p90_{s.lower()}": scen[(scen.product_name == win.product_name) & (scen.scenario == s)].roi_p90.iloc[0] for s in SCENARIOS},
        expected_profit_base=win.profit_p50,
        runner_up=base.iloc[1].product_name,
        runner_up_profit_base=base.iloc[1].profit_p50,
    )])

    for name, df in [("sim_response_curves", curves), ("sim_budget_curve", grid),
                     ("sim_scenarios", scen), ("sim_allocation", alloc), ("sim_recommendation", rec)]:
        write_table(con, name, df)
    con.close()

    pd.set_option("display.width", 200)
    print(curves.round(3).to_string(index=False))
    print(scen[["product_name", "scenario", "recommended_monthly_budget", "roi_p10", "roi_p50", "roi_p90",
                "profit_p50", "prob_profit"]].round(3).to_string(index=False))
    print(alloc[alloc.total_monthly_budget == 100_000].round(0).to_string(index=False))
    print(rec.T)


if __name__ == "__main__":
    main()
