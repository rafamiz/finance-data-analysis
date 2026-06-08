-- ===========================================================================
-- Data-quality checks run against the RAW tables (before cleaning).
-- Each query is named with a "-- name:" marker so the Python runner can pick
-- it up, execute it and assemble a report. Every check returns a single
-- "issues" count: 0 means the rule passed.
-- ===========================================================================

-- name: missing_amount
-- Transactions with no amount recorded.
SELECT COUNT(*) AS issues
FROM transactions_raw
WHERE amount IS NULL;

-- name: non_positive_amount
-- Amounts that are zero or negative (impossible for a purchase).
SELECT COUNT(*) AS issues
FROM transactions_raw
WHERE amount <= 0;

-- name: extreme_outliers
-- Amounts above a sane ceiling, flagged as likely data-entry errors.
SELECT COUNT(*) AS issues
FROM transactions_raw
WHERE amount > 25000;

-- name: duplicate_transactions
-- Fully duplicated rows sharing the same transaction_id.
SELECT COUNT(*) AS issues
FROM (
    SELECT transaction_id
    FROM transactions_raw
    GROUP BY transaction_id
    HAVING COUNT(*) > 1
);

-- name: orphan_customer_ids
-- Transactions whose customer_id does not exist in the customers table.
SELECT COUNT(*) AS issues
FROM transactions_raw t
LEFT JOIN customers_raw c ON t.customer_id = c.customer_id
WHERE c.customer_id IS NULL;

-- name: inconsistent_category_labels
-- Distinct category spellings once case and whitespace are normalised: the
-- number of *extra* raw variants beyond the clean set.
SELECT COUNT(DISTINCT category) - COUNT(DISTINCT TRIM(UPPER(category))) AS issues
FROM transactions_raw;

-- name: missing_credit_score
-- Customers with no credit score on file.
SELECT COUNT(*) AS issues
FROM customers_raw
WHERE credit_score IS NULL OR credit_score = '';

-- name: inconsistent_gender_labels
-- Gender values outside the canonical {M, F} set.
SELECT COUNT(*) AS issues
FROM customers_raw
WHERE gender NOT IN ('M', 'F');
