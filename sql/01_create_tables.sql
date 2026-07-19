-- ============================================================================
-- 01_create_tables.sql
-- Sales Analytics Dashboard - Star Schema (MySQL 8.0+)
-- Fact table + 4 dimension tables designed for BI reporting and Power BI import
-- ============================================================================

DROP DATABASE IF EXISTS sales_analytics;
CREATE DATABASE sales_analytics CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE sales_analytics;

-- ----------------------------------------------------------------------------
-- DIM_DATE
-- One row per calendar date spanning the full order date range. Enables time
-- intelligence (YTD, MoM, QoQ) without relying on the fact table for calendar logic.
-- ----------------------------------------------------------------------------
CREATE TABLE dim_date (
    date_key        INT PRIMARY KEY,              -- YYYYMMDD
    full_date        DATE NOT NULL,
    day_of_month     TINYINT NOT NULL,
    day_name         VARCHAR(10) NOT NULL,
    week_of_year     TINYINT NOT NULL,
    month_number     TINYINT NOT NULL,
    month_name       VARCHAR(10) NOT NULL,
    quarter_number   TINYINT NOT NULL,
    quarter_label    VARCHAR(2) NOT NULL,
    year_number      SMALLINT NOT NULL,
    month_year_label VARCHAR(10) NOT NULL,          -- e.g. '2024-01'
    is_weekend       TINYINT(1) NOT NULL DEFAULT 0,
    UNIQUE KEY uq_full_date (full_date)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- DIM_CUSTOMER
-- ----------------------------------------------------------------------------
CREATE TABLE dim_customer (
    customer_key     INT AUTO_INCREMENT PRIMARY KEY,
    customer_id      VARCHAR(20) NOT NULL,
    customer_name    VARCHAR(150) NOT NULL,
    segment          VARCHAR(50) NOT NULL,
    country          VARCHAR(100) NOT NULL,
    state            VARCHAR(100) NOT NULL,
    city             VARCHAR(100) NOT NULL,
    UNIQUE KEY uq_customer_id (customer_id),
    INDEX idx_segment (segment),
    INDEX idx_country_state (country, state)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- DIM_PRODUCT
-- ----------------------------------------------------------------------------
CREATE TABLE dim_product (
    product_key      INT AUTO_INCREMENT PRIMARY KEY,
    product_id       VARCHAR(20) NOT NULL,
    product_name     VARCHAR(150) NOT NULL,
    category         VARCHAR(50) NOT NULL,
    sub_category     VARCHAR(50) NOT NULL,
    UNIQUE KEY uq_product_id (product_id),
    INDEX idx_category (category),
    INDEX idx_subcategory (sub_category)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- DIM_REGION
-- ----------------------------------------------------------------------------
CREATE TABLE dim_region (
    region_key       INT AUTO_INCREMENT PRIMARY KEY,
    region           VARCHAR(50) NOT NULL,
    country          VARCHAR(100) NOT NULL,
    UNIQUE KEY uq_region_country (region, country)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- DIM_SALESPERSON
-- (small supporting dimension referenced by the fact table)
-- ----------------------------------------------------------------------------
CREATE TABLE dim_salesperson (
    salesperson_key  INT AUTO_INCREMENT PRIMARY KEY,
    salesperson_name VARCHAR(100) NOT NULL,
    UNIQUE KEY uq_salesperson_name (salesperson_name)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- FACT_SALES
-- Grain: one row per order line (one product sold within one order)
-- ----------------------------------------------------------------------------
CREATE TABLE fact_sales (
    sales_key         BIGINT AUTO_INCREMENT PRIMARY KEY,
    order_id          VARCHAR(20) NOT NULL,
    order_date_key    INT NOT NULL,
    ship_date_key     INT NOT NULL,
    customer_key      INT NOT NULL,
    product_key       INT NOT NULL,
    region_key        INT NOT NULL,
    salesperson_key   INT NOT NULL,
    ship_mode         VARCHAR(20) NOT NULL,
    sales             DECIMAL(12,2) NOT NULL,
    quantity          INT NOT NULL,
    discount          DECIMAL(5,4) NOT NULL DEFAULT 0,
    profit            DECIMAL(12,2) NOT NULL,
    profit_margin     DECIMAL(6,4) NOT NULL,

    CONSTRAINT fk_fact_order_date FOREIGN KEY (order_date_key) REFERENCES dim_date(date_key),
    CONSTRAINT fk_fact_ship_date  FOREIGN KEY (ship_date_key)  REFERENCES dim_date(date_key),
    CONSTRAINT fk_fact_customer   FOREIGN KEY (customer_key)   REFERENCES dim_customer(customer_key),
    CONSTRAINT fk_fact_product    FOREIGN KEY (product_key)    REFERENCES dim_product(product_key),
    CONSTRAINT fk_fact_region     FOREIGN KEY (region_key)     REFERENCES dim_region(region_key),
    CONSTRAINT fk_fact_salesperson FOREIGN KEY (salesperson_key) REFERENCES dim_salesperson(salesperson_key),

    INDEX idx_order_id (order_id),
    INDEX idx_order_date (order_date_key),
    INDEX idx_customer (customer_key),
    INDEX idx_product (product_key),
    INDEX idx_region (region_key)
) ENGINE=InnoDB;
