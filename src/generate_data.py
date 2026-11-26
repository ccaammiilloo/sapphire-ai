"""Seeded synthetic data generator for Sapphire AI.

Creates daily campaign performance for three candidate products across five
digital channels, with realistic seasonality, diminishing returns on spend,
returns, COGS and a few planted incidents in the last week so the alerts layer
has something to find. Output: CSV files in data/raw.

All data is SIMULATED. It does not represent real Sapphire Magazine results.
"""
import numpy as np
import pandas as pd

from config import RAW_DIR, SEED, START_DATE, END_DATE

rng = np.random.default_rng(SEED)

PRODUCTS = pd.DataFrame([
    # key, code, name, category, aov, cogs_pct, base_cvr, return_rate, ship_cost, monthly_budget, monthly_cvr_trend
    (1, "COF", "Sapphire Reserve Coffee", "Coffee", 58.0, 0.38, 0.034, 0.015, 6.0, 20000, 0.002),
    (2, "JWL", "Sapphire Fine Jewelry", "Jewelry", 210.0, 0.45, 0.0125, 0.090, 9.0, 30000, 0.000),
    (3, "LEN", "Luxury Replacement Lenses", "Eyewear Lenses", 285.0, 0.32, 0.0105, 0.040, 7.0, 25000, 0.020),
], columns=["product_key", "product_code", "product_name", "category", "avg_order_value",
            "cogs_pct", "base_cvr", "return_rate", "shipping_cost_per_order",
            "planned_monthly_budget", "monthly_cvr_trend"])

CHANNELS = pd.DataFrame([
    # key, name, type, cpm, ctr, cvr_mult, budget_share
    (1, "Meta Ads", "Paid Social", 11.0, 0.0110, 1.00, 0.30),
    (2, "Google Search", "Paid Search", 38.0, 0.0300, 1.50, 0.30),
    (3, "TikTok", "Paid Social", 7.0, 0.0090, 0.70, 0.15),
    (4, "Instagram", "Paid Social", 9.0, 0.0095, 0.90, 0.20),
    (5, "Email", "Owned", 12.0, 0.0200, 1.60, 0.05),
], columns=["channel_key", "channel_name", "channel_type", "base_cpm", "base_ctr",
            "cvr_multiplier", "budget_share"])

CAMPAIGN_TYPES = {
    # type: (budget share within product-channel, cvr mult, cpm mult)
    "Prospecting": (0.65, 1.0, 1.0),
    "Retargeting": (0.35, 1.6, 1.2),
}
EMAIL_TYPES = {"Newsletter": (0.6, 1.0, 1.0), "Abandoned Cart": (0.4, 2.2, 1.0)}

ELASTICITY = 0.70  # orders scale with spend^0.70 (diminishing returns)


def seasonality(dates: pd.DatetimeIndex, category: str) -> np.ndarray:
    m = dates.month.values
    d = dates.day.values
    s = np.ones(len(dates))
    if category == "Jewelry":
        s *= np.where(m == 11, 1.35, 1.0) * np.where(m == 12, 1.70, 1.0)
        s *= np.where((m == 2) & (d <= 14), 1.45, 1.0) * np.where(m == 5, 1.15, 1.0)
        s *= np.where(np.isin(m, [1, 3]), 0.85, 1.0)
    elif category == "Coffee":
        s *= np.where(m == 11, 1.15, 1.0) * np.where(m == 12, 1.30, 1.0)
        s *= np.where(np.isin(m, [6, 7, 8]), 0.88, 1.0) * np.where(np.isin(m, [1, 2]), 1.08, 1.0)
    else:  # lenses: summer sun lenses and year end FSA spend
        s *= np.where(np.isin(m, [6, 7, 8]), 1.18, 1.0) * np.where(m == 12, 1.12, 1.0)
        s *= np.where(m == 1, 1.08, 1.0)
    # weekly pattern: weekends convert a bit better for shopping
    dow = dates.day_of_week.values
    s *= np.where(dow >= 5, 1.06, 0.98)
    return s


def build_campaigns() -> pd.DataFrame:
    rows, key = [], 1
    for _, p in PRODUCTS.iterrows():
        for _, c in CHANNELS.iterrows():
            types = EMAIL_TYPES if c.channel_name == "Email" else CAMPAIGN_TYPES
            for t, (share, cvr_m, cpm_m) in types.items():
                daily = p.planned_monthly_budget * c.budget_share * share / 30.4
                code = c.channel_name.split()[0].upper()[:6]
                rows.append(dict(
                    campaign_key=key,
                    campaign_id=f"SAP-{p.product_code}-{code}-{t[:4].upper()}",
                    campaign_name=f"{p.product_code} | {c.channel_name} | {t}",
                    product_key=p.product_key, channel_key=c.channel_key,
                    campaign_type=t, objective="Conversions" if t != "Newsletter" else "Engagement",
                    base_daily_budget=round(daily, 2), cvr_mult=cvr_m, cpm_mult=cpm_m,
                    start_date=START_DATE,
                ))
                key += 1
    return pd.DataFrame(rows)


