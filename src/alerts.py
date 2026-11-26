"""Automatic alerts: detect drops in key weekly metrics and email a summary.

Reads the weekly series from the DuckDB view v_alert_series (product by channel,
and product across all channels). For each week it compares every metric to the
average of the previous 8 weeks:
    flag when  change vs baseline <= -20%  AND  z score <= -2
    severity   High when change <= -35% or z <= -3, otherwise Medium
It also guesses a likely driver from the other metrics of the same series.

Safety: the default is a DRY RUN. It writes the HTML email, an .eml file and CSVs
to outbox/ and sends nothing. Real email only goes out when you pass --send AND
set SMTP_HOST, SMTP_USER, SMTP_PASSWORD and ALERT_TO (optional SMTP_PORT, ALERT_FROM).

Usage:
    python src/alerts.py            # dry run, writes outbox files
    python src/alerts.py --send     # sends via SMTP if env vars are set
"""
import argparse
import os
import smtplib
import ssl
from email.message import EmailMessage
from html import escape

import duckdb
import numpy as np
import pandas as pd

from config import DB_PATH, DISCLAIMER, OUTBOX_DIR, write_table

METRICS = {"revenue": "Revenue", "conversions": "Conversions", "conversion_rate": "Conversion rate",
           "roas": "ROAS", "ctr": "CTR"}
BASELINE_WEEKS = 8
MIN_DROP = -0.25
MIN_Z = -2.0


def detect(series: pd.DataFrame) -> pd.DataFrame:
    out = []
    for (prod, chan), g in series.groupby(["product_name", "channel_name"]):
        g = g.sort_values("week_start").reset_index(drop=True)
        for metric, label in METRICS.items():
            v = g[metric].astype(float)
            base = v.shift(1).rolling(BASELINE_WEEKS).mean()
            sd = v.shift(1).rolling(BASELINE_WEEKS).std()
            prev = v.shift(1)
            for i in range(BASELINE_WEEKS, len(g)):
                if not np.isfinite(base[i]) or base[i] == 0:
                    continue
                pct = v[i] / base[i] - 1
                z = (v[i] - base[i]) / sd[i] if sd[i] > 0 else 0.0
                if pct <= MIN_DROP and z <= MIN_Z:
                    def chg(col):
                        b = g[col].shift(1).rolling(BASELINE_WEEKS).mean()[i]
                        return g[col][i] / b - 1 if b else 0.0
                    d_ctr, d_cvr, d_imp = chg("ctr"), chg("conversion_rate"), chg("impressions")
                    if d_imp <= -0.25:
                        driver = "Delivery or budget drop (impressions and spend fell)"
                    elif d_ctr <= -0.20:
                        driver = "Creative or audience fatigue (CTR fell)"
                    elif d_cvr <= -0.20:
                        driver = "Conversion issue on site, checkout or tracking (CTR held, conversion rate fell)"
                    else:
                        driver = "Demand softness (several metrics slightly lower)"
                    out.append(dict(
                        week_start=g.week_start[i], product_name=prod, channel_name=chan,
                        metric=label, value=float(v[i]), baseline=float(base[i]),
                        previous_week=float(prev[i]), pct_vs_baseline=float(pct),
                        pct_wow=float(v[i] / prev[i] - 1) if prev[i] else None, z_score=float(z),
                        severity="High" if (pct <= -0.35 or z <= -3) else "Medium",
                        likely_driver=driver))
    df = pd.DataFrame(out)
    if not df.empty:
        df["alert_id"] = range(1, len(df) + 1)
        df["week_start"] = pd.to_datetime(df.week_start).dt.date
    return df


def fmt(metric, x):
    if metric in ("Revenue",):
        return f"${x:,.0f}"
    if metric in ("Conversion rate", "CTR"):
        return f"{x:.2%}"
    if metric == "ROAS":
        return f"{x:.2f}x"
    return f"{x:,.0f}"


