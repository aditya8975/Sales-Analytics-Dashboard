# 📊 Sales Analytics Dashboard

An end-to-end retail sales analytics project covering the full BI lifecycle:
synthetic data generation → Python data cleaning & feature engineering →
exploratory data analysis → MySQL star-schema data warehouse → 30 business SQL
queries → Power BI executive dashboard.

Built as a portfolio project demonstrating a realistic analyst workflow on a
55,000+ record multi-year, multi-region retail dataset.

---

## Table of Contents
- [Business Problem](#business-problem)
- [Dataset](#dataset)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [ETL Process](#etl-process)
- [SQL Analysis](#sql-analysis)
- [Python Analysis](#python-analysis--eda)
- [Power BI Dashboard](#power-bi-dashboard)
- [Business Insights](#business-insights)
- [How to Run](#how-to-run)
- [Future Improvements](#future-improvements)

---

---
![Project Home](images/01_monthly_sales_trend.png)
---
---
![Project Home](images/02_monthly_profit_trend.png)
---
---
![Project Home](images/03_category_distribution.png)
---
---
![Project Home](images/04_region_performance.png)
---
---
![Project Home](images/05_customer_analysis.png)
---
---
![Project Home](images/06_correlation_heatmap.png)
---
---
![Project Home](images/07_top_products.png)
---
---
![Project Home](images/08_top_customers.png)
---
---
![Project Home](images/09_profit_margin_by_category.png)
---
---
![Project Home](images/10_shipmode_ordersize.png)
---


## Business Problem

A global retail company sells Furniture, Technology, and Office Supplies
across four regions (North America, Europe, Asia Pacific, Middle East &
Africa) through a direct sales team. Leadership has no centralized way to
answer basic but critical questions:

- Which regions, categories, and salespeople actually drive profit — not just revenue?
- Are discounts eroding margin faster than they're growing volume?
- Who are the highest-value customers, and are we retaining them?
- Which products are quietly losing money on every sale?
- Is shipping performance (delays) affecting specific regions or products?

This project builds the analytics stack needed to answer these questions:
a clean structured dataset, a proper dimensional data warehouse, a library
of business SQL queries, and an executive Power BI dashboard.

---

## Dataset

The dataset is a **synthetically generated, realistic retail transactions
dataset** (`python/01_data_generation.py`) modeled on the structure of the
well-known "Superstore" sales dataset, scaled up and enriched:

| Property | Value |
|---|---|
| Records generated (raw) | 55,550 |
| Records after cleaning | 54,836 |
| Date range | Jan 2021 – Dec 2024 |
| Unique customers | 3,200 |
| Unique products | 45 across 3 categories / 15 sub-categories |
| Regions | North America, Europe, Asia Pacific, Middle East & Africa |
| Fields | Order ID, Order Date, Ship Date, Customer ID/Name, Segment, Country, State, City, Product ID/Name, Category, Sub-Category, Sales, Quantity, Discount, Profit, Salesperson, Region |

**Why synthetic data?** It's generated with controllable, realistic business
logic (category-specific pricing and margins, regional distribution,
seasonal order volume) **and intentionally seeded with real-world data
quality problems** — missing values, duplicates, inconsistent casing,
currency-formatted numeric strings, invalid dates, and outliers — so the
cleaning pipeline demonstrates genuine, non-trivial data engineering rather
than running against an already-pristine CSV.

---

## Architecture

```
                ┌───────────────────────┐
                │  01_data_generation.py│
                │  (synthetic raw data) │
                └───────────┬───────────┘
                            │  data/raw/sales_data_raw.csv
                            ▼
                ┌───────────────────────┐
                │  02_data_cleaning.py  │
                │  clean + engineer     │
                └───────────┬───────────┘
                            │  data/processed/sales_data_cleaned.csv
              ┌─────────────┼──────────────┐
              ▼                            ▼
  ┌───────────────────────┐   ┌───────────────────────────┐
  │  03_eda_analysis.py   │   │ 04_mysql_etl_load.py       │
  │  charts (images/)     │   │ (or SQL LOAD DATA INFILE)  │
  └───────────────────────┘   └─────────────┬──────────────┘
                                             ▼
                              ┌───────────────────────────┐
                              │   MySQL: sales_analytics   │
                              │ Star Schema (Fact + 5 Dims)│
                              └─────────────┬──────────────┘
                                             ▼
                              ┌───────────────────────────┐
                              │      Power BI Dashboard    │
                              │ 5 pages, DAX, drillthrough │
                              └───────────────────────────┘
```

---

## Project Structure

```
Sales-Analytics-Dashboard/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── raw/                     # generated raw data (with intentional issues)
│   └── processed/               # cleaned, feature-engineered data
├── python/
│   ├── 01_data_generation.py    # synthetic dataset generator
│   ├── 02_data_cleaning.py      # cleaning + feature engineering pipeline
│   ├── 03_eda_analysis.py       # EDA charts
│   └── 04_mysql_etl_load.py     # loads cleaned CSV into MySQL star schema
├── sql/
│   ├── 01_create_tables.sql     # star schema DDL
│   ├── 02_staging_table.sql     # staging table + LOAD DATA INFILE option
│   ├── 03_populate_dimensions_fact.sql
│   ├── 04_business_queries.sql  # 30 business queries (joins/CTE/window fns)
│   └── 05_views.sql             # BI-facing views
├── powerbi/
│   ├── DAX_Measures.md          # full DAX measure library
│   └── Dashboard_Build_Guide.md # page-by-page dashboard build spec
└── images/                      # exported chart PNGs
```

---

## ETL Process

1. **Extract** — `01_data_generation.py` produces the raw dataset (in a real
   project this stage would pull from POS systems, ERP exports, or a CRM).
2. **Transform** — `02_data_cleaning.py` performs:
   - Text normalization (trim whitespace, consistent Title Case)
   - Type correction (`"$1,234.50"` → `1234.50`, `"20%"` → `0.20`)
   - Invalid/malformed date handling (drop unrecoverable, impute missing ship dates using median shipping lag by ship mode)
   - Missing value imputation (category-specific strategies — see docstrings in the script — rather than blanket drop or blanket mean-fill)
   - Duplicate removal (547 duplicate rows removed)
   - Outlier treatment via IQR-based winsorization (caps extreme values rather than deleting rows, preserving order/customer counts)
   - Feature engineering: `Profit Margin`, `Order Year/Month/Quarter`, `Order Month-Year`, `Shipping Delay (Days)`, `Unit Price`, `Order Size Category`
3. **Load** — `04_mysql_etl_load.py` loads the cleaned CSV into a `staging_sales`
   table, then populates the dimensional model (`sql/03_populate_dimensions_fact.sql`)
   with proper surrogate keys and foreign key relationships.

---

## SQL Analysis

The database (`sales_analytics`) is modeled as a **star schema**:

- `fact_sales` — one row per order line, with FKs to every dimension
- `dim_date` — full generated calendar (2021–2025) for time intelligence
- `dim_customer`, `dim_product`, `dim_region`, `dim_salesperson`

`sql/04_business_queries.sql` contains **30 business queries** organized into
7 sections, demonstrating:
- Multi-table `JOIN`s across the full star schema
- `GROUP BY` aggregations (revenue, profit, margin by every dimension)
- **CTEs**: customer lifetime value tiers, new-vs-returning customer analysis, month-over-month growth
- **Window functions**: `RANK()`, `DENSE_RANK()`, `ROW_NUMBER()`, `NTILE()`, `LAG()`, running totals and YTD via `SUM() OVER()`, 3-month moving average via a windowed frame
- Risk/operational queries: SLA-breach shipping delays, high-discount/negative-margin order flags

`sql/05_views.sql` defines 6 reusable views (`vw_sales_full`, `vw_monthly_kpi`,
`vw_category_performance`, `vw_customer_summary`, `vw_regional_performance`,
`vw_salesperson_performance`) that serve as the direct import source for
Power BI.

---

## Python Analysis & EDA

`python/03_eda_analysis.py` generates 10 professional charts (saved to
`images/`):

| # | Chart | Insight |
|---|---|---|
| 1 | Monthly Sales Trend | ![Sales Trend](images/01_monthly_sales_trend.png) |
| 2 | Monthly Profit Trend | Profit tracks sales closely with a few negative-margin months |
| 3 | Category Distribution | Sales share across Furniture / Technology / Office Supplies |
| 4 | Region Performance | Sales vs Profit side-by-side by region |
| 5 | Customer Analysis | Segment split + order value distribution |
| 6 | Correlation Heatmap | Relationships between Sales, Discount, Profit, Margin |
| 7 | Top 10 Products | Highest-revenue SKUs |
| 8 | Top 10 Customers | Highest lifetime-value accounts |
| 9 | Profit Margin by Category | Highlights which category is least profitable |
| 10 | Ship Mode / Order Size | Sales split by fulfillment speed and order size tier |

---

## Power BI Dashboard

Full build instructions and every DAX measure are in
[`powerbi/Dashboard_Build_Guide.md`](powerbi/Dashboard_Build_Guide.md) and
[`powerbi/DAX_Measures.md`](powerbi/DAX_Measures.md). The `.pbix` itself has to
be assembled in Power BI Desktop (a binary Power BI file can't be generated
outside the app), but every measure, relationship, and page layout is fully
specified — it's a copy/build exercise, not a design one.

**5 Pages:**
1. **Executive Dashboard** — Total Sales, Total Profit, Total Orders, AOV, Profit Margin, YoY trend
2. **Sales Performance** — Monthly sales, sales by region/category, salesperson leaderboard
3. **Customer Insights** — Top customers, segment split, repeat customer rate
4. **Product Analysis** — Top/bottom products, profit by category
5. **Geographic Dashboard** — Sales map, regional comparison

Includes bookmarks, report-page tooltips, synced slicers, drillthrough pages,
dynamic titles, and conditional formatting (see build guide for the full checklist).

---

## Business Insights

Based on the cleaned dataset (54,836 order lines, 2021–2024):

- **Total Sales: $174.0M** | **Total Profit: $25.8M** | **Overall Margin: 14.85%**
- **Average Order Value: $3,173.76** across 54,836 orders
- **Technology** is the best-selling category by revenue
- **Furniture** has the lowest profit margin of the three categories — a
  strong candidate for pricing or discount-policy review
- **North America** is the top-performing region by sales
- A meaningful share of orders carry **discounts ≥30% combined with negative
  profit margin** (see Query #30) — a concrete, actionable discount-governance finding
- Same Day and First Class shipping show materially shorter delay windows,
  useful for evaluating fulfillment SLAs by region (Query #28/#29)

---

## How to Run

```bash
# 1. Clone and set up environment
git clone https://github.com/<your-username>/sales-analytics-dashboard.git
cd sales-analytics-dashboard
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2. Generate and clean the data
cd python
python 01_data_generation.py
python 02_data_cleaning.py
python 03_eda_analysis.py

# 3. Set up MySQL
mysql -u root -p < ../sql/01_create_tables.sql
mysql -u root -p < ../sql/02_staging_table.sql
# Load cleaned CSV into staging via LOAD DATA INFILE (see 02_staging_table.sql)
# OR run the portable Python loader instead:
python 04_mysql_etl_load.py
mysql -u root -p < ../sql/04_business_queries.sql
mysql -u root -p < ../sql/05_views.sql

# 4. Build the Power BI dashboard
# Open Power BI Desktop -> connect to MySQL (sales_analytics) or the cleaned CSV
# Follow powerbi/Dashboard_Build_Guide.md
```

---

## Future Improvements

- Automate the ETL with **Apache Airflow** for scheduled refreshes
- Add a **forecasting model** (Prophet or ARIMA) for next-quarter sales prediction
- Deploy the MySQL warehouse to a cloud instance (RDS/Cloud SQL) and connect
  Power BI Service for scheduled cloud refresh instead of local Import mode
- Add **RFM customer segmentation** as a dedicated Python module feeding a
  new Power BI page
- Add **unit tests** (pytest) for the cleaning pipeline's transformation functions
- Containerize the MySQL + ETL stack with **Docker Compose** for one-command setup

---

## Tech Stack

`Python` · `Pandas` · `NumPy` · `Matplotlib` · `Seaborn` · `MySQL` · `SQLAlchemy` · `Power BI` · `DAX`

## License

MIT — see [LICENSE](LICENSE).
