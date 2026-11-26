"""Export clean Power BI ready tables from DuckDB to data/powerbi/*.csv."""
import duckdb

from config import DB_PATH, POWERBI_DIR, write_table
from insights import key_insights, load_context

TABLES = {
    "dim_date": "SELECT * FROM dim_date",
    "dim_product": "SELECT * FROM dim_product",
    "dim_channel": "SELECT * FROM dim_channel",
    "dim_campaign": "SELECT * FROM dim_campaign",
    "fact_campaign_daily": "SELECT * EXCLUDE (date) FROM fact_campaign_daily",
    "sim_response_curves": "SELECT * FROM sim_response_curves",
    "sim_budget_curve": "SELECT * FROM sim_budget_curve",
    "sim_scenarios": "SELECT * FROM sim_scenarios",
    "sim_allocation": "SELECT * FROM sim_allocation",
    "sim_recommendation": "SELECT * FROM sim_recommendation",
    "forecast_monthly": "SELECT * FROM forecast_monthly",
    "forecast_accuracy": "SELECT * FROM forecast_accuracy",
    "fact_alerts": "SELECT *, week_start = (SELECT MAX(week_start) FROM fact_alerts) AS is_latest_week FROM fact_alerts",
    "ai_insights": "SELECT * FROM ai_insights",
}


def main():
    ins = key_insights(load_context())
    con = duckdb.connect(str(DB_PATH))
    write_table(con, "ai_insights", ins)
    POWERBI_DIR.mkdir(parents=True, exist_ok=True)
    for name, sql in TABLES.items():
        path = POWERBI_DIR / f"{name}.csv"
        con.execute(f"COPY ({sql}) TO '{path.as_posix()}' (HEADER, DELIMITER ',')").fetchall()
        n = con.execute(f"SELECT COUNT(*) FROM ({sql})").fetchall()[0][0]
        print(f"  {name:22s} {n:>7,} rows -> {path.relative_to(POWERBI_DIR.parents[1])}")
    con.close()


if __name__ == "__main__":
    main()
