-- ============================================================================
-- 03_populate_dimensions_fact.sql
-- Populates dim_date, dim_customer, dim_product, dim_region, dim_salesperson
-- from staging_sales, then loads fact_sales by joining staging to the
-- generated dimension surrogate keys.
-- ============================================================================

USE sales_analytics;

-- ----------------------------------------------------------------------------
-- DIM_DATE: generate a full calendar (2021-01-01 to 2025-12-31) using a
-- recursive CTE so time intelligence works even for dates with no orders yet.
-- The calendar spans 1,826 days, which exceeds MySQL's default recursion
-- depth of 1000, so we raise the session limit first.
-- ----------------------------------------------------------------------------
SET SESSION cte_max_recursion_depth = 5000;

INSERT INTO dim_date (date_key, full_date, day_of_month, day_name, week_of_year,
                       month_number, month_name, quarter_number, quarter_label,
                       year_number, month_year_label, is_weekend)
WITH RECURSIVE calendar AS (
    SELECT DATE('2021-01-01') AS dt
    UNION ALL
    SELECT dt + INTERVAL 1 DAY FROM calendar WHERE dt < '2025-12-31'
)
SELECT
    CAST(DATE_FORMAT(dt, '%Y%m%d') AS UNSIGNED)  AS date_key,
    dt                                            AS full_date,
    DAY(dt)                                       AS day_of_month,
    DATE_FORMAT(dt, '%a')                         AS day_name,
    WEEK(dt, 3)                                   AS week_of_year,
    MONTH(dt)                                     AS month_number,
    DATE_FORMAT(dt, '%b')                         AS month_name,
    QUARTER(dt)                                   AS quarter_number,
    CONCAT('Q', QUARTER(dt))                      AS quarter_label,
    YEAR(dt)                                      AS year_number,
    DATE_FORMAT(dt, '%Y-%m')                      AS month_year_label,
    IF(DAYOFWEEK(dt) IN (1,7), 1, 0)              AS is_weekend
FROM calendar;

-- ----------------------------------------------------------------------------
-- DIM_CUSTOMER
-- ----------------------------------------------------------------------------
INSERT INTO dim_customer (customer_id, customer_name, segment, country, state, city)
SELECT DISTINCT customer_id, customer_name, segment, country, state, city
FROM staging_sales;

-- ----------------------------------------------------------------------------
-- DIM_PRODUCT
-- ----------------------------------------------------------------------------
INSERT INTO dim_product (product_id, product_name, category, sub_category)
SELECT DISTINCT product_id, product_name, category, sub_category
FROM staging_sales;

-- ----------------------------------------------------------------------------
-- DIM_REGION
-- ----------------------------------------------------------------------------
INSERT INTO dim_region (region, country)
SELECT DISTINCT region, country
FROM staging_sales;

-- ----------------------------------------------------------------------------
-- DIM_SALESPERSON
-- ----------------------------------------------------------------------------
INSERT INTO dim_salesperson (salesperson_name)
SELECT DISTINCT salesperson
FROM staging_sales;

-- ----------------------------------------------------------------------------
-- FACT_SALES: join staging rows to surrogate keys across all dimensions
-- ----------------------------------------------------------------------------
INSERT INTO fact_sales (
    order_id, order_date_key, ship_date_key, customer_key, product_key,
    region_key, salesperson_key, ship_mode, sales, quantity, discount,
    profit, profit_margin
)
SELECT
    s.order_id,
    CAST(DATE_FORMAT(s.order_date, '%Y%m%d') AS UNSIGNED)   AS order_date_key,
    CAST(DATE_FORMAT(s.ship_date, '%Y%m%d') AS UNSIGNED)    AS ship_date_key,
    dc.customer_key,
    dp.product_key,
    dr.region_key,
    ds.salesperson_key,
    s.ship_mode,
    s.sales,
    s.quantity,
    s.discount,
    s.profit,
    s.profit_margin
FROM staging_sales s
JOIN dim_customer   dc ON dc.customer_id = s.customer_id
JOIN dim_product    dp ON dp.product_id  = s.product_id
JOIN dim_region     dr ON dr.region = s.region AND dr.country = s.country
JOIN dim_salesperson ds ON ds.salesperson_name = s.salesperson;

-- Quick sanity check after load
SELECT
    (SELECT COUNT(*) FROM fact_sales)      AS fact_rows,
    (SELECT COUNT(*) FROM dim_customer)    AS customers,
    (SELECT COUNT(*) FROM dim_product)     AS products,
    (SELECT COUNT(*) FROM dim_region)      AS regions,
    (SELECT COUNT(*) FROM dim_salesperson) AS salespeople;
