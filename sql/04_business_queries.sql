-- ============================================================================
-- 04_business_queries.sql
-- 25+ business analysis queries against the sales_analytics star schema.
-- Organized by theme: Revenue & Profit, Customers, Products, Regions,
-- Time Intelligence (CTEs/Window Functions), Salesperson Performance.
-- ============================================================================

USE sales_analytics;

-- ============================================================================
-- SECTION A: REVENUE & PROFIT OVERVIEW
-- ============================================================================

-- Q1. Total Sales, Profit, Orders, and overall Profit Margin
SELECT
    ROUND(SUM(sales), 2)  AS total_sales,
    ROUND(SUM(profit), 2) AS total_profit,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(SUM(profit) / SUM(sales) * 100, 2) AS overall_profit_margin_pct
FROM fact_sales;

-- Q2. Yearly Sales and Profit summary
SELECT
    d.year_number,
    ROUND(SUM(f.sales), 2)  AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    ROUND(SUM(f.profit) / SUM(f.sales) * 100, 2) AS profit_margin_pct
FROM fact_sales f
JOIN dim_date d ON d.date_key = f.order_date_key
GROUP BY d.year_number
ORDER BY d.year_number;

-- Q3. Monthly Sales trend (all years)
SELECT
    d.month_year_label,
    ROUND(SUM(f.sales), 2) AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit
FROM fact_sales f
JOIN dim_date d ON d.date_key = f.order_date_key
GROUP BY d.month_year_label
ORDER BY d.month_year_label;

-- Q4. Quarterly performance by year
SELECT
    d.year_number, d.quarter_label,
    ROUND(SUM(f.sales), 2) AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit
FROM fact_sales f
JOIN dim_date d ON d.date_key = f.order_date_key
GROUP BY d.year_number, d.quarter_label
ORDER BY d.year_number, d.quarter_label;

-- Q5. Average Order Value (AOV) overall and by year
SELECT
    d.year_number,
    ROUND(SUM(f.sales) / COUNT(DISTINCT f.order_id), 2) AS avg_order_value
FROM fact_sales f
JOIN dim_date d ON d.date_key = f.order_date_key
GROUP BY d.year_number
ORDER BY d.year_number;

-- ============================================================================
-- SECTION B: CATEGORY & PRODUCT ANALYSIS
-- ============================================================================

-- Q6. Sales and Profit by Category
SELECT
    p.category,
    ROUND(SUM(f.sales), 2)  AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    ROUND(SUM(f.profit) / SUM(f.sales) * 100, 2) AS profit_margin_pct
FROM fact_sales f
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY p.category
ORDER BY total_sales DESC;

-- Q7. Sales by Sub-Category within each Category
SELECT
    p.category, p.sub_category,
    ROUND(SUM(f.sales), 2) AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit
FROM fact_sales f
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY p.category, p.sub_category
ORDER BY p.category, total_sales DESC;

-- Q8. Top 10 Products by Sales
SELECT
    p.product_name, p.category,
    ROUND(SUM(f.sales), 2) AS total_sales,
    SUM(f.quantity) AS total_units_sold
FROM fact_sales f
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY p.product_name, p.category
ORDER BY total_sales DESC
LIMIT 10;

-- Q9. Bottom 10 Products by Sales (excluding zero-sale products)
SELECT
    p.product_name, p.category,
    ROUND(SUM(f.sales), 2) AS total_sales
FROM fact_sales f
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY p.product_name, p.category
ORDER BY total_sales ASC
LIMIT 10;

-- Q10. Products with negative overall profit (loss-making products)
SELECT
    p.product_name, p.category,
    ROUND(SUM(f.sales), 2) AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit
FROM fact_sales f
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY p.product_name, p.category
HAVING SUM(f.profit) < 0
ORDER BY total_profit ASC;

-- Q11. Discount impact on profit margin by category
SELECT
    p.category,
    ROUND(AVG(f.discount) * 100, 2) AS avg_discount_pct,
    ROUND(SUM(f.profit) / SUM(f.sales) * 100, 2) AS profit_margin_pct
FROM fact_sales f
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY p.category
ORDER BY avg_discount_pct DESC;

-- ============================================================================
-- SECTION C: CUSTOMER ANALYSIS
-- ============================================================================

-- Q12. Top 15 Customers by total Sales
SELECT
    c.customer_name, c.segment,
    ROUND(SUM(f.sales), 2) AS total_sales,
    COUNT(DISTINCT f.order_id) AS total_orders
FROM fact_sales f
JOIN dim_customer c ON c.customer_key = f.customer_key
GROUP BY c.customer_name, c.segment
ORDER BY total_sales DESC
LIMIT 15;

-- Q13. Sales and Profit by Customer Segment
SELECT
    c.segment,
    ROUND(SUM(f.sales), 2)  AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    COUNT(DISTINCT f.order_id) AS total_orders
