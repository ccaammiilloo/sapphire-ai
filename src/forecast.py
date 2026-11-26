"""Monthly forecast of sales (net revenue) and engagement (clicks) per product.

Model: ordinary least squares on log(metric) with a linear trend, one annual Fourier
harmonic (smooth summer and winter swing) and a November and December holiday dummy.
This stays small enough to fit 18 months of history without overfitting.
Prediction intervals (80% and 95%) come from statsmodels' observation intervals and
are transformed back from the log scale. A three month holdout gives a MAPE score.
Writes tables forecast_monthly and forecast_accuracy, then builds v_forecast_vs_actual.
"""
import duckdb
import numpy as np
import pandas as pd
import statsmodels.api as sm

from config import DB_PATH, SQL_DIR, write_table

HORIZON = 6
METRICS = {"net_revenue": "Sales (net revenue)", "clicks": "Engagement (clicks)"}


def design(t, month):
    X = pd.DataFrame({"const": 1.0, "trend": t})
    X["sin1"] = np.sin(2 * np.pi * month / 12)
    X["cos1"] = np.cos(2 * np.pi * month / 12)
    X["holiday"] = np.isin(month, [11, 12]).astype(float)   # November and December gifting peak
    return X


def fit_predict(y, t, month, t_new, month_new):
    model = sm.OLS(np.log(y), design(t, month)).fit()
    fitted = np.exp(model.fittedvalues.values)
    pr80 = model.get_prediction(design(t_new, month_new)).summary_frame(alpha=0.20)
    pr95 = model.get_prediction(design(t_new, month_new)).summary_frame(alpha=0.05)
    out = pd.DataFrame({
        "forecast": np.exp(pr80["mean"].values),
        "lower_80": np.exp(pr80["obs_ci_lower"].values), "upper_80": np.exp(pr80["obs_ci_upper"].values),
        "lower_95": np.exp(pr95["obs_ci_lower"].values), "upper_95": np.exp(pr95["obs_ci_upper"].values),
    })
    return fitted, out, model


def main():
    con = duckdb.connect(str(DB_PATH))
    m = con.execute("""SELECT month_start, product_name, net_revenue, clicks, days_in_data
                       FROM v_monthly_product ORDER BY product_name, month_start""").df()
    m["month_start"] = pd.to_datetime(m.month_start)
    rows, acc = [], []
    for prod, g in m.groupby("product_name"):
        g = g[g.days_in_data >= 28].reset_index(drop=True)   # complete months only
        t = np.arange(len(g))
        month = g.month_start.dt.month.values
        future = pd.date_range(g.month_start.iloc[-1] + pd.offsets.MonthBegin(1), periods=HORIZON, freq="MS")
        t_new = np.arange(len(g), len(g) + HORIZON)
        for metric, label in METRICS.items():
            y = g[metric].values.astype(float)
            fitted, fc, model = fit_predict(y, t, month, t_new, future.month.values)
            for i in range(len(g)):
                rows.append(dict(month_start=g.month_start[i].date(), product_name=prod, metric=label,
                                 actual=y[i], fitted=fitted[i], forecast=None, lower_80=None, upper_80=None,
                                 lower_95=None, upper_95=None, is_future=False))
            for i, d in enumerate(future):
                rows.append(dict(month_start=d.date(), product_name=prod, metric=label, actual=None,
                                 fitted=None, is_future=True, **fc.iloc[i].to_dict()))
            # holdout: train on all but the last 3 complete months
            h = 3
            _, fc_h, _ = fit_predict(y[:-h], t[:-h], month[:-h], t[-h:], month[-h:])
            mape = float(np.mean(np.abs(fc_h.forecast.values - y[-h:]) / y[-h:]))
            acc.append(dict(product_name=prod, metric=label, holdout_months=h, mape=mape,
                            r_squared=float(model.rsquared),
                            monthly_trend_pct=float(np.exp(model.params["trend"]) - 1),
                            next_6m_forecast=float(fc.forecast.sum()),
                            last_6m_actual=float(y[-6:].sum())))
    fm = pd.DataFrame(rows)
    for c in ["actual", "fitted", "forecast", "lower_80", "upper_80", "lower_95", "upper_95"]:
        fm[c] = fm[c].astype(float)
    fm["month_start"] = pd.to_datetime(fm.month_start).dt.date
    accdf = pd.DataFrame(acc)
    accdf["growth_vs_last_6m"] = accdf.next_6m_forecast / accdf.last_6m_actual - 1
    write_table(con, "forecast_monthly", fm)
    write_table(con, "forecast_accuracy", accdf)
    con.execute((SQL_DIR / "04_forecast_views.sql").read_text()).fetchall()
    con.close()
    pd.set_option("display.width", 200)
    print(accdf.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
