"""
Ledger — an interactive dashboard for the E-Commerce Sales & Customer
Profitability Analysis project.

Run with:
    streamlit run dashboard.py

Reads the row-level master table (data/clean/master_sales.csv) and the
RFM/KMeans customer segments (outputs/customer_segments.csv), and
recomputes every KPI/chart live from whatever the sidebar filters select
— using the same aggregation logic as scripts/03_sql_analysis.py, just
in pandas instead of SQL. Run `python run_pipeline.py` first if those
files don't exist yet.
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

# --------------------------------------------------------------------------
# Paths & page config
# --------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
CLEAN = BASE_DIR / "data" / "clean"
OUT = BASE_DIR / "outputs"

st.set_page_config(
    page_title="Ledger — E-Commerce Analytics",
    page_icon="🧾",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------------------------------------------------------
# Palette — "ledger" theme: warm paper background, ink-navy structure,
# amber for revenue, emerald for profit, coral for risk/low-margin.
# --------------------------------------------------------------------------
NAVY = "#0B1120"
NAVY_LIGHT = "#16233F"
PAPER = "#F6F4EE"
CARD = "#FFFFFF"
AMBER = "#E29A3C"
AMBER_DARK = "#B87A28"
EMERALD = "#2E9E80"
CORAL = "#D8574B"
VIOLET = "#8C6FB0"
INK = "#1E2430"
MUTED = "#767B87"
BORDER = "#E7E3D6"

CATEGORY_COLORS = [AMBER, EMERALD, "#5B7FA6", CORAL, VIOLET]
REC_COLORS = [AMBER, CORAL, EMERALD, VIOLET]

# --------------------------------------------------------------------------
# CSS
# --------------------------------------------------------------------------
st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Inter', sans-serif;
        color: {INK};
    }}
    .stApp {{
        background-color: {PAPER};
    }}
    #MainMenu, footer, header {{visibility: hidden;}}
    .block-container {{
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }}

    /* ---- Masthead ---- */
    .masthead {{
        background: linear-gradient(120deg, {NAVY} 0%, {NAVY_LIGHT} 100%);
        border-radius: 14px;
        padding: 28px 34px;
        margin-bottom: 14px;
        border-bottom: 4px solid {AMBER};
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 12px;
    }}
    .masthead h1 {{
        font-family: 'Space Grotesk', sans-serif;
        color: #F7F3E8;
        font-size: 1.9rem;
        font-weight: 700;
        margin: 0;
        letter-spacing: 0.2px;
    }}
    .masthead p {{
        color: #B9C0D4;
        margin: 4px 0 0 0;
        font-size: 0.92rem;
    }}
    .masthead .tag {{
        color: {AMBER};
        font-family: 'Space Grotesk', sans-serif;
        font-size: 0.75rem;
        letter-spacing: 2px;
        text-transform: uppercase;
        border: 1px solid {AMBER_DARK};
        border-radius: 20px;
        padding: 6px 14px;
    }}

    /* ---- Active-filter chip row ---- */
    .filter-strip {{
        font-family: 'Inter', sans-serif;
        font-size: 0.8rem;
        color: {MUTED};
        margin-bottom: 22px;
        padding: 8px 4px;
    }}
    .filter-strip b {{ color: {INK}; }}
    .filter-strip .chip {{
        display: inline-block;
        background: {CARD};
        border: 1px solid {BORDER};
        border-radius: 20px;
        padding: 3px 12px;
        margin: 2px 6px 2px 0;
        font-size: 0.78rem;
        color: {INK};
    }}

    /* ---- KPI stub cards ---- */
    .kpi-card {{
        background: {CARD};
        border: 1px solid {BORDER};
        border-radius: 10px;
        padding: 16px 18px 14px 18px;
        border-bottom: 2px dashed {BORDER};
        position: relative;
    }}
    .kpi-card .bar {{
        position: absolute;
        top: 0; left: 0;
        width: 100%; height: 4px;
        border-radius: 10px 10px 0 0;
    }}
    .kpi-eyebrow {{
        font-family: 'Space Grotesk', sans-serif;
        font-size: 0.7rem;
        letter-spacing: 1.4px;
        text-transform: uppercase;
        color: {MUTED};
        margin-bottom: 6px;
    }}
    .kpi-value {{
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.65rem;
        font-weight: 700;
        color: {INK};
        font-variant-numeric: tabular-nums;
        line-height: 1.1;
    }}
    .kpi-sub {{
        font-size: 0.78rem;
        color: {MUTED};
        margin-top: 4px;
    }}

    /* ---- Recommendation cards ---- */
    .rec-card {{
        background: {CARD};
        border: 1px solid {BORDER};
        border-left: 5px solid {AMBER};
        border-radius: 10px;
        padding: 18px 20px;
        height: 100%;
    }}
    .rec-icon {{ font-size: 1.4rem; margin-bottom: 6px; display:block; }}
    .rec-title {{
        font-family: 'Space Grotesk', sans-serif;
        font-weight: 700;
        font-size: 1.02rem;
        color: {INK};
        margin-bottom: 6px;
    }}
    .rec-body {{
        font-size: 0.87rem;
        color: {MUTED};
        line-height: 1.5;
    }}
    .rec-body b {{ color: {INK}; }}

    /* ---- Section labels ---- */
    .section-label {{
        font-family: 'Space Grotesk', sans-serif;
        font-size: 0.78rem;
        letter-spacing: 1.6px;
        text-transform: uppercase;
        color: {AMBER_DARK};
        margin: 6px 0 2px 0;
        border-top: 1px solid {BORDER};
        padding-top: 14px;
    }}
    .section-title {{
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.15rem;
        font-weight: 600;
        color: {INK};
        margin: 0 0 12px 0;
    }}

    /* ---- Tabs ---- */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 4px;
        border-bottom: 1px solid {BORDER};
    }}
    .stTabs [data-baseweb="tab"] {{
        font-family: 'Space Grotesk', sans-serif;
        font-weight: 600;
        font-size: 0.9rem;
        color: {MUTED};
        padding: 8px 4px;
    }}
    .stTabs [aria-selected="true"] {{
        color: {INK} !important;
        border-bottom: 3px solid {AMBER} !important;
    }}

    /* ---- Dataframes ---- */
    [data-testid="stDataFrame"] {{
        border: 1px solid {BORDER};
        border-radius: 8px;
    }}

    /* ---- Sidebar ---- */
    section[data-testid="stSidebar"] {{
        background-color: {NAVY};
    }}
    section[data-testid="stSidebar"] .stMarkdown, 
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] .stCaption {{
        color: #DCE1EE !important;
    }}
    section[data-testid="stSidebar"] hr {{
        border-color: #2A3654;
    }}
    section[data-testid="stSidebar"] .stButton button {{
        background-color: {NAVY_LIGHT};
        color: #F1EFE6 !important;
        border: 1px solid {AMBER_DARK};
        border-radius: 8px;
        width: 100%;
    }}
    section[data-testid="stSidebar"] .stButton button:hover {{
        border-color: {AMBER};
        color: {AMBER} !important;
    }}
    .sidebar-eyebrow {{
        font-family: 'Space Grotesk', sans-serif;
        font-size: 0.72rem;
        letter-spacing: 1.8px;
        text-transform: uppercase;
        color: {AMBER} !important;
        margin: 18px 0 8px 0;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

PLOTLY_FONT = dict(family="Inter, sans-serif", color=INK, size=12)


def base_layout(fig, height=360, legend=True):
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=30, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=PLOTLY_FONT,
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    fig.update_xaxes(showgrid=False, linecolor=BORDER)
    fig.update_yaxes(showgrid=True, gridcolor=BORDER, zeroline=False)
    return fig


def money(x, decimals=0):
    return f"${x:,.{decimals}f}"


def compact_money(x):
    if abs(x) >= 1_000_000:
        return f"${x / 1_000_000:,.2f}M"
    if abs(x) >= 1_000:
        return f"${x / 1_000:,.1f}K"
    return f"${x:,.0f}"


# --------------------------------------------------------------------------
# Data loading (raw, row-level — filters recompute everything from this)
# --------------------------------------------------------------------------
@st.cache_data
def load_data():
    master = pd.read_csv(CLEAN / "master_sales.csv", parse_dates=["order_date"])
    customers = pd.read_csv(OUT / "customer_segments.csv")
    return master, customers


try:
    master, customers_all = load_data()
except FileNotFoundError as e:
    st.error(
        f"Couldn't find the analysis outputs ({e.filename}).\n\n"
        "Run `python run_pipeline.py` from the project root first, "
        "then reload this dashboard."
    )
    st.stop()

# --------------------------------------------------------------------------
# Aggregation helpers — mirror scripts/03_sql_analysis.py's SQL exactly,
# just recomputed in pandas so they respond to the sidebar filters.
# --------------------------------------------------------------------------
def compute_kpis(df):
    if df.empty:
        return dict(total_revenue=0, total_profit=0, overall_margin_pct=0,
                     total_orders=0, total_customers=0, avg_order_value=0)
    total_revenue = df["revenue"].sum()
    total_profit = df["profit"].sum()
    total_orders = df["order_id"].nunique()
    return dict(
        total_revenue=total_revenue,
        total_profit=total_profit,
        overall_margin_pct=(total_profit * 100 / total_revenue) if total_revenue else 0,
        total_orders=total_orders,
        total_customers=df["customer_id"].nunique(),
        avg_order_value=(total_revenue / total_orders) if total_orders else 0,
    )


def compute_monthly(df):
    m = df.groupby("order_month", as_index=False).agg(revenue=("revenue", "sum"), profit=("profit", "sum"))
    m = m.sort_values("order_month")
    m["revenue_growth_pct"] = m["revenue"].pct_change() * 100
    return m


def compute_top_products(df, n=10):
    p = df.groupby(["product_name", "category"], as_index=False).agg(
        revenue=("revenue", "sum"), profit=("profit", "sum"), units_sold=("quantity", "sum")
    )
    return p.sort_values("profit", ascending=False).head(n)


def compute_region(df):
    r = df.groupby("region", as_index=False).agg(
        revenue=("revenue", "sum"), profit=("profit", "sum"), orders=("order_id", "nunique")
    )
    r["margin_pct"] = (r["profit"] * 100 / r["revenue"]).where(r["revenue"] != 0, 0)
    return r.sort_values("revenue", ascending=False)


def compute_category(df):
    c = df.groupby("category", as_index=False).agg(
        revenue=("revenue", "sum"), profit=("profit", "sum"), avg_margin_pct=("profit_margin_pct", "mean")
    )
    return c.sort_values("revenue", ascending=False)


def compute_segment_perf(df):
    s = df.groupby("segment", as_index=False).agg(
        revenue=("revenue", "sum"), profit=("profit", "sum"), customers=("customer_id", "nunique")
    )
    s["revenue_per_customer"] = (s["revenue"] / s["customers"]).where(s["customers"] != 0, 0)
    return s.sort_values("revenue", ascending=False)


def compute_low_margin(df, n=10, min_units=20):
    lm = df.groupby(["product_name", "category"], as_index=False).agg(
        revenue=("revenue", "sum"), avg_margin_pct=("profit_margin_pct", "mean"), units_sold=("quantity", "sum")
    )
    filtered = lm[lm["units_sold"] > min_units]
    if filtered.empty:
        filtered = lm
    return filtered.sort_values("avg_margin_pct", ascending=True).head(n)


def compute_top_customers(df, n=20):
    tc = df.groupby(["customer_id", "customer_name", "segment", "region"], as_index=False).agg(
        lifetime_revenue=("revenue", "sum"), lifetime_profit=("profit", "sum"), num_orders=("order_id", "nunique")
    )
    tc["avg_order_value"] = (tc["lifetime_revenue"] / tc["num_orders"]).where(tc["num_orders"] != 0, 0)
    return tc.sort_values("lifetime_profit", ascending=False).head(n)


# --------------------------------------------------------------------------
# Sidebar — filters live beside the dashboard, everything below reacts to them
# --------------------------------------------------------------------------
region_options = sorted(master["region"].unique())
category_options = sorted(master["category"].unique())
segment_options = sorted(master["segment"].unique())
month_options = sorted(master["order_month"].unique())

with st.sidebar:
    st.markdown("### 🧾 Ledger")
    st.caption("E-commerce sales & profitability console")

    st.markdown('<div class="sidebar-eyebrow">Filters</div>', unsafe_allow_html=True)

    if st.button("↺ Reset filters"):
        for k in ["flt_region", "flt_category", "flt_segment", "flt_months"]:
            st.session_state.pop(k, None)
        st.rerun()

    sel_region = st.multiselect("Region", region_options, default=region_options, key="flt_region")
    sel_category = st.multiselect("Category", category_options, default=category_options, key="flt_category")
    sel_segment = st.multiselect("Customer segment", segment_options, default=segment_options, key="flt_segment")
    sel_months = st.select_slider(
        "Order month range",
        options=month_options,
        value=(month_options[0], month_options[-1]),
        key="flt_months",
    )

    st.markdown("---")
    st.markdown(
        """
        **Pipeline**
        SQL (SQLite) + Python EDA + RFM/KMeans segmentation,
        exported to a Power BI-ready star schema.

        Every chart on this page is recomputed live from the filters
        above — nothing here is a static export.
        """
    )
    st.markdown("---")
    st.caption("Data refreshes automatically from `data/clean/` and `outputs/` each time the pipeline (`run_pipeline.py`) is re-run.")

# Guard against an empty selection instead of crashing on empty multiselects
eff_region = sel_region or region_options
eff_category = sel_category or category_options
eff_segment = sel_segment or segment_options

mask = (
    master["region"].isin(eff_region)
    & master["category"].isin(eff_category)
    & master["segment"].isin(eff_segment)
    & master["order_month"].between(sel_months[0], sel_months[1])
)
filtered = master[mask]

cust_mask = customers_all["region"].isin(eff_region) & customers_all["segment"].isin(eff_segment)
filtered_customers = customers_all[cust_mask]

filters_active = not (
    set(eff_region) == set(region_options)
    and set(eff_category) == set(category_options)
    and set(eff_segment) == set(segment_options)
    and sel_months == (month_options[0], month_options[-1])
)

if filtered.empty:
    st.warning("No data matches the current filters — widen your selection in the sidebar.")
    st.stop()

kpi = compute_kpis(filtered)

# --------------------------------------------------------------------------
# Masthead
# --------------------------------------------------------------------------
date_range = f"{sel_months[0]} → {sel_months[1]}"
st.markdown(
    f"""
    <div class="masthead">
        <div>
            <p style="color:{AMBER}; font-size:0.72rem; letter-spacing:2px; text-transform:uppercase; margin:0 0 4px 0;">Ledger · Analytics Console</p>
            <h1>E-Commerce Sales &amp; Profitability</h1>
            <p>{kpi['total_orders']:,} orders · {kpi['total_customers']:,} customers · {date_range}</p>
        </div>
        <div class="tag">{"Filtered view" if filters_active else "Full dataset"}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if filters_active:
    chips = "".join(
        f'<span class="chip">{label}</span>'
        for label in [
            f"Region: {', '.join(eff_region) if len(eff_region) < len(region_options) else 'All'}",
            f"Category: {', '.join(eff_category) if len(eff_category) < len(category_options) else 'All'}",
            f"Segment: {', '.join(eff_segment) if len(eff_segment) < len(segment_options) else 'All'}",
            f"Months: {sel_months[0]} – {sel_months[1]}",
        ]
    )
    st.markdown(f'<div class="filter-strip"><b>Active filters</b> &nbsp; {chips}</div>', unsafe_allow_html=True)

