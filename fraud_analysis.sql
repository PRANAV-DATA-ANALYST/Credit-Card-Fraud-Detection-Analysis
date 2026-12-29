-- Credit Card Fraud Detection Analytics SQL
-- Compatible with PostgreSQL. Import the CSV into table: transactions.
-- Dataset is synthetic; use only for learning and portfolio demonstration.

-- 1. Overall fraud KPIs
SELECT
  COUNT(*) AS total_transactions,
  SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_transactions,
  ROUND(100.0 * SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS fraud_rate_pct,
  ROUND(SUM(amount)::numeric, 2) AS total_transaction_value,
  ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END)::numeric, 2) AS fraud_value
FROM transactions;

-- 2. Fraud rate by merchant category
SELECT merchant_category,
       COUNT(*) AS transactions,
       SUM(is_fraud) AS fraud_transactions,
       ROUND(100.0 * SUM(is_fraud) / COUNT(*), 2) AS fraud_rate_pct
FROM transactions
GROUP BY merchant_category
ORDER BY fraud_rate_pct DESC;

-- 3. Fraud rate by payment channel
SELECT channel, COUNT(*) AS transactions, SUM(is_fraud) AS fraud_transactions,
       ROUND(100.0 * SUM(is_fraud) / COUNT(*), 2) AS fraud_rate_pct
FROM transactions
GROUP BY channel
ORDER BY fraud_rate_pct DESC;

-- 4. Hour-of-day risk profile
SELECT hour_of_day, COUNT(*) AS transactions, SUM(is_fraud) AS fraud_transactions,
       ROUND(100.0 * SUM(is_fraud) / COUNT(*), 2) AS fraud_rate_pct
FROM transactions
GROUP BY hour_of_day
ORDER BY hour_of_day;

-- 5. Monthly trend
SELECT DATE_TRUNC('month', transaction_timestamp::timestamp) AS month,
       COUNT(*) AS transactions, SUM(is_fraud) AS fraud_transactions,
       SUM(amount) AS transaction_value
FROM transactions
GROUP BY 1 ORDER BY 1;

-- 6. High-value transactions for analyst review (not automatically fraud)
SELECT transaction_id, transaction_timestamp, customer_id, amount,
       merchant_category, channel, country_code, device_status
FROM transactions
WHERE amount >= (SELECT percentile_cont(0.99) WITHIN GROUP (ORDER BY amount) FROM transactions)
ORDER BY amount DESC;

-- 7. Customers with repeated fraud-labelled transactions
SELECT customer_id, COUNT(*) AS fraud_transactions,
       SUM(amount) AS fraud_value
FROM transactions
WHERE is_fraud = 1
GROUP BY customer_id
HAVING COUNT(*) >= 2
ORDER BY fraud_transactions DESC, fraud_value DESC;
