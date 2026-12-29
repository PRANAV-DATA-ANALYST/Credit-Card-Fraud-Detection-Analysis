# Power BI Dashboard Guide

## 1. Import data
Open Power BI Desktop → Get Data → Text/CSV → select `credit_card_transactions_synthetic.csv` → Transform Data → verify types → Close & Apply.
Then import `outputs/test_transaction_predictions.csv` as a second table and rename it `ModelPredictions`. For model monitoring visuals use this table.

## 2. Data types
- transaction_timestamp: Date/Time
- amount, merchant_risk_score, fraud_probability: Decimal Number
- hour_of_day, transactions_last_24h, card_present, is_international, is_fraud, predicted_fraud: Whole Number
- IDs and category fields: Text

## 3. Create measures
Copy measures from `powerbi_measures.dax`. If the prediction table is separate, create a relationship on transaction_id or use ModelPredictions fields directly for flagged-transaction visuals. Do not create ambiguous many-to-many relationships.

## 4. Page 1 — Executive Fraud Overview
- Cards: Total Transactions, Fraud Transactions, Fraud Rate %, Fraud Transaction Value.
- Donut: is_fraud as legend; transaction_id count as values.
- Line chart: transaction_timestamp (month) vs transaction count; legend is_fraud.
- Bar chart: merchant_category vs Fraud Transactions.
- Slicers: transaction date, channel, country_code.

## 5. Page 2 — Risk Patterns
- Clustered bar: merchant_category vs Fraud Rate %.
- Column chart: hour_of_day vs Fraud Transactions.
- Bar chart: channel vs Fraud Rate %.
- Matrix: country_code by device_status with transaction count and fraud count.
- Scatter: amount vs merchant_risk_score; legend is_fraud.

## 6. Page 3 — Model Monitoring
Use `ModelPredictions`:
- Cards: flagged transactions, average fraud probability.
- Table: transaction_id, timestamp, amount, category, channel, fraud_probability, review_status.
- Bar chart: review_status count.
- Add a probability slicer/filter and sort high probability first.
- Add a text note: “Model scores are decision-support signals; manual review required.”

## 7. Formatting
Use a restrained navy/white theme, consistent number formats, descriptive titles, and accessible contrast. Display fraud rate as a percentage with two decimals. Do not use accuracy as the headline model KPI.

## 8. Refresh workflow
Re-run the Python script after data/model changes, then refresh the Power BI report. Keep the synthetic-data disclaimer visible in the report.