# --------------------------------------------------------------------------
# KPI row
# --------------------------------------------------------------------------
kpi_cols = st.columns(6)
kpi_display = [
    ("Total Revenue", compact_money(kpi["total_revenue"]), "in view", AMBER),
    ("Total Profit", compact_money(kpi["total_profit"]), f"{kpi['overall_margin_pct']:.1f}% margin", EMERALD),
    ("Avg Order Value", money(kpi["avg_order_value"], 2), "per order", "#5B7FA6"),
    ("Orders", f"{kpi['total_orders']:,}", "fulfilled", AMBER_DARK),
    ("Customers", f"{kpi['total_customers']:,}", "unique buyers", VIOLET),
    ("Margin", f"{kpi['overall_margin_pct']:.2f}%", "blended", EMERALD),
]
for col, (label, value, sub, color) in zip(kpi_cols, kpi_display):
    with col:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="bar" style="background:{color};"></div>
                <div class="kpi-eyebrow">{label}</div>
                <div class="kpi-value">{value}</div>
                <div class="kpi-sub">{sub}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.write("")

# --------------------------------------------------------------------------
# Tabs
# --------------------------------------------------------------------------
tab_overview, tab_products, tab_regions, tab_customers, tab_recs = st.tabs(
    ["📈  Overview", "🛒  Products", "🌍  Regions", "👥  Customers & Segments", "💡  Recommendations"]
)

