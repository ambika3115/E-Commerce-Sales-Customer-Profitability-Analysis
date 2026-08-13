"""
04_eda_kpi_analysis.py
------------------------
Python-side exploratory data analysis and KPI/trend analysis
(complements the SQL analysis). Produces:
    - Summary KPI printout
    - Monthly revenue/profit trend chart
    - Top products / regions / segments charts
    - Sales growth (MoM %) chart
Charts are saved as PNGs in ../outputs/charts/
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

CLEAN_DIR = Path(__file__).resolve().parent.parent / "data" / "clean"
CHART_DIR = Path(__file__).resolve().parent.parent / "outputs" / "charts"
CHART_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid")
PALETTE = "viridis"


def load_data():
    return pd.read_csv(CLEAN_DIR / "master_sales.csv", parse_dates=["order_date", "signup_date"])


def print_kpi_summary(df):
    total_revenue = df["revenue"].sum()
    total_profit = df["profit"].sum()
    margin = total_profit / total_revenue * 100
    n_orders = df["order_id"].nunique()
    n_customers = df["customer_id"].nunique()
    aov = total_revenue / n_orders

    print("=" * 50)
    print("KPI SUMMARY")
    print("=" * 50)
    print(f"Total Revenue        : ${total_revenue:,.2f}")
    print(f"Total Profit         : ${total_profit:,.2f}")
    print(f"Overall Profit Margin: {margin:.2f}%")
    print(f"Total Orders         : {n_orders:,}")
    print(f"Total Customers      : {n_customers:,}")
    print(f"Avg Order Value      : ${aov:,.2f}")
    print("=" * 50, "\n")


def monthly_trend_chart(df):
    monthly = df.groupby("order_month")[["revenue", "profit"]].sum().reset_index()
    monthly["revenue_growth_pct"] = monthly["revenue"].pct_change() * 100

    fig, ax1 = plt.subplots(figsize=(12, 6))
    ax1.plot(monthly["order_month"], monthly["revenue"], marker="o", label="Revenue", color="#2563eb")
    ax1.plot(monthly["order_month"], monthly["profit"], marker="o", label="Profit", color="#16a34a")
    ax1.set_xticks(range(len(monthly)))
    ax1.set_xticklabels(monthly["order_month"], rotation=90, fontsize=7)
    ax1.set_ylabel("USD")
    ax1.set_title("Monthly Revenue & Profit Trend")
    ax1.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "monthly_revenue_profit_trend.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(12, 5))
    colors = ["#16a34a" if v >= 0 else "#dc2626" for v in monthly["revenue_growth_pct"].fillna(0)]
    ax.bar(monthly["order_month"], monthly["revenue_growth_pct"].fillna(0), color=colors)
    ax.set_xticks(range(len(monthly)))
    ax.set_xticklabels(monthly["order_month"], rotation=90, fontsize=7)
    ax.set_ylabel("MoM Revenue Growth (%)")
    ax.set_title("Month-over-Month Sales Growth")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "mom_sales_growth.png", dpi=150)
    plt.close(fig)

    monthly.to_csv(CHART_DIR.parent / "monthly_trend_python.csv", index=False)


def top_products_chart(df, n=10):
    top = df.groupby("product_name")["profit"].sum().nlargest(n).sort_values()
    fig, ax = plt.subplots(figsize=(9, 6))
    top.plot(kind="barh", ax=ax, color=sns.color_palette(PALETTE, n))
    ax.set_xlabel("Total Profit ($)")
    ax.set_title(f"Top {n} Products by Profit")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "top_products_by_profit.png", dpi=150)
    plt.close(fig)


def region_segment_charts(df):
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    region = df.groupby("region")[["revenue", "profit"]].sum().sort_values("revenue", ascending=False)
    region.plot(kind="bar", ax=axes[0], color=["#2563eb", "#16a34a"])
    axes[0].set_title("Revenue & Profit by Region")
    axes[0].set_ylabel("USD")
    axes[0].tick_params(axis="x", rotation=0)

    segment = df.groupby("segment")[["revenue", "profit"]].sum().sort_values("revenue", ascending=False)
    segment.plot(kind="bar", ax=axes[1], color=["#2563eb", "#16a34a"])
    axes[1].set_title("Revenue & Profit by Customer Segment")
    axes[1].tick_params(axis="x", rotation=0)

    fig.tight_layout()
    fig.savefig(CHART_DIR / "region_segment_performance.png", dpi=150)
    plt.close(fig)


def category_margin_chart(df):
    cat = df.groupby("category").agg(
        revenue=("revenue", "sum"), margin_pct=("profit_margin_pct", "mean")
    ).sort_values("revenue", ascending=False)

    fig, ax = plt.subplots(figsize=(9, 5))
    sns.scatterplot(
        data=cat.reset_index(), x="revenue", y="margin_pct", s=200,
        hue="category", ax=ax, legend=False, palette=PALETTE,
    )
    for _, row in cat.reset_index().iterrows():
        ax.text(row["revenue"], row["margin_pct"] + 0.2, row["category"], fontsize=9, ha="center")
    ax.set_xlabel("Total Revenue ($)")
    ax.set_ylabel("Avg Profit Margin (%)")
    ax.set_title("Category Performance: Revenue vs. Margin")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "category_revenue_vs_margin.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    df = load_data()
    print_kpi_summary(df)

    print("Generating charts...")
    monthly_trend_chart(df)
    top_products_chart(df)
    region_segment_charts(df)
    category_margin_chart(df)

    print(f"Charts saved to: {CHART_DIR}")