FROM fact_sales f
JOIN dim_customer c ON c.customer_key = f.customer_key
GROUP BY c.segment
ORDER BY total_sales DESC;

-- Q14. Repeat customers (customers with more than one order)
SELECT
    c.customer_name,
    COUNT(DISTINCT f.order_id) AS order_count,
    ROUND(SUM(f.sales), 2) AS lifetime_sales
FROM fact_sales f
JOIN dim_customer c ON c.customer_key = f.customer_key
GROUP BY c.customer_name
HAVING COUNT(DISTINCT f.order_id) > 1
ORDER BY order_count DESC
LIMIT 20;

-- Q15. Customer Lifetime Value (CTE) ranked into value tiers
WITH customer_ltv AS (
    SELECT
        c.customer_id, c.customer_name,
        SUM(f.sales)  AS lifetime_sales,
        SUM(f.profit) AS lifetime_profit,
        COUNT(DISTINCT f.order_id) AS order_count
    FROM fact_sales f
    JOIN dim_customer c ON c.customer_key = f.customer_key
    GROUP BY c.customer_id, c.customer_name
)
SELECT
    customer_name, lifetime_sales, lifetime_profit, order_count,
    NTILE(4) OVER (ORDER BY lifetime_sales DESC) AS value_quartile
FROM customer_ltv
ORDER BY lifetime_sales DESC
LIMIT 25;

-- Q16. New vs Returning customer sales split by year (CTE)
WITH first_order AS (
    SELECT customer_key, MIN(d.year_number) AS first_year
    FROM fact_sales f
    JOIN dim_date d ON d.date_key = f.order_date_key
    GROUP BY customer_key
)
SELECT
    d.year_number,
    CASE WHEN d.year_number = fo.first_year THEN 'New Customer' ELSE 'Returning Customer' END AS customer_type,
    ROUND(SUM(f.sales), 2) AS total_sales,
    COUNT(DISTINCT f.customer_key) AS customer_count
FROM fact_sales f
JOIN dim_date d ON d.date_key = f.order_date_key
JOIN first_order fo ON fo.customer_key = f.customer_key
GROUP BY d.year_number, customer_type
ORDER BY d.year_number, customer_type;

-- ============================================================================
-- SECTION D: REGIONAL / GEOGRAPHIC ANALYSIS
-- ============================================================================

-- Q17. Sales and Profit by Region
SELECT
    r.region,
    ROUND(SUM(f.sales), 2)  AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    ROUND(SUM(f.profit) / SUM(f.sales) * 100, 2) AS profit_margin_pct
FROM fact_sales f
JOIN dim_region r ON r.region_key = f.region_key
GROUP BY r.region
ORDER BY total_sales DESC;

-- Q18. Top 10 States by Sales
SELECT
    c.state, c.country,
    ROUND(SUM(f.sales), 2) AS total_sales
FROM fact_sales f
JOIN dim_customer c ON c.customer_key = f.customer_key
GROUP BY c.state, c.country
ORDER BY total_sales DESC
LIMIT 10;

-- Q19. Country-level performance ranked within each Region (window function)
SELECT region, country, total_sales, region_rank
FROM (
    SELECT
        r.region, r.country,
        ROUND(SUM(f.sales), 2) AS total_sales,
        RANK() OVER (PARTITION BY r.region ORDER BY SUM(f.sales) DESC) AS region_rank
    FROM fact_sales f
    JOIN dim_region r ON r.region_key = f.region_key
    GROUP BY r.region, r.country
) ranked
WHERE region_rank <= 3
ORDER BY region, region_rank;

-- Q20. City-level Sales concentration (top 5 cities per region using window function)
SELECT region, city, total_sales, city_rank
FROM (
    SELECT
        r.region, c.city,
        ROUND(SUM(f.sales), 2) AS total_sales,
        ROW_NUMBER() OVER (PARTITION BY r.region ORDER BY SUM(f.sales) DESC) AS city_rank
    FROM fact_sales f
    JOIN dim_region r ON r.region_key = f.region_key
    JOIN dim_customer c ON c.customer_key = f.customer_key
    GROUP BY r.region, c.city
) ranked
WHERE city_rank <= 5
ORDER BY region, city_rank;

-- ============================================================================
-- SECTION E: SALESPERSON PERFORMANCE
-- ============================================================================

-- Q21. Salesperson performance ranking
SELECT
    sp.salesperson_name,
    ROUND(SUM(f.sales), 2)  AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    COUNT(DISTINCT f.order_id) AS total_orders,
    RANK() OVER (ORDER BY SUM(f.sales) DESC) AS sales_rank
FROM fact_sales f
JOIN dim_salesperson sp ON sp.salesperson_key = f.salesperson_key
GROUP BY sp.salesperson_name
ORDER BY sales_rank;

-- Q22. Salesperson performance by Category (which rep sells what best)
SELECT
    sp.salesperson_name, p.category,
    ROUND(SUM(f.sales), 2) AS total_sales