# ---- Overview -------------------------------------------------------------
with tab_overview:
    left, right = st.columns([2, 1])

    with left:
        st.markdown('<div class="section-title">Monthly revenue &amp; profit</div>', unsafe_allow_html=True)
        m = compute_monthly(filtered)
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=m["order_month"], y=m["revenue"], name="Revenue",
            mode="lines", line=dict(color=AMBER, width=3),
            fill="tozeroy", fillcolor="rgba(226,154,60,0.12)",
        ))
        fig.add_trace(go.Scatter(
            x=m["order_month"], y=m["profit"], name="Profit",
            mode="lines", line=dict(color=EMERALD, width=3),
        ))
        fig.update_yaxes(tickprefix="$", tickformat=",.0f")
        base_layout(fig, height=340)
        st.plotly_chart(fig, width="stretch")

    with right:
        st.markdown('<div class="section-title">Month-over-month growth</div>', unsafe_allow_html=True)
        g = m.dropna(subset=["revenue_growth_pct"])
        colors = [EMERALD if v >= 0 else CORAL for v in g["revenue_growth_pct"]]
        fig2 = go.Figure(go.Bar(
            x=g["order_month"], y=g["revenue_growth_pct"],
            marker_color=colors,
        ))
        fig2.update_yaxes(ticksuffix="%")
        base_layout(fig2, height=340, legend=False)
        st.plotly_chart(fig2, width="stretch")

    st.markdown('<div class="section-title">Category revenue vs. margin</div>', unsafe_allow_html=True)
    c = compute_category(filtered)
    fig3 = go.Figure()
    fig3.add_trace(go.Bar(
        x=c["category"], y=c["revenue"], name="Revenue",
        marker_color=AMBER, yaxis="y1",
    ))
    fig3.add_trace(go.Scatter(
        x=c["category"], y=c["avg_margin_pct"], name="Avg margin %",
        mode="lines+markers", marker=dict(size=9, color=NAVY),
        line=dict(color=NAVY, width=2), yaxis="y2",
    ))
    fig3.update_layout(
        yaxis=dict(title="Revenue ($)", tickprefix="$", tickformat=",.0f"),
        yaxis2=dict(title="Margin %", overlaying="y", side="right", ticksuffix="%", showgrid=False),
    )
    base_layout(fig3, height=360)
    st.plotly_chart(fig3, width="stretch")

