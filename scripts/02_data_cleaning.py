"""
02_data_cleaning.py
--------------------
Loads raw CSVs, cleans them (nulls, duplicates, dtypes, outliers),
and builds a single denormalized master transaction table
(one row per order line item) used by every downstream script.

Output: ../data/clean/master_sales.csv
"""

import pandas as pd
import numpy as np
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
CLEAN_DIR = Path(__file__).resolve().parent.parent / "data" / "clean"
CLEAN_DIR.mkdir(parents=True, exist_ok=True)


def load_and_clean():
    customers = pd.read_csv(RAW_DIR / "customers.csv", parse_dates=["signup_date"])
    products = pd.read_csv(RAW_DIR / "products.csv")
    orders = pd.read_csv(RAW_DIR / "orders.csv", parse_dates=["order_date"])
    order_items = pd.read_csv(RAW_DIR / "order_items.csv")

    # --- basic hygiene: drop exact duplicates, drop nulls in key columns ---
    for name, df, keys in [
        ("customers", customers, ["customer_id"]),
        ("products", products, ["product_id"]),
        ("orders", orders, ["order_id", "customer_id"]),
        ("order_items", order_items, ["order_item_id", "order_id", "product_id"]),
    ]:
        before = len(df)
        df.drop_duplicates(inplace=True)
        df.dropna(subset=keys, inplace=True)
        after = len(df)
        if before != after:
            print(f"  {name}: removed {before - after} duplicate/null-key rows")

    # --- sanity filters: no negative or zero quantity/price, no future dates ---
    order_items = order_items[(order_items["quantity"] > 0) & (order_items["sale_price"] > 0)]
    orders = orders[orders["order_date"] <= pd.Timestamp.today()]

    # --- normalize text fields ---
    customers["segment"] = customers["segment"].str.strip().str.title()
    customers["region"] = customers["region"].str.strip().str.title()
    products["category"] = products["category"].str.strip().str.title()

    return customers, products, orders, order_items


def build_master_table(customers, products, orders, order_items):
    df = (
        order_items
        .merge(orders, on="order_id", how="left")
        .merge(customers, on="customer_id", how="left", suffixes=("", "_cust"))
        .merge(products, on="product_id", how="left", suffixes=("", "_prod"))
    )

    # Recompute financials defensively (in case of merge issues) and add time dims
    df["revenue"] = (df["sale_price"] * df["quantity"]).round(2)
    df["cost"] = (df["unit_cost"] * df["quantity"]).round(2)
    df["profit"] = (df["revenue"] - df["cost"]).round(2)
    df["profit_margin_pct"] = np.where(df["revenue"] > 0, (df["profit"] / df["revenue"] * 100).round(2), 0)

    df["order_year"] = df["order_date"].dt.year
    df["order_month"] = df["order_date"].dt.to_period("M").astype(str)
    df["order_quarter"] = df["order_date"].dt.to_period("Q").astype(str)

    # Drop rows that failed to join to a valid customer/product (data integrity check)
    missing = df[df[["customer_name", "product_name"]].isna().any(axis=1)]
    if len(missing):
        print(f"  Dropping {len(missing)} rows with broken foreign keys")
    df = df.dropna(subset=["customer_name", "product_name"])

    cols = [
        "order_item_id", "order_id", "order_date", "order_year", "order_month", "order_quarter",
        "customer_id", "customer_name", "segment", "region", "signup_date",
        "product_id", "product_name", "category",
        "quantity", "unit_price", "discount", "sale_price", "unit_cost",
        "revenue", "cost", "profit", "profit_margin_pct", "ship_mode",
    ]
    return df[cols]


if __name__ == "__main__":
    print("Loading and cleaning raw data...")
    customers, products, orders, order_items = load_and_clean()

    print("Building master sales table (joins customers + products + orders + items)...")
    master = build_master_table(customers, products, orders, order_items)

    master.to_csv(CLEAN_DIR / "master_sales.csv", index=False)
    customers.to_csv(CLEAN_DIR / "customers_clean.csv", index=False)
    products.to_csv(CLEAN_DIR / "products_clean.csv", index=False)

    print(f"\nMaster table: {master.shape[0]} rows x {master.shape[1]} columns")
    print(f"Date range: {master['order_date'].min().date()} to {master['order_date'].max().date()}")
    print(f"Total revenue: ${master['revenue'].sum():,.2f}")
    print(f"Total profit:  ${master['profit'].sum():,.2f}")
    print(f"Saved to: {CLEAN_DIR}")
