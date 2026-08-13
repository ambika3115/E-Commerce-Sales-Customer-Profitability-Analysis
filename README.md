# E-Commerce Sales & Customer Profitability Analysis

SQL + Python analysis of sales, customer, product, and profitability data, with
outputs prepared for an interactive Power BI dashboard.

## Project structure

```
ecommerce_analysis/
├── requirements.txt
├── run_pipeline.py              # runs everything in order
├── data/
│   ├── raw/                     # synthetic source data (customers, products, orders, order_items)
│   └── clean/                   # cleaned & merged master table + sqlite db
├── scripts/
│   ├── 01_generate_data.py      # creates the sample dataset (swap for your real data)
│   ├── 02_data_cleaning.py      # cleaning, joins, feature engineering -> master_sales.csv
│   ├── 03_sql_analysis.py       # SQL (SQLite) KPI/trend/top-N queries
│   ├── 04_eda_kpi_analysis.py   # Python EDA, KPI summary, matplotlib/seaborn charts
│   ├── 05_customer_segmentation.py  # RFM + KMeans customer segmentation
│   └── 06_export_powerbi.py     # exports a clean star schema for Power BI
└── outputs/
    ├── sql/                     # CSV results of each SQL query
    ├── charts/                  # PNG charts (trend, top products, segments...)
    ├── customer_segments.csv
    └── powerbi/                 # fact_sales, dim_customers, dim_products, dim_date, kpi_summary
```

## Setup (VS Code)

1. Open this folder in VS Code.
2. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the whole pipeline:
   ```bash
   python run_pipeline.py
   ```
   Or run each script individually, in order (01 → 06), if you want to inspect
   outputs at each stage.

## Using your own data instead of the synthetic dataset

Skip `01_generate_data.py` and drop your own `customers.csv`, `products.csv`,
`orders.csv`, and `order_items.csv` into `data/raw/` with the same column
names used in that script (or adjust `02_data_cleaning.py`'s column mapping).
Everything downstream (SQL analysis, EDA, segmentation, Power BI export)
works unchanged as long as `master_sales.csv` has the same schema.

## What each stage does

- **Data generation (01):** Builds a realistic 3-year e-commerce dataset —
  800 customers, 150 products across 5 categories, 6,000 orders, ~15K line
  items — with cost, price, and discount fields so profit is computable.
- **Cleaning (02):** Deduplicates, handles nulls/invalid rows, standardizes
  text fields, joins the four raw tables into one master fact table with
  revenue/cost/profit/margin and date dimensions already calculated.
- **SQL analysis (03):** Loads the master table into SQLite and answers the
  core business questions in pure SQL: overall KPIs, monthly trend & MoM
  growth, top products, region/segment/category performance, top customers,
  and low-margin products.
- **Python EDA (04):** Same KPIs from the Python/pandas side plus charts —
  monthly revenue & profit trend, MoM growth, top products by profit,
  region/segment comparison, category revenue-vs-margin.
- **Customer segmentation (05):** Computes RFM (Recency, Frequency,
  Monetary) features per customer and clusters them with KMeans into
  behavioral segments (Champions, Loyal, At Risk, Low Value/Lost) —
  this is the basis for retention recommendations.
- **Power BI export (06):** Writes a clean star schema
  (`fact_sales` + `dim_customers` + `dim_products` + `dim_date`) plus a
  `kpi_summary.csv`, ready to import directly into Power BI.

## Interactive dashboard (Streamlit)

A ready-to-run GUI, `dashboard.py`, turns the pipeline's outputs into an
interactive dashboard — no Power BI install required, and it's easy to
share (e.g. deploy free on Streamlit Community Cloud).

```bash
pip install -r requirements.txt   # now includes streamlit + plotly
python run_pipeline.py            # generate outputs/ if you haven't already
streamlit run dashboard.py
```

It opens in your browser at `http://localhost:8501` with a **sidebar of
filters** (region, category, customer segment, order-month range, plus a
one-click reset) that every chart and KPI on the page recomputes against
live — nothing is a static export:

- **Overview** — KPI cards (revenue, profit, margin, AOV, orders, customers),
  the monthly revenue/profit trend, MoM growth, and category revenue vs. margin.
- **Products** — top products by profit, a revenue-vs-margin scatter, and a
  highlighted table of the lowest-margin products worth re-pricing.
- **Regions** — revenue/profit by region plus a revenue-share breakdown.
- **Customers & Segments** — business segment performance, an interactive
  RFM scatter from the KMeans clustering, and the top customers by lifetime
  revenue. (The RFM section follows the region/segment filters only, since
  recency/frequency/monetary are lifetime measures, not tied to a month range.)
- **Recommendations** — a data-driven section that reads whatever's in
  view and surfaces the margin-vs-revenue mismatch, at-risk customers worth
  a win-back campaign, the lowest-margin SKUs worth re-pricing, and the
  Champions segment's share of profit — recalculated as you filter.

The dashboard reads directly from `data/clean/master_sales.csv` and
`outputs/customer_segments.csv`, so re-running `run_pipeline.py` with new
data and refreshing the browser updates it automatically — nothing to
edit in `dashboard.py` itself.

## Building the Power BI dashboard

1. Open Power BI Desktop → **Get Data → Text/CSV**.
2. Import all five files in `outputs/powerbi/`.
3. In **Model view**, create relationships:
   - `fact_sales[customer_id]` → `dim_customers[customer_id]` (many-to-one)
   - `fact_sales[product_id]` → `dim_products[product_id]` (many-to-one)
   - `fact_sales[order_date]` → `dim_date[date]` (many-to-one) — mark
     `dim_date` as a **Date table** for time intelligence (YTD, MoM, etc.)
4. Suggested pages/visuals:
   - **Overview:** KPI cards (Revenue, Profit, Margin %, AOV) from
     `kpi_summary.csv`; line chart of revenue/profit by month.
   - **Products:** Top products/categories by profit; low-margin product
     table (a filtered visual on `profit_margin_pct`).
   - **Regions:** Map or bar chart of revenue/profit by region.
   - **Customers:** `customer_segment` slicer; revenue & profit by segment;
     RFM scatter (frequency vs. monetary, sized/colored by recency).

## Sample business recommendations this analysis supports

- Prioritize marketing spend on the highest-margin categories/regions
  rather than the highest-revenue ones, where the two diverge.
- Launch a win-back campaign targeted at the "At Risk" and "Low Value/Lost"
  RFM segments before they churn completely.
- Review pricing/cost on the low-margin products identified in
  `low_margin_products.csv` — these sell in volume but barely turn a profit.
- Double down on the "Champions" segment with loyalty perks — they already
  drive a disproportionate share of profit.