# ---- Products ---------------------------------------------------------
with tab_products:
    left, right = st.columns([1.2, 1])
    tp = compute_top_products(filtered)

    with left:
        st.markdown('<div class="section-title">Top products by profit</div>', unsafe_allow_html=True)
        tp_sorted = tp.sort_values("profit", ascending=True)
        fig4 = go.Figure(go.Bar(
            x=tp_sorted["profit"], y=tp_sorted["product_name"], orientation="h",
            marker_color=AMBER,
            customdata=tp_sorted[["category", "units_sold"]],
            hovertemplate="<b>%{y}</b><br>Profit: $%{x:,.0f}<br>Category: %{customdata[0]}<br>Units sold: %{customdata[1]}<extra></extra>",
        ))
        fig4.update_xaxes(tickprefix="$", tickformat=",.0f")
        base_layout(fig4, height=420, legend=False)
        st.plotly_chart(fig4, width="stretch")

    with right:
        st.markdown('<div class="section-title">Revenue vs. margin, top products</div>', unsafe_allow_html=True)
        fig5 = px.scatter(
            tp, x="revenue", y="profit", size="units_sold",
            color="category", color_discrete_sequence=CATEGORY_COLORS,
            hover_name="product_name",
        )
        fig5.update_xaxes(tickprefix="$", tickformat=",.0f")
        fig5.update_yaxes(tickprefix="$", tickformat=",.0f")
        base_layout(fig5, height=420)
        st.plotly_chart(fig5, width="stretch")

    st.markdown('<div class="section-title">Lowest-margin products — review pricing / cost</div>', unsafe_allow_html=True)
    lm = compute_low_margin(filtered)
    styled = (
        lm.style
        .background_gradient(subset=["avg_margin_pct"], cmap="Reds_r")
        .format({"revenue": "${:,.0f}", "avg_margin_pct": "{:.2f}%", "units_sold": "{:,}"})
    )
    st.dataframe(styled, width="stretch", hide_index=True)

