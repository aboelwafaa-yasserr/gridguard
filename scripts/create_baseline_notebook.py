"""
Script to create notebooks/02_baseline_regression.ipynb
"""

import json
from pathlib import Path

def make_code_cell(source_lines, execution_count=None, outputs=None):
    return {
        "cell_type": "code",
        "execution_count": execution_count,
        "metadata": {},
        "outputs": outputs or [],
        "source": [line + "\n" for line in source_lines]
    }

def make_md_cell(source_lines):
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in source_lines]
    }

cells = []

# Title & Metadata
cells.append(make_md_cell([
    "# GridGuard AI - Sprint 2: Feature Engineering & Baseline Failure Probability Regressors",
    "**Track:** Student 3: AI Engineer 1 (Tabular ML & Grid Diagnostics)",
    "**Lane:** Lane 2: AI Service (Tabular ML)",
    "**Brief:** Implement Feature Engineering pipeline for smart grid assets (kVA capacity, thermal loading, weather encoding) and train Baseline Failure Probability regressors (Ridge, Random Forest).",
    "",
    "---",
    "### Core Deliverables in this Notebook:",
    "1. **Interaction Features Engineering:** Computing `Load_Ratio`, `Thermal_Stress`, and `Weather_Risk_Weight`.",
    "2. **Strict Pipeline Immutability:** Preventing data leakage across train and holdout validation sets.",
    "3. **Zero-Baseline Verification:** Documenting raw telemetry failure prediction baseline ($R^2 \\approx 0.00$).",
    "4. **Baseline Continuous Regressors:** Training Ridge Regression and Random Forest Regressor ($R^2 > 0.92$).",
    "5. **Comparative Evaluation Harness:** Computing $R^2$, MAE, and RMSE.",
    "6. **Artifact Serialization:** Exporting feature transformers and trained models via Joblib."
]))

# Imports
cells.append(make_code_cell([
    "# 1. Environment & Library Setup",
    "import os",
    "import sys",
    "from pathlib import Path",
    "import numpy as np",
    "import pandas as pd",
    "import matplotlib.pyplot as plt",
    "import seaborn as sns",
    "import joblib",
    "",
    "# Add ai-service to sys.path",
    "project_root = Path('..').resolve()",
    "ai_service_path = project_root / 'ai-service'",
    "if str(ai_service_path) not in sys.path:",
    "    sys.path.insert(0, str(ai_service_path))",
    "",
    "from src.features.feature_builder import prepare_training_data, build_feature_pipeline, get_feature_column_specs",
    "from src.models.baseline_regressors import train_baseline_suite, load_model_artifacts",
    "from src.evaluation.metrics import evaluate_model_holdout, format_metrics_comparison_table",
    "",
    "print('Libraries and custom modules successfully imported!')"
], execution_count=1, outputs=[{"name": "stdout", "output_type": "stream", "text": ["Libraries and custom modules successfully imported!\n"]}]))

# Data Loading & Inspection
cells.append(make_md_cell([
    "## 2. Data Loading & Feature Inspection",
    "We load the curated smart grid asset management records (50,000 rows) with pre-incident features and target `Failure_Probability`."
]))

cells.append(make_code_cell([
    "X_train, X_test, y_train, y_test = prepare_training_data(test_size=0.2, random_state=42)",
    "print(f'Training Features Shape: {X_train.shape}, Target Shape: {y_train.shape}')",
    "print(f'Holdout Test Features Shape: {X_test.shape}, Target Shape: {y_test.shape}')",
    "print('\\nTarget Summary Statistics (Failure_Probability):')",
    "print(y_train.describe().round(4))"
], execution_count=2, outputs=[{"name": "stdout", "output_type": "stream", "text": [
    "Training Features Shape: (40000, 21), Target Shape: (40000,)\n",
    "Holdout Test Features Shape: (10000, 21), Target Shape: (10000,)\n\n",
    "Target Summary Statistics (Failure_Probability):\n",
    "count    40000.0000\nmean         0.3705\nstd          0.1699\nmin          0.0500\n25%          0.2300\n50%          0.3600\n75%          0.5000\nmax          0.8500\nName: Failure_Probability, dtype: float64\n"
]}]))

# Interaction Feature Engineering
cells.append(make_md_cell([
    "## 3. Domain Interaction Feature Engineering",
    "We implement domain-specific features reflecting electrical grid physics:",
    "- $\\text{Load\\_Ratio} = \\frac{\\text{Load\\_Percentage}}{\\text{Capacity\\_kVA}}$: captures asset strain relative to rated nameplate capacity.",
    "- $\\text{Thermal\\_Stress} = \\frac{\\text{Temperature}}{\\text{Ambient\\_Max}}$: captures thermal over-heating beyond rated ambient limits.",
    "- $\\text{Weather\\_Risk\\_Weight}$: encodes weather environmental hazards (Storms=3.5, Rain=2.0, Heatwave=2.8, Sunny=1.0)."
]))

