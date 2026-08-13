"""
03_sql_analysis.py
--------------------
Loads the cleaned master table into a local SQLite database and runs
pure-SQL business queries: revenue/profit KPIs, monthly growth,
top products/regions/segments, and customer-level profitability.

This demonstrates the "SQL" part of the project: all analytical logic
below is written as SQL against the sales table.

Outputs (CSV, ready for Power BI or reporting) go to ../outputs/sql/
"""

import sqlite3
import pandas as pd
from pathlib import Path

CLEAN_DIR = Path(__file__).resolve().parent.parent / "data" / "clean"
OUT_DIR = Path(__file__).resolve().parent.parent / "outputs" / "sql"
OUT_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "clean" / "sales.db"

QUERIES = {

    # 1. High-level KPIs
    "kpi_overview": """
        SELECT
            ROUND(SUM(revenue), 2)                         AS total_revenue,
            ROUND(SUM(profit), 2)                          AS total_profit,
            ROUND(SUM(profit) * 100.0 / SUM(revenue), 2)   AS overall_margin_pct,
            COUNT(DISTINCT order_id)                       AS total_orders,
            COUNT(DISTINCT customer_id)                    AS total_customers,
            ROUND(SUM(revenue) * 1.0 / COUNT(DISTINCT order_id), 2) AS avg_order_value
        FROM sales;
    """,

    # 2. Monthly revenue/profit trend + month-over-month growth
    "monthly_trend": """
        WITH monthly AS (
            SELECT order_month,
                   ROUND(SUM(revenue), 2) AS revenue,
                   ROUND(SUM(profit), 2)  AS profit
            FROM sales
            GROUP BY order_month
        )
        SELECT order_month, revenue, profit,
               ROUND(
                 (revenue - LAG(revenue) OVER (ORDER BY order_month))
                 * 100.0 / LAG(revenue) OVER (ORDER BY order_month), 2
               ) AS revenue_growth_pct
        FROM monthly
        ORDER BY order_month;
    """,

    # 3. Top 10 products by profit
    "top_products": """
        SELECT product_name, category,
               ROUND(SUM(revenue), 2) AS revenue,
               ROUND(SUM(profit), 2)  AS profit,
               SUM(quantity)          AS units_sold
        FROM sales
        GROUP BY product_name, category
        ORDER BY profit DESC
        LIMIT 10;
    """,

    # 4. Performance by region
    "region_performance": """
        SELECT region,
               ROUND(SUM(revenue), 2) AS revenue,
               ROUND(SUM(profit), 2)  AS profit,
               ROUND(SUM(profit) * 100.0 / SUM(revenue), 2) AS margin_pct,
               COUNT(DISTINCT order_id) AS orders
        FROM sales
        GROUP BY region
        ORDER BY revenue DESC;
    """,

    # 5. Performance by customer segment
    "segment_performance": """
        SELECT segment,
               ROUND(SUM(revenue), 2) AS revenue,
               ROUND(SUM(profit), 2)  AS profit,
               COUNT(DISTINCT customer_id) AS customers,
               ROUND(SUM(revenue) * 1.0 / COUNT(DISTINCT customer_id), 2) AS revenue_per_customer
        FROM sales
        GROUP BY segment
        ORDER BY revenue DESC;
    """,

    # 6. Category performance
    "category_performance": """
        SELECT category,
               ROUND(SUM(revenue), 2) AS revenue,
               ROUND(SUM(profit), 2)  AS profit,
               ROUND(AVG(profit_margin_pct), 2) AS avg_margin_pct
        FROM sales
        GROUP BY category
        ORDER BY revenue DESC;
    """,

    # 7. Top 20 most profitable customers (customer profitability analysis)
    "top_customers": """
        SELECT customer_id, customer_name, segment, region,
               ROUND(SUM(revenue), 2) AS lifetime_revenue,
               ROUND(SUM(profit), 2)  AS lifetime_profit,
               COUNT(DISTINCT order_id) AS num_orders,
               ROUND(SUM(revenue) * 1.0 / COUNT(DISTINCT order_id), 2) AS avg_order_value
        FROM sales
        GROUP BY customer_id, customer_name, segment, region
        ORDER BY lifetime_profit DESC
        LIMIT 20;
    """,

    # 8. Underperforming products (sold, but low/negative margin) -> performance gaps
    "low_margin_products": """
        SELECT product_name, category,
               ROUND(SUM(revenue), 2) AS revenue,
               ROUND(AVG(profit_margin_pct), 2) AS avg_margin_pct,
               SUM(quantity) AS units_sold
        FROM sales
        GROUP BY product_name, category
        HAVING units_sold > 20
        ORDER BY avg_margin_pct ASC
        LIMIT 10;
    """,
}


def main():
    master = pd.read_csv(CLEAN_DIR / "master_sales.csv", parse_dates=["order_date", "signup_date"])

    conn = sqlite3.connect(DB_PATH)
    master.to_sql("sales", conn, if_exists="replace", index=False)

    print(f"Loaded {len(master)} rows into SQLite table 'sales' ({DB_PATH.name})\n")

    for name, sql in QUERIES.items():
        result = pd.read_sql_query(sql, conn)
        result.to_csv(OUT_DIR / f"{name}.csv", index=False)
        print(f"--- {name} ---")
        print(result.head(10).to_string(index=False))
        print()

    conn.close()
    print(f"All query results saved to: {OUT_DIR}")


if __name__ == "__main__":
    main()