# ---- Regions ------------------------------------------------------------
with tab_regions:
    left, right = st.columns([1.3, 1])
    r = compute_region(filtered)

    with left:
        st.markdown('<div class="section-title">Revenue &amp; profit by region</div>', unsafe_allow_html=True)
        fig6 = go.Figure()
        fig6.add_trace(go.Bar(x=r["region"], y=r["revenue"], name="Revenue", marker_color=AMBER))
        fig6.add_trace(go.Bar(x=r["region"], y=r["profit"], name="Profit", marker_color=EMERALD))
        fig6.update_yaxes(tickprefix="$", tickformat=",.0f")
        fig6.update_layout(barmode="group")
        base_layout(fig6, height=380)
        st.plotly_chart(fig6, width="stretch")

    with right:
        st.markdown('<div class="section-title">Share of revenue</div>', unsafe_allow_html=True)
        fig7 = px.pie(
            r, names="region", values="revenue", hole=0.55,
            color_discrete_sequence=CATEGORY_COLORS,
        )
        fig7.update_traces(textinfo="label+percent")
        base_layout(fig7, height=380, legend=False)
        st.plotly_chart(fig7, width="stretch")

    st.markdown('<div class="section-title">Region detail</div>', unsafe_allow_html=True)
    rdisp = r.style.format({
        "revenue": "${:,.0f}", "profit": "${:,.0f}",
        "margin_pct": "{:.2f}%", "orders": "{:,}",
    })
    st.dataframe(rdisp, width="stretch", hide_index=True)

