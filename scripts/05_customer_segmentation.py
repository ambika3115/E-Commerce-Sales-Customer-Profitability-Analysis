"""
05_customer_segmentation.py
------------------------------
Customer profitability & segmentation analysis using RFM
(Recency, Frequency, Monetary) features + KMeans clustering.
This adds a data-science layer on top of the raw "segment" label
already in the data, identifying behavioral customer groups
(e.g. "Champions", "At Risk", "Low Value") for retention strategy.

Output: ../outputs/customer_segments.csv
        ../outputs/charts/customer_segments.png
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from pathlib import Path

CLEAN_DIR = Path(__file__).resolve().parent.parent / "data" / "clean"
OUT_DIR = Path(__file__).resolve().parent.parent / "outputs"
CHART_DIR = OUT_DIR / "charts"
OUT_DIR.mkdir(parents=True, exist_ok=True)

N_CLUSTERS = 4
CLUSTER_LABELS = {
    # will be assigned dynamically based on cluster profile, this is just a fallback
}


def build_rfm(df):
    snapshot_date = df["order_date"].max() + pd.Timedelta(days=1)

    rfm = df.groupby("customer_id").agg(
        recency=("order_date", lambda x: (snapshot_date - x.max()).days),
        frequency=("order_id", "nunique"),
        monetary=("revenue", "sum"),
        total_profit=("profit", "sum"),
    ).reset_index()

    meta = df.drop_duplicates("customer_id")[["customer_id", "customer_name", "segment", "region"]]
    rfm = rfm.merge(meta, on="customer_id", how="left")
    return rfm


def cluster_customers(rfm):
    features = rfm[["recency", "frequency", "monetary"]].copy()
    features_log = np.log1p(features)  # reduce skew

    scaler = StandardScaler()
    scaled = scaler.fit_transform(features_log)

    km = KMeans(n_clusters=N_CLUSTERS, random_state=42, n_init=10)
    rfm["cluster"] = km.fit_predict(scaled)

    # Rank clusters by monetary value to assign human-readable labels
    cluster_profile = rfm.groupby("cluster")[["recency", "frequency", "monetary"]].mean()
    cluster_profile = cluster_profile.sort_values("monetary", ascending=False)

    ranked_labels = ["Champions", "Loyal Customers", "Potential / At Risk", "Low Value / Lost"]
    label_map = {cluster_id: ranked_labels[i] for i, cluster_id in enumerate(cluster_profile.index)}
    rfm["customer_segment"] = rfm["cluster"].map(label_map)

    return rfm, cluster_profile.assign(segment_name=[label_map[i] for i in cluster_profile.index])


def plot_segments(rfm):
    fig, ax = plt.subplots(figsize=(9, 6))
    sns.scatterplot(
        data=rfm, x="frequency", y="monetary", hue="customer_segment",
        size="recency", sizes=(20, 200), alpha=0.7, palette="Set2", ax=ax,
    )
    ax.set_title("Customer Segments (RFM + KMeans)")
    ax.set_xlabel("Order Frequency")
    ax.set_ylabel("Total Revenue ($)")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "customer_segments.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    master = pd.read_csv(CLEAN_DIR / "master_sales.csv", parse_dates=["order_date"])

    print("Building RFM features per customer...")
    rfm = build_rfm(master)

    print(f"Clustering {len(rfm)} customers into {N_CLUSTERS} behavioral segments...")
    rfm, profile = cluster_customers(rfm)

    print("\nCluster profile (avg values):")
    print(profile.to_string())

    print("\nSegment sizes:")
    print(rfm["customer_segment"].value_counts().to_string())

    rfm.to_csv(OUT_DIR / "customer_segments.csv", index=False)
    plot_segments(rfm)

    print(f"\nSaved: {OUT_DIR / 'customer_segments.csv'}")
    print(f"Saved: {CHART_DIR / 'customer_segments.png'}")
