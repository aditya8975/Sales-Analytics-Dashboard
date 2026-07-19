"""
04_mysql_etl_load.py
----------------------
Portable ETL loader that pushes the cleaned CSV into the MySQL star schema
(created by sql/01_create_tables.sql) without relying on LOAD DATA INFILE,
which can be blocked by server/file permission settings on some machines.

Requires:
    pip install pymysql sqlalchemy pandas

Configure connection details via environment variables or edit DB_CONFIG below.

Run (after 01_create_tables.sql has been executed against your MySQL server):
    python 04_mysql_etl_load.py
"""

import os
import pandas as pd
from sqlalchemy import create_engine, text

DB_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "port": int(os.getenv("MYSQL_PORT", 3306)),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DATABASE", "sales_analytics"),
}

CLEAN_CSV_PATH = "../data/processed/sales_data_cleaned.csv"


def get_engine():
    url = (
        f"mysql+pymysql://{DB_CONFIG['user']}:{DB_CONFIG['password']}"
        f"@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}"
    )
    return create_engine(url)


def load_staging(engine, df: pd.DataFrame):
    staging_cols = {
        "Order ID": "order_id", "Order Date": "order_date", "Ship Date": "ship_date",
        "Ship Mode": "ship_mode", "Customer ID": "customer_id", "Customer Name": "customer_name",
        "Segment": "segment", "Country": "country", "State": "state", "City": "city",
        "Region": "region", "Product ID": "product_id", "Product Name": "product_name",
        "Category": "category", "Sub Category": "sub_category", "Sales": "sales",
        "Quantity": "quantity", "Discount": "discount", "Profit": "profit",
        "Salesperson": "salesperson", "Order Year": "order_year", "Order Month": "order_month",
        "Order Month Name": "order_month_name", "Order Quarter": "order_quarter",
        "Order Month-Year": "order_month_year", "Order Weekday": "order_weekday",
        "Shipping Delay (Days)": "shipping_delay_days", "Profit Margin": "profit_margin",
        "Unit Price": "unit_price", "Order Size Category": "order_size_category",
    }
    staging_df = df[list(staging_cols.keys())].rename(columns=staging_cols)

    with engine.begin() as conn:
        conn.execute(text("DELETE FROM staging_sales"))

    staging_df.to_sql("staging_sales", engine, if_exists="append", index=False, chunksize=5000)
    print(f"Loaded {len(staging_df):,} rows into staging_sales")


def populate_star_schema(engine):
    sql_path = "../sql/03_populate_dimensions_fact.sql"
    with open(sql_path, "r") as f:
        script = f.read()

    # Split on semicolons that terminate top-level statements (simple approach;
    # fine here since none of our statements contain semicolons inside strings).
    statements = [s.strip() for s in script.split(";") if s.strip() and not s.strip().startswith("--")]

    with engine.begin() as conn:
        # clear existing data (idempotent re-runs)
        for tbl in ["fact_sales", "dim_customer", "dim_product", "dim_region", "dim_salesperson", "dim_date"]:
            conn.execute(text(f"DELETE FROM {tbl}"))

        for stmt in statements:
            # Skip commentary-only fragments and the illustrative OPTION clause
            if stmt.upper().startswith("SELECT\n") or "fact_rows" in stmt:
                continue
            try:
                conn.execute(text(stmt))
            except Exception as e:
                print(f"Skipping statement due to: {e}\n---\n{stmt[:120]}...\n")

    print("Star schema populated from staging.")


def main():
    df = pd.read_csv(CLEAN_CSV_PATH, parse_dates=["Order Date", "Ship Date"])
    engine = get_engine()
    load_staging(engine, df)
    populate_star_schema(engine)

    with engine.begin() as conn:
        result = conn.execute(text("SELECT COUNT(*) FROM fact_sales")).scalar()
        print(f"fact_sales row count: {result:,}")


if __name__ == "__main__":
    main()