def simulate(camps: pd.DataFrame) -> pd.DataFrame:
    dates = pd.date_range(START_DATE, END_DATE, freq="D")
    months = dates.to_period("M")
    month_idx = (dates.year - dates[0].year) * 12 + dates.month - dates[0].month
    uniq_months = months.unique()
    out = []
    for _, cp in camps.iterrows():
        p = PRODUCTS.set_index("product_key").loc[cp.product_key]
        c = CHANNELS.set_index("channel_key").loc[cp.channel_key]
        season = seasonality(dates, p.category)
        # monthly budget plan: media buyers follow demand and test budgets
        plan = dict(zip(uniq_months, rng.uniform(0.7, 1.35, len(uniq_months))))
        plan_mult = np.array([plan[m] for m in months])
        spend = cp.base_daily_budget * plan_mult * (season ** 0.8) * rng.lognormal(0, 0.28, len(dates))
        cpm = c.base_cpm * cp.cpm_mult * season ** 0.35 * rng.lognormal(0, 0.10, len(dates))
        impressions = np.maximum(spend / cpm * 1000, 0)
        ctr = c.base_ctr * rng.lognormal(0, 0.12, len(dates))
        # creative fatigue: slow CTR decay inside each month, reset by refresh
        ctr *= 1 - 0.004 * (dates.day.values - 1)
        trend = (1 + p.monthly_cvr_trend) ** month_idx
        sat = (spend / (cp.base_daily_budget * season ** 0.8)) ** (ELASTICITY - 1)
        cvr = p.base_cvr * c.cvr_multiplier * cp.cvr_mult * season ** 0.6 * trend * sat
        cvr *= rng.lognormal(0, 0.10, len(dates))
        df = pd.DataFrame(dict(date=dates, campaign_key=cp.campaign_key,
                               spend=spend, impressions=impressions, ctr=ctr, cvr=cvr))
        df["incident"] = ""
        last_week = df.date >= "2026-11-16"
        # planted incidents for the alerts demo
        if p.product_code == "JWL" and c.channel_name == "TikTok":
            df.loc[last_week, "cvr"] *= 0.25
            df.loc[last_week, "incident"] = "Checkout pixel outage"
        if p.product_code == "COF" and c.channel_name == "Meta Ads":
            df.loc[last_week, "ctr"] *= 0.55
            df.loc[last_week, "incident"] = "Creative fatigue"
        if p.product_code == "LEN" and c.channel_name == "Google Search":
            df.loc[last_week, "impressions"] *= 0.60
            df.loc[last_week, "spend"] *= 0.60
            df.loc[last_week, "incident"] = "Budget capped by billing issue"
        df["impressions"] = rng.poisson(df.impressions)
        df["clicks"] = rng.binomial(df.impressions, np.clip(df.ctr, 0, 1))
        df["conversions"] = rng.binomial(df.clicks, np.clip(df.cvr, 0, 1))
        aov = p.avg_order_value * rng.lognormal(0, 0.12, len(dates))
        df["gross_revenue"] = (df.conversions * aov).round(2)
        df["returns"] = rng.binomial(df.conversions, p.return_rate)
        df["refund_amount"] = (df.returns * aov).round(2)
        df["spend"] = df.spend.round(2)
        out.append(df[["date", "campaign_key", "impressions", "clicks", "conversions",
                       "gross_revenue", "returns", "refund_amount", "spend", "incident"]])
    return pd.concat(out, ignore_index=True).rename(columns={"spend": "ad_spend"})


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    camps = build_campaigns()
    daily = simulate(camps)
    PRODUCTS.drop(columns=["monthly_cvr_trend"]).to_csv(RAW_DIR / "products.csv", index=False)
    CHANNELS.to_csv(RAW_DIR / "channels.csv", index=False)
    camps.drop(columns=["cvr_mult", "cpm_mult"]).to_csv(RAW_DIR / "campaigns.csv", index=False)
    daily.to_csv(RAW_DIR / "campaign_daily.csv", index=False)
    print(f"Generated {len(camps)} campaigns and {len(daily):,} daily rows "
          f"({START_DATE} to {END_DATE}) in {RAW_DIR}")


if __name__ == "__main__":
    main()