# ---- Customers & Segments ------------------------------------------------
with tab_customers:
    st.markdown('<div class="section-title">Business segment performance</div>', unsafe_allow_html=True)
    sp = compute_segment_perf(filtered)
    left, right = st.columns([1.3, 1])
    with left:
        fig8 = go.Figure()
        fig8.add_trace(go.Bar(x=sp["segment"], y=sp["revenue"], name="Revenue", marker_color=AMBER))
        fig8.add_trace(go.Bar(x=sp["segment"], y=sp["profit"], name="Profit", marker_color=EMERALD))
        fig8.update_yaxes(tickprefix="$", tickformat=",.0f")
        fig8.update_layout(barmode="group")
        base_layout(fig8, height=320)
        st.plotly_chart(fig8, width="stretch")
    with right:
        fig9 = px.bar(
            sp.sort_values("revenue_per_customer"), x="revenue_per_customer", y="segment",
            orientation="h", color="segment", color_discrete_sequence=CATEGORY_COLORS,
        )
        fig9.update_xaxes(tickprefix="$", tickformat=",.0f", title="Revenue / customer")
        base_layout(fig9, height=320, legend=False)
        st.plotly_chart(fig9, width="stretch")

    st.markdown('<div class="section-title">RFM customer segmentation (KMeans)</div>', unsafe_allow_html=True)
    st.caption("RFM reflects each customer's full order history, so this section follows the Region and Segment filters only — not the month range.")

    left, right = st.columns([1, 1.3])
    with left:
        counts = filtered_customers["customer_segment"].value_counts().reset_index()
        counts.columns = ["customer_segment", "count"]
        fig10 = px.pie(
            counts, names="customer_segment", values="count", hole=0.55,
            color_discrete_sequence=CATEGORY_COLORS,
        )
        fig10.update_traces(textinfo="label+percent")
        base_layout(fig10, height=360, legend=False)
        st.plotly_chart(fig10, width="stretch")
    with right:
        fig11 = px.scatter(
            filtered_customers, x="frequency", y="monetary", color="customer_segment",
            size="total_profit", size_max=22, opacity=0.75,
            color_discrete_sequence=CATEGORY_COLORS,
            hover_data=["customer_name", "recency", "region"],
            labels={"frequency": "Orders (frequency)", "monetary": "Lifetime spend ($)"},
        )
        fig11.update_yaxes(tickprefix="$", tickformat=",.0f")
        base_layout(fig11, height=360)
        st.plotly_chart(fig11, width="stretch")

    st.markdown('<div class="section-title">Top customers by lifetime revenue (in filtered range)</div>', unsafe_allow_html=True)
    tc = compute_top_customers(filtered)
    tc.insert(0, "rank", range(1, len(tc) + 1))
    tc_styled = tc.style.format({
        "lifetime_revenue": "${:,.0f}", "lifetime_profit": "${:,.0f}",
        "avg_order_value": "${:,.2f}", "num_orders": "{:,}",
    }).background_gradient(subset=["lifetime_revenue"], cmap="Oranges")
    st.dataframe(tc_styled, width="stretch", hide_index=True)

