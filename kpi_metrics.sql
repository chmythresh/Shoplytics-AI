-- =====================================================
-- SHOPLYTICS-AI
-- KEY PERFORMANCE INDICATORS (KPIs)
-- =====================================================
-- Database: shoplytics_ai
-- Purpose: Business performance measurement
-- =====================================================

USE shoplytics_ai;
-- =====================================================
-- KPI 1: OVERALL BUSINESS PERFORMANCE
-- =====================================================

SELECT
    COUNT(*) AS total_orders,
    SUM(CASE WHEN order_status = 'delivered' THEN 1 ELSE 0 END) AS delivered_orders,
    SUM(CASE WHEN order_status = 'canceled' THEN 1 ELSE 0 END) AS canceled_orders,
    ROUND(
        SUM(CASE WHEN order_status = 'delivered' THEN 1 ELSE 0 END)
        * 100.0 / COUNT(*), 2
    ) AS delivery_success_rate,
    ROUND(
        SUM(CASE WHEN order_status = 'canceled' THEN 1 ELSE 0 END)
        * 100.0 / COUNT(*), 2
    ) AS cancellation_rate
FROM orders;
-- =====================================================
-- KPI 2: REVENUE PERFORMANCE
-- =====================================================

SELECT
    COUNT(DISTINCT o.order_id) AS delivered_orders,
    ROUND(SUM(oi.price), 2) AS total_product_revenue,
    ROUND(SUM(oi.freight_value), 2) AS total_freight,
    ROUND(SUM(oi.price + oi.freight_value), 2) AS total_order_value,
    ROUND(SUM(oi.price + oi.freight_value) /
          COUNT(DISTINCT o.order_id), 2) AS average_order_value,
    ROUND(AVG(oi.price), 2) AS average_item_price,
    COUNT(*) AS total_items_sold
FROM orders o
JOIN order_items oi
    ON o.order_id = oi.order_id
WHERE o.order_status = 'delivered';
-- =====================================================
-- KPI 3: CUSTOMER PERFORMANCE
-- =====================================================

SELECT
    COUNT(*) AS total_customers,
    SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END) AS repeat_customers,
    SUM(CASE WHEN order_count = 1 THEN 1 ELSE 0 END) AS one_time_customers,
    ROUND(
        SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END)
        * 100.0 / COUNT(*), 2
    ) AS repeat_customer_rate
FROM (
    SELECT
        c.customer_unique_id,
        COUNT(DISTINCT o.order_id) AS order_count
    FROM customers c
    JOIN orders o
        ON c.customer_id = o.customer_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
) AS customer_summary;

-- =====================================================
-- KPI 4: DELIVERY PERFORMANCE
-- =====================================================

SELECT
    COUNT(*) AS eligible_delivered_orders,
    ROUND(AVG(DATEDIFF(
        order_delivered_customer_date,
        order_purchase_timestamp
    )), 2) AS average_delivery_days,
    SUM(CASE
        WHEN order_delivered_customer_date <= order_estimated_delivery_date
        THEN 1 ELSE 0
    END) AS on_time_orders,
    SUM(CASE
        WHEN order_delivered_customer_date > order_estimated_delivery_date
        THEN 1 ELSE 0
    END) AS late_orders,
    ROUND(
        SUM(CASE
            WHEN order_delivered_customer_date <= order_estimated_delivery_date
            THEN 1 ELSE 0
        END) * 100.0 / COUNT(*), 2
    ) AS on_time_delivery_rate
FROM orders
WHERE order_status = 'delivered'
AND order_delivered_customer_date IS NOT NULL
AND order_estimated_delivery_date IS NOT NULL;


-- =====================================================
-- KPI 5: CUSTOMER REVIEW PERFORMANCE
-- =====================================================

SELECT
    COUNT(*) AS total_reviews,
    ROUND(AVG(r.review_score), 2) AS average_review_score,
    SUM(CASE WHEN r.review_score >= 4 THEN 1 ELSE 0 END)
        AS positive_reviews,
    SUM(CASE WHEN r.review_score <= 2 THEN 1 ELSE 0 END)
        AS negative_reviews,
    ROUND(
        SUM(CASE WHEN r.review_score >= 4 THEN 1 ELSE 0 END)
        * 100.0 / COUNT(*), 2
    ) AS positive_review_rate
FROM reviews r
JOIN orders o
    ON r.order_id = o.order_id
WHERE o.order_status = 'delivered';


-- =====================================================
-- KPI 6: PAYMENT PERFORMANCE
-- =====================================================

SELECT
    COUNT(DISTINCT p.order_id) AS paid_orders,
    COUNT(*) AS total_transactions,
    ROUND(SUM(p.payment_value), 2) AS total_payment_value,
    ROUND(AVG(p.payment_value), 2) AS average_transaction_value,
    COUNT(DISTINCT CASE
        WHEN p.payment_type = 'credit_card' THEN p.order_id
    END) AS credit_card_orders,
    COUNT(DISTINCT CASE
        WHEN p.payment_type = 'boleto' THEN p.order_id
    END) AS boleto_orders,
    COUNT(DISTINCT CASE
        WHEN p.payment_type = 'voucher' THEN p.order_id
    END) AS voucher_orders,
    COUNT(DISTINCT CASE
        WHEN p.payment_type = 'debit_card' THEN p.order_id
    END) AS debit_card_orders
FROM payments p
JOIN orders o
    ON p.order_id = o.order_id
WHERE o.order_status = 'delivered';


-- =====================================================
-- KPI 7: PRODUCT AND CATEGORY PERFORMANCE
-- =====================================================

SELECT
    COUNT(DISTINCT oi.product_id) AS distinct_products_sold,
    COUNT(*) AS total_items_sold,
    COUNT(DISTINCT p.product_category_name) AS categories_sold,
    ROUND(AVG(oi.price), 2) AS average_item_price,
    ROUND(SUM(oi.price), 2) AS total_product_revenue,
    ROUND(SUM(oi.freight_value), 2) AS total_freight_value
FROM order_items oi
JOIN orders o
    ON oi.order_id = o.order_id
JOIN products p
    ON oi.product_id = p.product_id
WHERE o.order_status = 'delivered';


-- =====================================================
-- KPI 8: MONTHLY BUSINESS PERFORMANCE
-- =====================================================

WITH monthly_metrics AS (
    SELECT
        DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS sales_month,
        COUNT(DISTINCT o.order_id) AS total_orders,
        COUNT(DISTINCT CASE
            WHEN o.order_status = 'delivered' THEN o.order_id
        END) AS delivered_orders,
        ROUND(SUM(CASE
            WHEN o.order_status = 'delivered' THEN oi.price
            ELSE 0
        END), 2) AS product_revenue,
        ROUND(SUM(CASE
            WHEN o.order_status = 'delivered' THEN oi.freight_value
            ELSE 0
        END), 2) AS freight_revenue
    FROM orders o
    LEFT JOIN order_items oi
        ON o.order_id = oi.order_id
    GROUP BY sales_month
)
SELECT
    sales_month,
    total_orders,
    delivered_orders,
    product_revenue,
    freight_revenue,
    ROUND(product_revenue + freight_revenue, 2) AS total_order_value,
    ROUND(
        delivered_orders * 100.0 / NULLIF(total_orders, 0), 2
    ) AS delivery_success_rate
FROM monthly_metrics
ORDER BY sales_month;