FROM fact_sales f
JOIN dim_salesperson sp ON sp.salesperson_key = f.salesperson_key
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY sp.salesperson_name, p.category
ORDER BY sp.salesperson_name, total_sales DESC;

-- ============================================================================
-- SECTION F: TIME INTELLIGENCE (WINDOW FUNCTIONS)
-- ============================================================================

-- Q23. Running total (cumulative) Sales by month
SELECT
    d.month_year_label,
    ROUND(SUM(f.sales), 2) AS monthly_sales,
    ROUND(SUM(SUM(f.sales)) OVER (ORDER BY d.month_year_label), 2) AS running_total_sales
FROM fact_sales f
JOIN dim_date d ON d.date_key = f.order_date_key
GROUP BY d.month_year_label
ORDER BY d.month_year_label;

-- Q24. Month-over-Month Sales Growth % (LAG window function)
WITH monthly AS (
    SELECT
        d.month_year_label,
        SUM(f.sales) AS monthly_sales
    FROM fact_sales f
    JOIN dim_date d ON d.date_key = f.order_date_key
    GROUP BY d.month_year_label
)
SELECT
    month_year_label,
    ROUND(monthly_sales, 2) AS monthly_sales,
    ROUND(LAG(monthly_sales) OVER (ORDER BY month_year_label), 2) AS previous_month_sales,
    ROUND(
        (monthly_sales - LAG(monthly_sales) OVER (ORDER BY month_year_label))
        / LAG(monthly_sales) OVER (ORDER BY month_year_label) * 100, 2
    ) AS mom_growth_pct
FROM monthly
ORDER BY month_year_label;

-- Q25. 3-month moving average of Sales (window function with frame)
WITH monthly AS (
    SELECT d.month_year_label, SUM(f.sales) AS monthly_sales
    FROM fact_sales f
    JOIN dim_date d ON d.date_key = f.order_date_key
    GROUP BY d.month_year_label
)
SELECT
    month_year_label,
    ROUND(monthly_sales, 2) AS monthly_sales,
    ROUND(AVG(monthly_sales) OVER (ORDER BY month_year_label ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS moving_avg_3mo
FROM monthly
ORDER BY month_year_label;

-- Q26. Year-to-Date (YTD) cumulative Sales per year
SELECT
    d.year_number, d.month_year_label,
    ROUND(SUM(f.sales), 2) AS monthly_sales,
    ROUND(SUM(SUM(f.sales)) OVER (PARTITION BY d.year_number ORDER BY d.month_year_label), 2) AS ytd_sales
FROM fact_sales f
JOIN dim_date d ON d.date_key = f.order_date_key
GROUP BY d.year_number, d.month_year_label
ORDER BY d.year_number, d.month_year_label;

-- Q27. Customer rank by Sales within each Segment (dense rank)
SELECT customer_name, segment, total_sales, segment_rank
FROM (
    SELECT
        c.customer_name, c.segment,
        ROUND(SUM(f.sales), 2) AS total_sales,
        DENSE_RANK() OVER (PARTITION BY c.segment ORDER BY SUM(f.sales) DESC) AS segment_rank
    FROM fact_sales f
    JOIN dim_customer c ON c.customer_key = f.customer_key
    GROUP BY c.customer_name, c.segment
) ranked
WHERE segment_rank <= 5
ORDER BY segment, segment_rank;

-- ============================================================================
-- SECTION G: OPERATIONAL / SHIPPING ANALYSIS
-- ============================================================================

-- Q28. Average shipping delay by Ship Mode
SELECT
    f.ship_mode,
    ROUND(AVG(DATEDIFF(sd.full_date, od.full_date)), 2) AS avg_shipping_delay_days,
    COUNT(*) AS order_lines
FROM fact_sales f
JOIN dim_date od ON od.date_key = f.order_date_key
JOIN dim_date sd ON sd.date_key = f.ship_date_key
GROUP BY f.ship_mode
ORDER BY avg_shipping_delay_days;

-- Q29. Orders shipped later than 7 days (potential SLA breach) by Region
SELECT
    r.region,
    COUNT(*) AS delayed_order_lines
FROM fact_sales f
JOIN dim_region r ON r.region_key = f.region_key
JOIN dim_date od ON od.date_key = f.order_date_key
JOIN dim_date sd ON sd.date_key = f.ship_date_key
WHERE DATEDIFF(sd.full_date, od.full_date) > 7
GROUP BY r.region
ORDER BY delayed_order_lines DESC;

-- Q30. High-discount, low-margin orders (risk flag query)
SELECT
    f.order_id, c.customer_name, p.product_name, f.discount, f.profit_margin
FROM fact_sales f
JOIN dim_customer c ON c.customer_key = f.customer_key
JOIN dim_product p ON p.product_key = f.product_key
WHERE f.discount >= 0.3 AND f.profit_margin < 0
ORDER BY f.discount DESC
LIMIT 25;
