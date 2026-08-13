"""
06_export_powerbi.py
-----------------------
Produces the final, Power-BI-ready CSVs: a clean star schema
(fact table + dimension tables) plus a KPI summary table.
Import these into Power BI (Get Data -> Text/CSV) and build
relationships on the *_id keys.

Output folder: ../outputs/powerbi/
    fact_sales.csv        (grain: one row per order line item)
    dim_customers.csv      (with RFM segment attached)
    dim_products.csv
    dim_date.csv            (calendar table for time intelligence)
    kpi_summary.csv
"""

import pandas as pd
from pathlib import Path

CLEAN_DIR = Path(__file__).resolve().parent.parent / "data" / "clean"
OUT_DIR = Path(__file__).resolve().parent.parent / "outputs"
PBI_DIR = OUT_DIR / "powerbi"
PBI_DIR.mkdir(parents=True, exist_ok=True)


def build_dim_date(min_date, max_date):
    dates = pd.date_range(min_date, max_date, freq="D")
    dim_date = pd.DataFrame({"date": dates})
    dim_date["year"] = dim_date["date"].dt.year
    dim_date["month"] = dim_date["date"].dt.month
    dim_date["month_name"] = dim_date["date"].dt.strftime("%b")
    dim_date["quarter"] = dim_date["date"].dt.quarter
    dim_date["year_month"] = dim_date["date"].dt.to_period("M").astype(str)
    dim_date["day_of_week"] = dim_date["date"].dt.day_name()
    return dim_date


def main():
    master = pd.read_csv(CLEAN_DIR / "master_sales.csv", parse_dates=["order_date", "signup_date"])
    segments = pd.read_csv(OUT_DIR / "customer_segments.csv")

    # ---- FACT TABLE ----
    fact_cols = [
        "order_item_id", "order_id", "order_date", "customer_id", "product_id",
        "quantity", "unit_price", "discount", "sale_price", "revenue", "cost",
        "profit", "profit_margin_pct", "ship_mode",
    ]
    fact_sales = master[fact_cols].copy()
    fact_sales.to_csv(PBI_DIR / "fact_sales.csv", index=False)

    # ---- DIM CUSTOMERS (enriched with RFM segment) ----
    dim_customers = master.drop_duplicates("customer_id")[
        ["customer_id", "customer_name", "segment", "region", "signup_date"]
    ].merge(
        segments[["customer_id", "recency", "frequency", "monetary", "customer_segment"]],
        on="customer_id", how="left",
    )
    dim_customers.to_csv(PBI_DIR / "dim_customers.csv", index=False)

    # ---- DIM PRODUCTS ----
    dim_products = master.drop_duplicates("product_id")[
        ["product_id", "product_name", "category", "unit_cost", "unit_price"]
    ]
    dim_products.to_csv(PBI_DIR / "dim_products.csv", index=False)

    # ---- DIM DATE ----
    dim_date = build_dim_date(master["order_date"].min(), master["order_date"].max())
    dim_date.to_csv(PBI_DIR / "dim_date.csv", index=False)

    # ---- KPI SUMMARY (for a Power BI card / tooltip page, or quick reference) ----
    kpi_summary = pd.DataFrame([{
        "total_revenue": round(master["revenue"].sum(), 2),
        "total_profit": round(master["profit"].sum(), 2),
        "overall_margin_pct": round(master["profit"].sum() / master["revenue"].sum() * 100, 2),
        "total_orders": master["order_id"].nunique(),
        "total_customers": master["customer_id"].nunique(),
        "avg_order_value": round(master["revenue"].sum() / master["order_id"].nunique(), 2),
    }])
    kpi_summary.to_csv(PBI_DIR / "kpi_summary.csv", index=False)

    print("Power BI-ready files exported:")
    for f in sorted(PBI_DIR.glob("*.csv")):
        rows = sum(1 for _ in open(f)) - 1
        print(f"  {f.name:<20} {rows:>6} rows")
    print(f"\nFolder: {PBI_DIR}")
    print("\nIn Power BI Desktop: Get Data -> Text/CSV -> import all files above,")
    print("then build relationships:")
    print("  fact_sales[customer_id]  -> dim_customers[customer_id]")
    print("  fact_sales[product_id]   -> dim_products[product_id]")
    print("  fact_sales[order_date]   -> dim_date[date]")


if __name__ == "__main__":
    main()
