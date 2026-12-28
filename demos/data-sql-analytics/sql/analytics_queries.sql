-- ============================================================
-- E-Commerce Sales & Margin Analytics SQL Queries
-- Database: ecommerce.db (SQLite)
-- Author: Kartik Basrani
-- ============================================================

-- @query: monthly_revenue
-- @title: Monthly Revenue, Orders & AOV Trend
-- @desc: Aggregates monthly revenue, gross profit, unique order count, and average order value.
SELECT
    order_month,
    COUNT(*) AS orders,
    SUM(quantity) AS units_sold,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(SUM(gross_profit), 2) AS gross_profit,
    ROUND(AVG(revenue), 2) AS avg_order_value
FROM orders
GROUP BY order_month
ORDER BY order_month ASC;

-- @query: category_margin
-- @title: Revenue & Gross Margin by Category
-- @desc: Ranks product categories by revenue and shows gross profit margin percentage.
SELECT
    category,
    COUNT(*) AS orders,
    SUM(quantity) AS units_sold,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(SUM(gross_profit), 2) AS gross_profit,
    ROUND((SUM(gross_profit) / NULLIF(SUM(revenue), 0)) * 100.0, 1) AS margin_pct
FROM orders
GROUP BY category
ORDER BY total_revenue DESC;

-- @query: top_products
-- @title: Top 8 Products by Revenue
-- @desc: Identifies highest-performing SKUs by total revenue, units sold, and average unit price.
SELECT
    product,
    category,
    SUM(quantity) AS units_sold,
    ROUND(AVG(unit_price), 2) AS avg_unit_price,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(SUM(gross_profit), 2) AS gross_profit
FROM orders
GROUP BY product, category
ORDER BY total_revenue DESC
LIMIT 8;

-- @query: regional_share
-- @title: Regional Sales Breakdown & Share
-- @desc: Computes regional order volume, total revenue, and percentage share of global sales.
SELECT
    region,
    COUNT(*) AS orders,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(SUM(gross_profit), 2) AS gross_profit,
    ROUND(
        SUM(revenue) * 100.0 / (SELECT SUM(revenue) FROM orders),
        1
    ) AS revenue_share_pct
FROM orders
GROUP BY region
ORDER BY total_revenue DESC;

-- @query: repeat_customers
-- @title: Top Repeat Customers (Lifetime Value)
-- @desc: Highlights loyal buyers with 6+ orders ranked by total spend and profit contribution.
SELECT
    customer_name,
    customer_email,
    COUNT(*) AS order_count,
    SUM(quantity) AS total_units,
    ROUND(SUM(revenue), 2) AS lifetime_value,
    ROUND(AVG(revenue), 2) AS avg_order_value
FROM orders
GROUP BY customer_name, customer_email
HAVING COUNT(*) >= 6
ORDER BY lifetime_value DESC
LIMIT 10;
