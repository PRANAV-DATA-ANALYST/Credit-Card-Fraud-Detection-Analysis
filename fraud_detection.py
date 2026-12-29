"""
Professional Credit Card Fraud Detection Analytics
IMPORTANT: The included dataset is synthetic and contains no real cardholder data.
Run:
  pip install -r requirements.txt
  python fraud_detection.py
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    classification_report, confusion_matrix, precision_recall_curve,
    average_precision_score, roc_auc_score, precision_score, recall_score,
    f1_score
)
from sklearn.model_selection import train_test_split

BASE = Path(__file__).resolve().parent
DATA = BASE / "credit_card_transactions_synthetic.csv"
OUT = BASE / "outputs"
CHARTS = OUT / "charts"
OUT.mkdir(exist_ok=True)
CHARTS.mkdir(exist_ok=True)
RANDOM_STATE = 42

df = pd.read_csv(DATA, parse_dates=["transaction_timestamp"])
required = [
    "transaction_id","transaction_timestamp","customer_id","card_token","amount",
    "merchant_category","channel","country_code","device_status","hour_of_day",
    "transactions_last_24h","merchant_risk_score","card_present",
    "is_international","is_fraud"
]
missing = sorted(set(required) - set(df.columns))
if missing:
    raise ValueError(f"Missing required columns: {missing}")

# Data quality
quality = pd.DataFrame({
    "missing_count": df.isna().sum(),
    "missing_pct": (df.isna().mean()*100).round(2),
    "dtype": df.dtypes.astype(str)
})
quality.to_csv(OUT/"data_quality_report.csv")
df = df.drop_duplicates(subset=["transaction_id"]).copy()
df = df.dropna(subset=["is_fraud","amount"]).copy()
df["is_fraud"] = df["is_fraud"].astype(int)
df["transaction_date"] = df["transaction_timestamp"].dt.date.astype(str)
df["transaction_hour"] = df["transaction_timestamp"].dt.hour
df["amount_log"] = np.log1p(df["amount"])

# EDA summaries
kpis = {
    "transactions": int(len(df)),
    "fraud_transactions": int(df["is_fraud"].sum()),
    "fraud_rate_pct": float(df["is_fraud"].mean()*100),
    "total_transaction_value": float(df["amount"].sum()),
    "fraud_transaction_value": float(df.loc[df.is_fraud.eq(1),"amount"].sum()),
    "average_transaction_amount": float(df["amount"].mean()),
    "fraud_average_amount": float(df.loc[df.is_fraud.eq(1),"amount"].mean()),
    "unique_customers": int(df["customer_id"].nunique())
}
(OUT/"kpi_summary.json").write_text(json.dumps(kpis, indent=2))
(OUT/"kpi_summary.csv")
pd.DataFrame([kpis]).to_csv(OUT/"kpi_summary.csv", index=False)

monthly = (df.assign(month=df["transaction_timestamp"].dt.to_period("M").astype(str))
           .groupby(["month","is_fraud"]).agg(
               transactions=("transaction_id","count"),
               transaction_value=("amount","sum")).reset_index())
monthly.to_csv(OUT/"monthly_fraud_trend.csv", index=False)

category = df.groupby("merchant_category").agg(
    transactions=("transaction_id","count"),
    fraud_transactions=("is_fraud","sum"),
    transaction_value=("amount","sum")
).reset_index()
category["fraud_rate_pct"] = category["fraud_transactions"]/category["transactions"]*100
category.to_csv(OUT/"merchant_category_risk.csv", index=False)

channel = df.groupby("channel").agg(
    transactions=("transaction_id","count"),
    fraud_transactions=("is_fraud","sum"),
    transaction_value=("amount","sum")
).reset_index()
channel["fraud_rate_pct"] = channel["fraud_transactions"]/channel["transactions"]*100
channel.to_csv(OUT/"channel_risk.csv", index=False)

# Charts
sns.set_theme(style="whitegrid")
fig, ax = plt.subplots(figsize=(8,5))
sns.countplot(data=df, x="is_fraud", ax=ax)
ax.set_title("Legitimate vs Fraudulent Transactions")
ax.set_xticklabels(["Legitimate","Fraud"])
fig.tight_layout(); fig.savefig(CHARTS/"class_distribution.png", dpi=160); plt.close(fig)

fig, ax = plt.subplots(figsize=(10,5))
sns.barplot(data=category, x="merchant_category", y="fraud_rate_pct", ax=ax)
ax.set_title("Fraud Rate by Merchant Category"); ax.tick_params(axis="x", rotation=35)
fig.tight_layout(); fig.savefig(CHARTS/"fraud_rate_by_category.png", dpi=160); plt.close(fig)

fig, ax = plt.subplots(figsize=(9,5))
sns.lineplot(data=monthly, x="month", y="transactions", hue="is_fraud", marker="o", ax=ax)
ax.set_title("Monthly Transaction Counts"); ax.tick_params(axis="x", rotation=45)
fig.tight_layout(); fig.savefig(CHARTS/"monthly_transaction_trend.png", dpi=160); plt.close(fig)

# Leakage prevention: identifiers and target excluded from features.
target = "is_fraud"
drop_cols = ["transaction_id","transaction_timestamp","transaction_date",
             "customer_id","card_token","is_fraud"]
X = df.drop(columns=[c for c in drop_cols if c in df.columns])
y = df[target]

categorical = X.select_dtypes(include=["object"]).columns.tolist()
numeric = X.select_dtypes(exclude=["object"]).columns.tolist()
preprocess = ColumnTransformer([
    ("num", Pipeline([("imputer", SimpleImputer(strategy="median")),
                      ("scaler", StandardScaler())]), numeric),
    ("cat", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")),
                      ("onehot", OneHotEncoder(handle_unknown="ignore"))]), categorical)
])

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, stratify=y, random_state=RANDOM_STATE
)

models = {
    "LogisticRegression": LogisticRegression(
        max_iter=1500, class_weight="balanced", random_state=RANDOM_STATE
    ),
    "RandomForest": RandomForestClassifier(
        n_estimators=250, max_depth=12, min_samples_leaf=3,
        class_weight="balanced_subsample", random_state=RANDOM_STATE,
        n_jobs=-1
    )
}
metric_rows = []
prediction_export = df.loc[X_test.index, [
    "transaction_id","transaction_timestamp","customer_id","amount",
    "merchant_category","channel","country_code"
]].copy()

for name, estimator in models.items():
    pipe = Pipeline([("preprocess", preprocess), ("model", estimator)])
    pipe.fit(X_train, y_train)
    proba = pipe.predict_proba(X_test)[:,1]
    # Threshold is configurable; 0.50 is a baseline, not automatically optimal.
    threshold = 0.50
    pred = (proba >= threshold).astype(int)
    ap = average_precision_score(y_test, proba)
    roc = roc_auc_score(y_test, proba)
    metric_rows.append({
        "model": name, "threshold": threshold,
        "precision": precision_score(y_test,pred,zero_division=0),
        "recall": recall_score(y_test,pred,zero_division=0),
        "f1": f1_score(y_test,pred,zero_division=0),
        "average_precision_pr_auc": ap, "roc_auc": roc
    })
    if name == "RandomForest":
        prediction_export["fraud_probability"] = proba
        prediction_export["predicted_fraud"] = pred
        prediction_export["review_status"] = np.where(pred==1,"Review","Not Flagged")
        cm = confusion_matrix(y_test,pred)
        fig, ax = plt.subplots(figsize=(6,5))
        sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
                    xticklabels=["Legitimate","Fraud"],
                    yticklabels=["Legitimate","Fraud"], ax=ax)
        ax.set_xlabel("Predicted"); ax.set_ylabel("Actual")
        ax.set_title("Random Forest Confusion Matrix (threshold 0.50)")
        fig.tight_layout(); fig.savefig(CHARTS/"confusion_matrix.png", dpi=160); plt.close(fig)

        precision, recall, thresholds = precision_recall_curve(y_test, proba)
        fig, ax = plt.subplots(figsize=(7,5))
        ax.plot(recall, precision)
        ax.set_xlabel("Recall"); ax.set_ylabel("Precision")
        ax.set_title(f"Precision-Recall Curve (AP={ap:.3f})")
        fig.tight_layout(); fig.savefig(CHARTS/"precision_recall_curve.png", dpi=160); plt.close(fig)

        # Feature importance after preprocessing
        prep = pipe.named_steps["preprocess"]
        model = pipe.named_steps["model"]
        feature_names = prep.get_feature_names_out()
        imp = pd.DataFrame({"feature":feature_names,
                            "importance":model.feature_importances_})
        imp.sort_values("importance",ascending=False).to_csv(
            OUT/"random_forest_feature_importance.csv",index=False
        )
        imp_top = imp.nlargest(15,"importance").sort_values("importance")
        fig, ax = plt.subplots(figsize=(9,6))
        ax.barh(imp_top["feature"],imp_top["importance"])
        ax.set_title("Top 15 Random Forest Feature Importances")
        fig.tight_layout(); fig.savefig(CHARTS/"feature_importance.png",dpi=160); plt.close(fig)

metrics = pd.DataFrame(metric_rows)
metrics.to_csv(OUT/"model_comparison.csv",index=False)
prediction_export.to_csv(OUT/"test_transaction_predictions.csv",index=False)

# Threshold comparison to make business trade-offs explicit
rf = metrics.loc[metrics.model.eq("RandomForest")].iloc[0]
# Note: probabilities were generated by the RandomForest model above.
# Refit reproducibly for threshold table.
rf_pipe = Pipeline([("preprocess", preprocess), ("model", models["RandomForest"])])
rf_pipe.fit(X_train,y_train)
rf_proba = rf_pipe.predict_proba(X_test)[:,1]
threshold_rows = []
for t in [0.20,0.30,0.40,0.50,0.60,0.70,0.80]:
    p = (rf_proba >= t).astype(int)
    threshold_rows.append({
        "threshold":t,
        "precision":precision_score(y_test,p,zero_division=0),
        "recall":recall_score(y_test,p,zero_division=0),
        "f1":f1_score(y_test,p,zero_division=0),
        "flagged_transactions":int(p.sum())
    })
pd.DataFrame(threshold_rows).to_csv(OUT/"threshold_tradeoff.csv",index=False)

print("FRAUD DETECTION ANALYSIS COMPLETE")
print(pd.DataFrame([kpis]).T.to_string(header=False))
print("\nMODEL COMPARISON")
print(metrics.to_string(index=False))
print(f"\nOutputs saved to: {OUT}")
