-- ============================================================================
-- 05_views.sql
-- Reusable views that sit on top of the star schema. These are the objects
-- Power BI / any BI tool should connect to directly (rather than raw fact/dim
-- tables) since they pre-join dimensions and expose business-friendly columns.
-- ============================================================================

USE sales_analytics;

-- ----------------------------------------------------------------------------
-- VIEW: vw_sales_full
-- Fully denormalized sales view -- the primary import source for Power BI
-- when a single flat table is preferred over a live multi-table model.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_sales_full AS
SELECT
    f.sales_key,
    f.order_id,
    od.full_date        AS order_date,
    sd.full_date         AS ship_date,
    od.year_number       AS order_year,
    od.month_name        AS order_month,
    od.quarter_label      AS order_quarter,
    od.month_year_label   AS order_month_year,
    f.ship_mode,
    c.customer_id, c.customer_name, c.segment,
    r.region, r.country, c.state, c.city,
    p.product_id, p.product_name, p.category, p.sub_category,
    sp.salesperson_name,
    f.sales, f.quantity, f.discount, f.profit, f.profit_margin,
    DATEDIFF(sd.full_date, od.full_date) AS shipping_delay_days
FROM fact_sales f
JOIN dim_date od         ON od.date_key = f.order_date_key
JOIN dim_date sd         ON sd.date_key = f.ship_date_key
JOIN dim_customer c      ON c.customer_key = f.customer_key
JOIN dim_product p       ON p.product_key = f.product_key
JOIN dim_region r        ON r.region_key = f.region_key
JOIN dim_salesperson sp  ON sp.salesperson_key = f.salesperson_key;

-- ----------------------------------------------------------------------------
-- VIEW: vw_monthly_kpi
-- Executive-dashboard-ready monthly KPI summary
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_monthly_kpi AS
SELECT
    d.year_number,
    d.month_year_label,
    ROUND(SUM(f.sales), 2)  AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    COUNT(DISTINCT f.order_id) AS total_orders,
    ROUND(SUM(f.sales) / COUNT(DISTINCT f.order_id), 2) AS avg_order_value,
    ROUND(SUM(f.profit) / SUM(f.sales) * 100, 2) AS profit_margin_pct
FROM fact_sales f
JOIN dim_date d ON d.date_key = f.order_date_key
GROUP BY d.year_number, d.month_year_label;

-- ----------------------------------------------------------------------------
-- VIEW: vw_category_performance
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_category_performance AS
SELECT
    p.category, p.sub_category,
    ROUND(SUM(f.sales), 2)  AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    SUM(f.quantity)          AS total_units,
    ROUND(SUM(f.profit) / SUM(f.sales) * 100, 2) AS profit_margin_pct
FROM fact_sales f
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY p.category, p.sub_category;

-- ----------------------------------------------------------------------------
-- VIEW: vw_customer_summary
-- One row per customer with lifetime metrics (feeds Customer Insights page)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_customer_summary AS
SELECT
    c.customer_id, c.customer_name, c.segment, c.country, c.state, c.city,
    COUNT(DISTINCT f.order_id)  AS total_orders,
    ROUND(SUM(f.sales), 2)      AS lifetime_sales,
    ROUND(SUM(f.profit), 2)     AS lifetime_profit,
    ROUND(AVG(f.sales), 2)      AS avg_order_line_value,
    MIN(od.full_date)           AS first_order_date,
    MAX(od.full_date)           AS last_order_date
FROM fact_sales f
JOIN dim_customer c ON c.customer_key = f.customer_key
JOIN dim_date od ON od.date_key = f.order_date_key
GROUP BY c.customer_id, c.customer_name, c.segment, c.country, c.state, c.city;

-- ----------------------------------------------------------------------------
-- VIEW: vw_regional_performance
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_regional_performance AS
SELECT
    r.region, r.country,
    ROUND(SUM(f.sales), 2)  AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    COUNT(DISTINCT f.order_id) AS total_orders,
    ROUND(SUM(f.profit) / SUM(f.sales) * 100, 2) AS profit_margin_pct
FROM fact_sales f
JOIN dim_region r ON r.region_key = f.region_key
GROUP BY r.region, r.country;

-- ----------------------------------------------------------------------------
-- VIEW: vw_salesperson_performance
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_salesperson_performance AS
SELECT
    sp.salesperson_name,
    ROUND(SUM(f.sales), 2)  AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    COUNT(DISTINCT f.order_id) AS total_orders,
    RANK() OVER (ORDER BY SUM(f.sales) DESC) AS sales_rank
FROM fact_sales f
JOIN dim_salesperson sp ON sp.salesperson_key = f.salesperson_key
GROUP BY sp.salesperson_name;

-- Example usage:
-- SELECT * FROM vw_sales_full LIMIT 100;
-- SELECT * FROM vw_monthly_kpi ORDER BY month_year_label;
-- SELECT * FROM vw_customer_summary ORDER BY lifetime_sales DESC LIMIT 20;
