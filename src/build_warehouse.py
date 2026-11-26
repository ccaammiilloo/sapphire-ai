"""Run the SQL layer against DuckDB: staging, star schema and KPI views."""
import duckdb

from config import DB_PATH, RAW_DIR, SQL_DIR

SCRIPTS = ["01_staging.sql", "02_star_schema.sql", "03_kpi_views.sql"]


def run_sql_file(con, name, **params):
    sql = (SQL_DIR / name).read_text()
    for k, v in params.items():
        sql = sql.replace("{" + k + "}", str(v))
    con.execute(sql).fetchall()
    print(f"  ran sql/{name}")


def main():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))
    for s in SCRIPTS:
        run_sql_file(con, s, RAW_DIR=RAW_DIR.as_posix())
    n = con.execute("SELECT COUNT(*) FROM fact_campaign_daily").fetchone()[0]
    print(f"Warehouse ready at {DB_PATH} (fact_campaign_daily: {n:,} rows)")
    print(con.execute("SELECT product_name, ROUND(ad_spend) spend, ROUND(net_revenue) rev, "
                      "ROUND(roas,2) roas, ROUND(roi,2) roi, ROUND(roi_t6m,2) roi_t6m, ROUND(cac,1) cac "
                      "FROM v_kpi_product ORDER BY roi DESC").df().to_string(index=False))
    con.close()


if __name__ == "__main__":
    main()
