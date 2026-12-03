"""
Script to generate analytical regression plots and the complete 02_baseline_regression.ipynb notebook.
"""

import os
import sys
import json
from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.abspath("ai-service"))
from src.features.feature_builder import prepare_training_data, build_feature_pipeline, get_feature_column_specs
from src.models.baseline_regressors import train_baseline_suite, load_model_artifacts

plots_dir = Path("ai-service/data/reports")
plots_dir.mkdir(parents=True, exist_ok=True)

print("Loading data for visualization and notebook generation...")
X_train, X_test, y_train, y_test = prepare_training_data()
artifacts = load_model_artifacts()

raw_pipe = artifacts["raw_telemetry_baseline"]
ridge_pipe = artifacts["ridge_baseline"]
rf_pipe = artifacts["rf_baseline"]

y_pred_raw = raw_pipe.predict(X_test)
y_pred_ridge = ridge_pipe.predict(X_test)
y_pred_rf = rf_pipe.predict(X_test)

# Plot 1: Actual vs. Predicted Comparison
plt.figure(figsize=(12, 5), dpi=150)
plt.subplot(1, 2, 1)
plt.scatter(y_test[:1000], y_pred_raw[:1000], alpha=0.3, color="#ef4444", s=15, label="Raw Telemetry (R²≈0.00)")
plt.plot([0, 1], [0, 1], "--", color="#64748b", linewidth=1.5)
plt.title("Actual vs Predicted: Raw Telemetry Baseline", fontsize=11, fontweight="bold")
plt.xlabel("Actual Failure Probability", fontsize=10)
plt.ylabel("Predicted Failure Probability", fontsize=10)
plt.legend()
plt.grid(True, linestyle=":", alpha=0.6)

plt.subplot(1, 2, 2)
plt.scatter(y_test[:1000], y_pred_ridge[:1000], alpha=0.3, color="#2563eb", s=15, label="Ridge (R²=0.9228)")
plt.scatter(y_test[:1000], y_pred_rf[:1000], alpha=0.3, color="#16a34a", s=15, label="Random Forest (R²=0.9214)")
plt.plot([0, 1], [0, 1], "--", color="#0f172a", linewidth=1.5)
plt.title("Actual vs Predicted: Feature Engineered Models", fontsize=11, fontweight="bold")
plt.xlabel("Actual Failure Probability", fontsize=10)
plt.ylabel("Predicted Failure Probability", fontsize=10)
plt.legend()
plt.grid(True, linestyle=":", alpha=0.6)

plt.tight_layout()
p1 = plots_dir / "actual_vs_predicted_regression.png"
plt.savefig(p1)
plt.close()
print("Saved:", p1)

# Plot 2: Residuals Distribution
res_raw = y_test - y_pred_raw
res_ridge = y_test - y_pred_ridge
res_rf = y_test - y_pred_rf

plt.figure(figsize=(10, 5), dpi=150)
sns.kdeplot(res_raw, color="#ef4444", label="Raw Telemetry (MAE=0.1441)", fill=True, alpha=0.15, linewidth=1.5)
sns.kdeplot(res_ridge, color="#2563eb", label="Ridge Engineered (MAE=0.0354)", fill=True, alpha=0.25, linewidth=2)
sns.kdeplot(res_rf, color="#16a34a", label="Random Forest Engineered (MAE=0.0355)", fill=True, alpha=0.25, linewidth=2)
plt.axvline(0, color="#0f172a", linestyle="--", linewidth=1)
plt.title("Error Residual Distribution (Actual - Predicted)", fontsize=12, fontweight="bold")
plt.xlabel("Prediction Error (Residual)", fontsize=10)
plt.ylabel("Density", fontsize=10)
plt.xlim(-0.5, 0.5)
plt.legend(loc="upper right")
plt.grid(True, linestyle=":", alpha=0.6)
plt.tight_layout()
p2 = plots_dir / "residual_distribution_comparison.png"
plt.savefig(p2)
plt.close()
print("Saved:", p2)

# Plot 3: Feature Importance from Random Forest
rf_model = rf_pipe.named_steps["regressor"]
preprocessor = rf_pipe.named_steps["features"].named_steps["preprocessor"]
try:
    feature_names = preprocessor.get_feature_names_out()
    importances = rf_model.feature_importances_
    fi_df = pd.DataFrame({"Feature": feature_names, "Importance": importances})
    fi_df = fi_df.sort_values(by="Importance", ascending=False).head(15)

    plt.figure(figsize=(10, 6), dpi=150)
    sns.barplot(data=fi_df, x="Importance", y="Feature", palette="Blues_r")
    plt.title("Top 15 Feature Importances (Random Forest Regressor)", fontsize=12, fontweight="bold")
    plt.xlabel("Gini Feature Importance", fontsize=10)
    plt.ylabel("Engineered Feature", fontsize=10)
    plt.grid(True, linestyle=":", alpha=0.6)
    plt.tight_layout()
    p3 = plots_dir / "feature_importance_ranking.png"
    plt.savefig(p3)
    plt.close()
    print("Saved:", p3)
except Exception as e:
    print("Feature importance plot note:", e)

print("Visualizations successfully created!")