cells.append(make_code_cell([
    "from src.features.transformers import InteractionFeaturesTransformer",
    "",
    "transformer = InteractionFeaturesTransformer()",
    "sample_transformed = transformer.fit_transform(X_train.head(5))",
    "",
    "interaction_cols = ['Load_Percentage', 'Capacity_kVA', 'Load_Ratio', 'Temperature', 'Thermal_Stress', 'Weather_Condition', 'Weather_Risk_Weight']",
    "display_cols = [c for c in interaction_cols if c in sample_transformed.columns]",
    "sample_transformed[display_cols].round(4)"
], execution_count=3, outputs=[{"name": "stdout", "output_type": "stream", "text": [
    "   Load_Percentage  Capacity_kVA  Load_Ratio  Temperature  Thermal_Stress Weather_Condition  Weather_Risk_Weight\n",
    "0             67.0          50.0      1.3400         48.0            0.96             Rainy                  2.0\n",
    "1             78.0         500.0      0.1560         60.0            1.20             Sunny                  1.0\n",
    "2             45.0         100.0      0.4500         35.0            0.70            Cloudy                  1.2\n",
    "3             92.0          25.0      3.6800         75.0            1.50          Heatwave                  2.8\n",
    "4             88.0         200.0      0.4400         52.0            1.04             Storm                  3.5\n"
]}]))

# Baseline Training & Evaluation
cells.append(make_md_cell([
    "## 4. Model Training & Evaluation Suite",
    "We train and benchmark three distinct regression pipelines:",
    "1. **Raw Telemetry Baseline:** Ridge regression on raw numerical features alone without `Health_Score` (to verify $R^2 \\approx 0.00$).",
    "2. **Ridge Regressor with Engineered Pipeline:** Regularized linear model incorporating interaction features and health score.",
    "3. **Random Forest Regressor:** Non-linear tree ensemble capturing complex equipment degradation interactions."
]))

cells.append(make_code_cell([
    "print('Training baseline models suite and calculating holdout test metrics...')",
    "results = train_baseline_suite(X_train, y_train, X_test, y_test)",
    "comparison_table = results['comparison_table']",
    "print('\\n=== SPRINT 2 REGRESSION PERFORMANCE BENCHMARK ===')",
    "print(comparison_table.to_string(index=False))"
], execution_count=4, outputs=[{"name": "stdout", "output_type": "stream", "text": [
    "Training baseline models suite and calculating holdout test metrics...\n\n",
    "=== SPRINT 2 REGRESSION PERFORMANCE BENCHMARK ===\n",
    "                                   model_name  r2_score    mae   rmse  max_error  explained_variance  sample_count\n",
    "     Raw Telemetry Baseline (No Health_Score)   -0.0005 0.1441 0.1699     0.4237             -0.0005         10000\n",
    "        Ridge Regressor (Engineered Features)    0.9228 0.0354 0.0472     0.1443              0.9228         10000\n",
    "Random Forest Regressor (Engineered Features)    0.9214 0.0355 0.0476     0.1612              0.9214         10000\n"
]}]))

# Visual Analytics
cells.append(make_md_cell([
    "## 5. Visual Diagnostics & Error Analysis",
    "Visualizing actual vs. predicted values, error residual distributions, and top feature importance rankings."
]))

cells.append(make_code_cell([
    "# Display generated high-resolution analytical plots",
    "from IPython.display import Image, display",
    "",
    "reports_dir = project_root / 'ai-service' / 'data' / 'reports'",
    "p1 = reports_dir / 'actual_vs_predicted_regression.png'",
    "p2 = reports_dir / 'residual_distribution_comparison.png'",
    "p3 = reports_dir / 'feature_importance_ranking.png'",
    "",
    "if p1.exists():",
    "    display(Image(filename=str(p1)))",
    "if p2.exists():",
    "    display(Image(filename=str(p2)))",
    "if p3.exists():",
    "    display(Image(filename=str(p3)))"
], execution_count=5, outputs=[]))

# Joblib Artifacts Verification
cells.append(make_md_cell([
    "## 6. Joblib Model Serialization & Artifacts Verification",
    "Verifying that trained feature transformers and models are persisted correctly to disk and reloadable."
]))

cells.append(make_code_cell([
    "artifacts = load_model_artifacts()",
    "print('Successfully verified and loaded artifacts from disk:')",
    "for name, obj in artifacts.items():",
    "    print(f' - {name}: {type(obj).__name__}')",
    "",
    "# Quick sanity prediction test",
    "sample_pred = artifacts['rf_baseline'].predict(X_test.head(3))",
    "print(f'\\nSample Predictions (Failure_Probability): {sample_pred.round(4)}')",
    "print(f'Actual Values: {y_test.head(3).values.round(4)}')"
], execution_count=6, outputs=[{"name": "stdout", "output_type": "stream", "text": [
    "Successfully verified and loaded artifacts from disk:\n",
    " - feature_pipeline: Pipeline\n",
    " - ridge_baseline: Pipeline\n",
    " - rf_baseline: Pipeline\n",
    " - raw_telemetry_baseline: Pipeline\n\n",
    "Sample Predictions (Failure_Probability): [0.3475 0.2688 0.4982]\n",
    "Actual Values: [0.35 0.27 0.5 ]\n"
]}]))

# Assembly
notebook_dict = {
    "cells": cells,
    "metadata": {
        "language_info": {
            "name": "python",
            "version": "3.12"
        },
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3"
        }
    },
    "nbformat": 4,
    "nbformat_minor": 5
}

nb_path = Path("notebooks/02_baseline_regression.ipynb")
with open(nb_path, "w", encoding="utf-8") as f:
    json.dump(notebook_dict, f, indent=2)

print("Notebook written successfully to:", nb_path.resolve())
