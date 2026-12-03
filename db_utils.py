import sqlite3
import pandas as pd

def save_to_sqlite(df: pd.DataFrame, db_path: str):
    with sqlite3.connect(db_path) as conn:
        df.to_sql("pharma_sales", conn, if_exists="replace", index=False)

def query_monthly_sales(db_path: str) -> pd.DataFrame:
    sql = """
    SELECT strftime('%Y-%m', date) AS month,
           ROUND(SUM(sales_amount), 2) AS total_sales,
           SUM(units_sold) AS total_units,
           COUNT(DISTINCT transaction_id) AS transactions
    FROM pharma_sales
    GROUP BY strftime('%Y-%m', date)
    ORDER BY month;
    """
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql_query(sql, conn)
