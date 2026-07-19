-- ============================================================================
-- 02_staging_table.sql
-- Staging table that mirrors the cleaned CSV 1:1. Dimension/fact tables are
-- populated FROM this staging table (see 03_populate_dimensions_fact.sql).
--
-- Two ways to load data into staging:
--   A) LOAD DATA INFILE (fastest, requires local_infile enabled on the server)
--   B) python/04_mysql_etl_load.py (portable, works cross-platform, no file
--      permission issues -- recommended if LOAD DATA INFILE is restricted)
-- ============================================================================

USE sales_analytics;

DROP TABLE IF EXISTS staging_sales;

CREATE TABLE staging_sales (
    order_id            VARCHAR(20),
    order_date          DATE,
    ship_date           DATE,
    ship_mode           VARCHAR(20),
    customer_id         VARCHAR(20),
    customer_name       VARCHAR(150),
    segment             VARCHAR(50),
    country             VARCHAR(100),
    state               VARCHAR(100),
    city                VARCHAR(100),
    region              VARCHAR(50),
    product_id          VARCHAR(20),
    product_name        VARCHAR(150),
    category            VARCHAR(50),
    sub_category        VARCHAR(50),
    sales               DECIMAL(12,2),
    quantity            INT,
    discount            DECIMAL(5,4),
    profit              DECIMAL(12,2),
    salesperson         VARCHAR(100),
    order_year          INT,
    order_month         INT,
    order_month_name    VARCHAR(10),
    order_quarter       INT,
    order_month_year    VARCHAR(10),
    order_weekday       VARCHAR(10),
    shipping_delay_days INT,
    profit_margin       DECIMAL(6,4),
    unit_price          DECIMAL(12,2),
    order_size_category VARCHAR(30)
) ENGINE=InnoDB;

-- Option A: bulk load directly from the cleaned CSV produced by the Python
-- pipeline (02_data_cleaning.py). Update the file path to match your machine,
-- and ensure the MySQL server has local_infile enabled:
--   SET GLOBAL local_infile = 1;

-- LOAD DATA LOCAL INFILE '/path/to/data/processed/sales_data_cleaned.csv'
-- INTO TABLE staging_sales
-- FIELDS TERMINATED BY ',' ENCLOSED BY '"'
-- LINES TERMINATED BY '\n'
-- IGNORE 1 ROWS
-- (order_id, order_date, ship_date, ship_mode, customer_id, customer_name,
--  segment, country, state, city, region, product_id, product_name, category,
--  sub_category, sales, quantity, discount, profit, salesperson,
--  order_year, order_month, order_month_name, order_quarter, order_month_year,
--  order_weekday, shipping_delay_days, profit_margin, unit_price, order_size_category);
