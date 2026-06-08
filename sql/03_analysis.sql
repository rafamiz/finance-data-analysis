-- ===========================================================================
-- Analysis queries. These run against the CLEAN tables (customers,
-- transactions) produced by the cleaning stage. Each named query feeds either
-- a figure or a headline metric in the report.
-- ===========================================================================

-- name: monthly_spend
-- Total settled spend per calendar month.
SELECT strftime('%Y-%m', txn_date) AS month,
       ROUND(SUM(amount), 2)       AS total_spend,
       COUNT(*)                    AS n_transactions
FROM transactions
WHERE status = 'completed'
GROUP BY month
ORDER BY month;

-- name: spend_by_category
-- Spend, transaction count and average ticket per category.
SELECT category,
       ROUND(SUM(amount), 2)  AS total_spend,
       COUNT(*)               AS n_transactions,
       ROUND(AVG(amount), 2)  AS avg_ticket
FROM transactions
WHERE status = 'completed'
GROUP BY category
ORDER BY total_spend DESC;

-- name: spend_by_channel
-- How spend splits across payment channels.
SELECT channel,
       ROUND(SUM(amount), 2) AS total_spend,
       COUNT(*)              AS n_transactions
FROM transactions
WHERE status = 'completed'
GROUP BY channel
ORDER BY total_spend DESC;

-- name: spend_by_account_type
-- Average monthly spend per customer, grouped by account type.
SELECT c.account_type,
       COUNT(DISTINCT c.customer_id)            AS n_customers,
       ROUND(SUM(t.amount), 2)                  AS total_spend,
       ROUND(SUM(t.amount) / COUNT(DISTINCT c.customer_id), 2) AS spend_per_customer
FROM transactions t
JOIN customers c ON t.customer_id = c.customer_id
WHERE t.status = 'completed'
GROUP BY c.account_type
ORDER BY spend_per_customer DESC;

-- name: top_customers
-- The ten highest-spending customers.
SELECT t.customer_id,
       c.city,
       c.account_type,
       ROUND(SUM(t.amount), 2) AS total_spend,
       COUNT(*)                AS n_transactions
FROM transactions t
JOIN customers c ON t.customer_id = c.customer_id
WHERE t.status = 'completed'
GROUP BY t.customer_id, c.city, c.account_type
ORDER BY total_spend DESC
LIMIT 10;

-- name: category_by_month
-- Spend per category per month - feeds the heatmap.
SELECT strftime('%Y-%m', txn_date) AS month,
       category,
       ROUND(SUM(amount), 2)       AS total_spend
FROM transactions
WHERE status = 'completed'
GROUP BY month, category
ORDER BY month, category;

-- name: headline_metrics
-- Single-row summary used for the report header.
SELECT COUNT(*)                          AS total_transactions,
       COUNT(DISTINCT customer_id)       AS active_customers,
       ROUND(SUM(amount), 2)             AS total_spend,
       ROUND(AVG(amount), 2)             AS avg_transaction,
       MIN(txn_date)                     AS first_date,
       MAX(txn_date)                     AS last_date
FROM transactions
WHERE status = 'completed';
