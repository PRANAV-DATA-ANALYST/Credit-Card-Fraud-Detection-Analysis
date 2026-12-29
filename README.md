# Credit Card Fraud Detection — Professional Analytics Project

## Important data note
The included `credit_card_transactions_synthetic.csv` is **synthetic learning data**, generated for this project. It contains no real card numbers, personal information, or bank transactions. Do not describe the results as real-world bank performance. The target labels are simulated, so model metrics demonstrate a workflow, not production fraud-detection effectiveness.

## Project goals
1. Profile transaction data and assess data quality.
2. Explore fraud patterns by category, channel, country, device, and time.
3. Train and compare Logistic Regression and Random Forest models.
4. Evaluate imbalanced classification using precision, recall, F1, PR-AUC and ROC-AUC.
5. Examine threshold trade-offs and export scored test transactions.
6. Build a Power BI fraud-monitoring dashboard.

## Dataset
20,000 synthetic transactions with approximately 1.25% fraud labels. Columns include transaction ID/time, tokenized customer/card IDs, amount, merchant category, channel, country, device status, hour, 24-hour transaction velocity, merchant risk score, card-present flag, international flag, and fraud label.

## Project structure
- `credit_card_transactions_synthetic.csv` — dataset
- `fraud_detection.py` — EDA, preprocessing, model training, evaluation, scoring, charts and exports
- `fraud_analysis.sql` — PostgreSQL analysis queries
- `powerbi_measures.dax` — DAX measures
- `POWER_BI_GUIDE.md` — dashboard build instructions
- `requirements.txt` — Python dependencies

## Run
```bash
pip install -r requirements.txt
python fraud_detection.py
```
Generated files are written to `outputs/`.

## Model methodology
- Stratified 75/25 train-test split.
- Identifier columns and target are excluded from model features to reduce leakage.
- Numeric median imputation + standardization; categorical most-frequent imputation + one-hot encoding.
- Class-weighted Logistic Regression and Random Forest.
- Threshold 0.50 is a baseline only. Use `outputs/threshold_tradeoff.csv` to discuss precision/recall trade-offs.
- Use PR-AUC as a key metric because fraud is rare; do not rely on accuracy alone.

## Power BI pages
1. Executive Fraud Overview: KPIs, monthly fraud trend, fraud vs legitimate.
2. Risk Patterns: fraud rate by merchant category, channel, hour and country.
3. Model Monitoring: model comparison, precision/recall, threshold trade-off, flagged test transactions.

## Responsible-use limitations
- This is a portfolio prototype, not a payment authorization or fraud-blocking system.
- Human review is required before taking action on flagged transactions.
- False positives can inconvenience legitimate customers; false negatives can miss fraud.
- Threshold selection must reflect business costs and operational review capacity.
- Synthetic patterns may be easier to learn than real fraud; validate on time-separated, representative, privacy-approved real data before deployment.