def build_email(latest: pd.DataFrame, week) -> tuple[str, str, str]:
    week_end = pd.Timestamp(week) + pd.Timedelta(days=6)
    n_high = int((latest.severity == "High").sum())
    subject = (f"[Sapphire AI] {len(latest)} metric drops detected, week of "
               f"{pd.Timestamp(week):%b %d} to {week_end:%b %d, %Y} ({n_high} high)")
    rows = []
    for r in latest.sort_values(["severity", "pct_vs_baseline"]).itertuples():
        color = "#7A1F3D" if r.severity == "High" else "#B8935A"
        rows.append(
            f"<tr><td style='color:{color};font-weight:600'>{r.severity}</td>"
            f"<td>{escape(r.product_name)}</td><td>{escape(r.channel_name)}</td><td>{r.metric}</td>"
            f"<td align='right'>{fmt(r.metric, r.value)}</td><td align='right'>{fmt(r.metric, r.baseline)}</td>"
            f"<td align='right' style='color:#7A1F3D'>{r.pct_vs_baseline:+.0%}</td>"
            f"<td align='right'>{r.z_score:.1f}</td><td>{escape(r.likely_driver)}</td></tr>")
    html = f"""<!doctype html><html><body style="font-family:Georgia,serif;background:#F7F3EC;color:#1B1B1B;padding:24px">
<div style="max-width:960px;margin:auto;background:#fff;border-top:6px solid #0F2A5C;padding:28px">
<p style="letter-spacing:3px;color:#B8935A;font-size:12px;margin:0">SAPPHIRE AI · AUTOMATIC ALERTS</p>
<h2 style="margin:6px 0 4px 0;color:#0F2A5C">Weekly metric drops: {pd.Timestamp(week):%b %d} to {week_end:%b %d, %Y}</h2>
<p style="font-family:Arial,sans-serif;font-size:14px">{len(latest)} alerts ({n_high} high severity). Each metric is compared with
the average of the previous {BASELINE_WEEKS} weeks. An alert fires when it falls at least {abs(MIN_DROP):.0%} and
the z score is {MIN_Z:.0f} or lower.</p>
<table cellpadding="6" cellspacing="0" style="border-collapse:collapse;font-family:Arial,sans-serif;font-size:13px;width:100%">
<tr style="background:#0F2A5C;color:#fff"><th align="left">Severity</th><th align="left">Product</th><th align="left">Channel</th>
<th align="left">Metric</th><th align="right">This week</th><th align="right">8 week avg</th><th align="right">Change</th>
<th align="right">Z</th><th align="left">Likely driver</th></tr>
{''.join(rows)}
</table>
<p style="font-family:Arial,sans-serif;font-size:13px;margin-top:18px"><b>Suggested next steps:</b> check tracking and checkout for
conversion issues, refresh creatives where CTR fell, and confirm billing or budget caps where delivery dropped.
Open the Alerts page in the Power BI dashboard for the full history.</p>
<p style="font-family:Arial,sans-serif;font-size:11px;color:#777">{DISCLAIMER}</p>
</div></body></html>"""
    text = subject + "\n\n" + "\n".join(
        f"- [{r.severity}] {r.product_name} / {r.channel_name} / {r.metric}: {fmt(r.metric, r.value)} vs "
        f"{fmt(r.metric, r.baseline)} ({r.pct_vs_baseline:+.0%}). {r.likely_driver}"
        for r in latest.itertuples()) + f"\n\n{DISCLAIMER}\n"
    return subject, html, text


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--send", action="store_true", help="actually send the email via SMTP (needs env vars)")
    args = ap.parse_args()

    con = duckdb.connect(str(DB_PATH))
    series = con.execute("SELECT * FROM v_alert_series ORDER BY week_start").df()
    alerts = detect(series)
    write_table(con, "fact_alerts", alerts)
    con.close()

    OUTBOX_DIR.mkdir(exist_ok=True)
    latest_week = series.week_start.max()
    latest = alerts[pd.to_datetime(alerts.week_start) == pd.Timestamp(latest_week)]
    alerts.to_csv(OUTBOX_DIR / "alerts_history.csv", index=False)
    latest.to_csv(OUTBOX_DIR / "alerts_latest.csv", index=False)
    print(f"{len(alerts)} alerts in history, {len(latest)} in the latest week ({pd.Timestamp(latest_week).date()})")
    if latest.empty:
        print("No alerts this week, nothing to email.")
        return

    subject, html, text = build_email(latest, latest_week)
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = os.getenv("ALERT_FROM") or os.getenv("SMTP_USER") or "alerts@example.com"
    msg["To"] = os.getenv("ALERT_TO") or "analytics@example.com"
    msg.set_content(text)
    msg.add_alternative(html, subtype="html")
    stem = f"alert_email_{pd.Timestamp(latest_week):%Y-%m-%d}"
    (OUTBOX_DIR / f"{stem}.html").write_text(html)
    (OUTBOX_DIR / f"{stem}.eml").write_bytes(bytes(msg))
    print(f"Wrote {OUTBOX_DIR / (stem + '.html')} and .eml")

    if not args.send:
        print("DRY RUN: nothing was sent. Use --send with SMTP env vars to deliver.")
        return
    need = ["SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "ALERT_TO"]
    missing = [k for k in need if not os.getenv(k)]
    if missing:
        raise SystemExit(f"Not sending: missing env vars {missing}")
    port = int(os.getenv("SMTP_PORT", "587"))
    with smtplib.SMTP(os.environ["SMTP_HOST"], port, timeout=30) as s:
        s.starttls(context=ssl.create_default_context())
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        s.send_message(msg)
    print(f"Sent alert email to {os.environ['ALERT_TO']}")


if __name__ == "__main__":
    main()