# ---- Recommendations ------------------------------------------------------
with tab_recs:
    st.markdown('<div class="section-title">What the data in view is telling you</div>', unsafe_allow_html=True)
    st.caption("Every card below is computed live from the current filters — narrow the sidebar to a region, category, or time window to see the recommendation change with it.")

    rec_cards = []

    # 1. Margin vs. revenue leader
    cat_perf = compute_category(filtered)
    if not cat_perf.empty:
        top_margin = cat_perf.sort_values("avg_margin_pct", ascending=False).iloc[0]
        top_revenue = cat_perf.sort_values("revenue", ascending=False).iloc[0]
        if top_margin["category"] != top_revenue["category"]:
            rec_cards.append(dict(
                icon="🎯", color=AMBER,
                title=f"Shift spend toward {top_margin['category']}",
                body=(
                    f"<b>{top_margin['category']}</b> converts best in view at "
                    f"<b>{top_margin['avg_margin_pct']:.1f}% margin</b>, while "
                    f"<b>{top_revenue['category']}</b> leads on revenue "
                    f"({compact_money(top_revenue['revenue'])}) but only converts at "
                    f"{top_revenue['avg_margin_pct']:.1f}%. Marketing dollars chasing "
                    f"revenue alone are landing on the wrong category."
                ),
            ))
        else:
            rec_cards.append(dict(
                icon="🎯", color=EMERALD,
                title=f"{top_margin['category']} is already the clear leader",
                body=(
                    f"<b>{top_margin['category']}</b> tops both revenue "
                    f"({compact_money(top_revenue['revenue'])}) and margin "
                    f"({top_margin['avg_margin_pct']:.1f}%) in this view — protect its "
                    f"pricing and availability rather than diluting focus elsewhere."
                ),
            ))

    # 2. At-risk / low-value win-back
    if not filtered_customers.empty:
        risk = filtered_customers[filtered_customers["customer_segment"].isin(
            ["Potential / At Risk", "Low Value / Lost"]
        )]
        pct = len(risk) / len(filtered_customers) * 100
        at_stake = risk["monetary"].sum()
        rec_cards.append(dict(
            icon="⚠️", color=CORAL,
            title="Launch a win-back campaign",
            body=(
                f"<b>{len(risk):,} customers</b> ({pct:.0f}% of the base in view) sit in "
                f"<i>At Risk</i> or <i>Low Value / Lost</i> RFM segments, representing "
                f"<b>{compact_money(at_stake)}</b> in historical spend that's exposed to churn. "
                f"A targeted discount or re-engagement email is the standard next move here."
            ),
        ))

    # 3. Pricing review on worst-margin SKUs
    low = compute_low_margin(filtered, n=3)
    if not low.empty:
        names = ", ".join(low["product_name"].tolist())
        combined_rev = low["revenue"].sum()
        avg_margin = low["avg_margin_pct"].mean()
        rec_cards.append(dict(
            icon="🏷️", color=AMBER_DARK,
            title=f"Re-price {len(low)} low-margin SKUs",
            body=(
                f"<b>{names}</b> sell in volume but average just "
                f"<b>{avg_margin:.1f}% margin</b> on {compact_money(combined_rev)} of combined "
                f"revenue. Even a small cost or price adjustment here flows straight to profit."
            ),
        ))

    # 4. Champions loyalty
    if not filtered_customers.empty:
        champions = filtered_customers[filtered_customers["customer_segment"] == "Champions"]
        total_profit_base = filtered_customers["total_profit"].sum()
        share = (champions["total_profit"].sum() / total_profit_base * 100) if total_profit_base else 0
        cust_share = len(champions) / len(filtered_customers) * 100
        rec_cards.append(dict(
            icon="🏆", color=EMERALD,
            title="Protect and reward Champions",
            body=(
                f"<b>{len(champions):,} Champions</b> ({cust_share:.0f}% of the customer base in "
                f"view) drive <b>{share:.0f}% of profit</b>. Loyalty perks or early access aimed "
                f"at this group have an outsized return relative to the size of the group."
            ),
        ))

    if rec_cards:
        for i in range(0, len(rec_cards), 2):
            cols = st.columns(2)
            for col, rec in zip(cols, rec_cards[i:i + 2]):
                with col:
                    st.markdown(
                        f"""
                        <div class="rec-card" style="border-left-color:{rec['color']};">
                            <span class="rec-icon">{rec['icon']}</span>
                            <div class="rec-title">{rec['title']}</div>
                            <div class="rec-body">{rec['body']}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
            st.write("")
    else:
        st.info("Not enough data in the current filter selection to generate recommendations.")
