"""
01_generate_data.py
--------------------
Generates a synthetic but realistic e-commerce dataset:
    - customers.csv   : customer master data (segment, region, signup date)
    - products.csv    : product master data (category, cost, price)
    - orders.csv       : order header data (order date, customer, region)
    - order_items.csv : order line items (product, quantity, price, cost -> profit)

Run this first. Output lands in ../data/raw/
"""

import numpy as np
import pandas as pd
from faker import Faker
from pathlib import Path
import random

RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)
random.seed(RANDOM_SEED)
fake = Faker()
Faker.seed(RANDOM_SEED)

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------
# 1. CUSTOMERS
# ---------------------------------------------------------------
N_CUSTOMERS = 800
REGIONS = ["North", "South", "East", "West", "Central"]
SEGMENTS = ["Consumer", "Corporate", "Small Business"]

customers = pd.DataFrame({
    "customer_id": [f"CUST-{i:05d}" for i in range(1, N_CUSTOMERS + 1)],
    "customer_name": [fake.name() for _ in range(N_CUSTOMERS)],
    "segment": np.random.choice(SEGMENTS, N_CUSTOMERS, p=[0.55, 0.25, 0.20]),
    "region": np.random.choice(REGIONS, N_CUSTOMERS),
    "signup_date": [fake.date_between(start_date="-3y", end_date="-30d") for _ in range(N_CUSTOMERS)],
})
customers.to_csv(OUT_DIR / "customers.csv", index=False)

# ---------------------------------------------------------------
# 2. PRODUCTS
# ---------------------------------------------------------------
CATEGORIES = {
    "Electronics": (40, 600),
    "Furniture": (60, 900),
    "Office Supplies": (5, 80),
    "Apparel": (10, 150),
    "Sports & Outdoors": (15, 250),
}

N_PRODUCTS = 150
products_rows = []
for i in range(1, N_PRODUCTS + 1):
    category = np.random.choice(list(CATEGORIES.keys()))
    low, high = CATEGORIES[category]
    unit_cost = round(np.random.uniform(low, high), 2)
    margin_pct = np.random.uniform(0.15, 0.55)  # cost -> price markup
    unit_price = round(unit_cost * (1 + margin_pct), 2)
    products_rows.append({
        "product_id": f"PROD-{i:04d}",
        "product_name": f"{category[:4].upper()}-{fake.word().capitalize()} {i}",
        "category": category,
        "unit_cost": unit_cost,
        "unit_price": unit_price,
    })
products = pd.DataFrame(products_rows)
products.to_csv(OUT_DIR / "products.csv", index=False)

# ---------------------------------------------------------------
# 3. ORDERS + ORDER ITEMS
# ---------------------------------------------------------------
N_ORDERS = 6000
start_date = pd.Timestamp("2023-01-01")
end_date = pd.Timestamp("2025-12-31")

order_dates = pd.to_datetime(
    np.random.randint(start_date.value // 10**9, end_date.value // 10**9, N_ORDERS),
    unit="s",
)

orders = pd.DataFrame({
    "order_id": [f"ORD-{i:06d}" for i in range(1, N_ORDERS + 1)],
    "customer_id": np.random.choice(customers["customer_id"], N_ORDERS),
    "order_date": order_dates,
    "ship_mode": np.random.choice(
        ["Standard", "Express", "Same Day"], N_ORDERS, p=[0.6, 0.3, 0.1]
    ),
})
orders["region"] = orders["customer_id"].map(customers.set_index("customer_id")["region"])
orders.to_csv(OUT_DIR / "orders.csv", index=False)

# Each order gets 1-4 line items
order_items_rows = []
item_id = 1
for order_id in orders["order_id"]:
    n_items = np.random.randint(1, 5)
    chosen_products = np.random.choice(products["product_id"], n_items, replace=False)
    for pid in chosen_products:
        prod = products.loc[products["product_id"] == pid].iloc[0]
        qty = np.random.randint(1, 8)
        discount = np.random.choice([0, 0.05, 0.1, 0.15, 0.2], p=[0.5, 0.2, 0.15, 0.1, 0.05])
        sale_price = round(prod["unit_price"] * (1 - discount), 2)
        order_items_rows.append({
            "order_item_id": f"OI-{item_id:07d}",
            "order_id": order_id,
            "product_id": pid,
            "quantity": qty,
            "unit_price": prod["unit_price"],
            "discount": discount,
            "sale_price": sale_price,          # price actually charged per unit
            "unit_cost": prod["unit_cost"],
        })
        item_id += 1

order_items = pd.DataFrame(order_items_rows)
order_items["revenue"] = (order_items["sale_price"] * order_items["quantity"]).round(2)
order_items["cost"] = (order_items["unit_cost"] * order_items["quantity"]).round(2)
order_items["profit"] = (order_items["revenue"] - order_items["cost"]).round(2)
order_items.to_csv(OUT_DIR / "order_items.csv", index=False)

print("Data generation complete.")
print(f"  customers.csv    -> {len(customers)} rows")
print(f"  products.csv     -> {len(products)} rows")
print(f"  orders.csv       -> {len(orders)} rows")
print(f"  order_items.csv  -> {len(order_items)} rows")
print(f"Saved to: {OUT_DIR}")
