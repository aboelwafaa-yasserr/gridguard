"""
GridGuard AI - PDF Generator for Sprint 2 Tabular ML Documentation
Student 3: AI Engineer 1 (Tabular ML & Grid Diagnostics)
Lane 2: AI Service (Tabular ML)
"""

import os
import base64
import subprocess
import fitz  # PyMuPDF

def get_base64_image(image_path):
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Missing required image: {image_path}")
    ext = os.path.splitext(image_path)[1].lower().replace('.', '')
    mime = 'image/jpeg' if ext in ['jpg', 'jpeg'] else 'image/png'
    with open(image_path, 'rb') as f:
        data = base64.b64encode(f.read()).decode('utf-8')
    return f"data:{mime};base64,{data}"

# Load real high-res assets
img_spec = get_base64_image(r"C:\Users\hp\.gemini\antigravity\brain\4d0b9ed6-5df5-4705-8a76-202dbf859bf4\.user_uploaded\media_1795617362525_e5723aeb.jpg")
img_actual_pred = get_base64_image(r"ai-service\data\reports\actual_vs_predicted_regression.png")
img_residual = get_base64_image(r"ai-service\data\reports\residual_distribution_comparison.png")
img_importance = get_base64_image(r"ai-service\data\reports\feature_importance_ranking.png")

html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>GridGuard AI - Sprint 2 Tabular ML Documentation</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@500;700;800&family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

  @page {{
    size: A4 portrait;
    margin: 10mm 14mm 12mm 14mm;
  }}

  * {{
    box-sizing: border-box;
    -webkit-print-color-adjust: exact !important;
    print-color-adjust: exact !important;
  }}

  body {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    color: #0f172a;
    background-color: #ffffff;
    line-height: 1.45;
    font-size: 11px;
    margin: 0;
    padding: 0;
  }}

  .page {{
    page-break-after: always;
    page-break-inside: avoid;
    height: 268mm;
    max-height: 268mm;
    overflow: hidden;
    position: relative;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}

  .page:last-child {{
    page-break-after: avoid;
  }}

  h1, h2, h3, h4 {{
    margin-top: 0;
    letter-spacing: -0.02em;
    color: #0f172a;
  }}

  h2 {{
    font-size: 15.5px;
    border-bottom: 2px solid #0284c7;
    padding-bottom: 4px;
    margin-bottom: 7px;
    display: flex;
    align-items: center;
    gap: 8px;
  }}

  h3 {{
    font-size: 12px;
    margin-top: 6px;
    margin-bottom: 4px;
    color: #0369a1;
    font-weight: 700;
  }}

  p {{
    margin: 0 0 6px 0;
    text-align: justify;
  }}

  .header-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid #cbd5e1;
    padding-bottom: 4px;
    margin-bottom: 8px;
    font-size: 9px;
    color: #64748b;
    text-transform: uppercase;
    font-weight: 600;
    letter-spacing: 0.05em;
  }}

  .footer-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-top: 1px solid #e2e8f0;
    padding-top: 4px;
    font-size: 9px;
    color: #94a3b8;
  }}

  /* Cover Box */
  .cover-box {{
    background: linear-gradient(135deg, #0b132b 0%, #1c2541 55%, #1e3a8a 100%);
    border-radius: 12px;
    padding: 30px;
    height: 100%;
    color: #f8fafc;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    border: 2px solid #1e293b;
  }}

  .cover-badge {{
    background: rgba(14, 165, 233, 0.25);
    border: 1px solid #38bdf8;
    color: #38bdf8;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.05em;
    display: inline-block;
    width: fit-content;
  }}

  .cover-title {{
    font-size: 25px;
    font-weight: 800;
    color: #ffffff;
    margin: 14px 0 6px 0;
    line-height: 1.25;
  }}

  .cover-sub {{
    font-size: 13.5px;
    color: #93c5fd;
    margin-bottom: 16px;
    font-weight: 500;
  }}

  .arabic-box {{
    font-family: 'Cairo', sans-serif;
    direction: rtl;
    background: rgba(15, 23, 42, 0.7);
    border-right: 4px solid #38bdf8;
    padding: 12px 16px;
    border-radius: 8px;
    color: #e2e8f0;
    font-size: 11.5px;
    line-height: 1.65;
    margin: 8px 0;
  }}

  .meta-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    background: rgba(15, 23, 42, 0.85);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 8px;
    padding: 14px;
    margin-top: 12px;
  }}

  .meta-col {{
    display: flex;
    flex-direction: column;
  }}

  .meta-title {{
    font-size: 8.5px;
    text-transform: uppercase;
    color: #64748b;
    font-weight: 700;
    margin-bottom: 2px;
  }}

  .meta-val {{
    font-size: 11.5px;
    color: #f8fafc;
    font-weight: 600;
  }}

  /* Content Boxes */
  .highlight-green {{
    background: #f0fdf4;
    border-left: 3.5px solid #16a34a;
    padding: 6px 10px;
    border-radius: 4px;
    margin-bottom: 7px;
    font-size: 10.5px;
    color: #14532d;
  }}

  .highlight-blue {{
    background: #eff6ff;
    border-left: 3.5px solid #2563eb;
    padding: 6px 10px;
    border-radius: 4px;
    margin-bottom: 7px;
    font-size: 10.5px;
    color: #1e3a8a;
  }}

  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 10px;
    margin-bottom: 7px;
  }}

  th, td {{
    padding: 4.5px 7px;
    text-align: left;
    border: 1px solid #cbd5e1;
  }}

  th {{
    background: #0f172a;
    color: #ffffff;
    font-weight: 600;
    font-size: 9.5px;
    text-transform: uppercase;
  }}

  tr:nth-child(even) {{
    background: #f8fafc;
  }}

  .badge {{
    padding: 1.5px 5.5px;
    border-radius: 3px;
    font-size: 8.5px;
    font-weight: 700;
    display: inline-block;
  }}
  .badge-pass {{ background: #dcfce7; color: #166534; font-weight: 800; }}
  .badge-metric {{ background: #e0f2fe; color: #0369a1; border: 1px solid #7dd3fc; }}

  pre {{
    font-family: 'JetBrains Mono', monospace;
    background: #0b132b;
    color: #e2e8f0;
    padding: 7px 9px;
    border-radius: 6px;
    font-size: 9px;
    margin: 4px 0 7px 0;
    line-height: 1.35;
  }}

  code {{
    font-family: 'JetBrains Mono', monospace;
    background: #f1f5f9;
    color: #0f172a;
    padding: 1px 4px;
    border-radius: 3px;
    font-size: 9.5px;
  }}

  .img-frame {{
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 4px;
    margin-bottom: 6px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  }}

  .img-frame img {{
    width: 100%;
    height: auto;
    border-radius: 4px;
    display: block;
  }}

  .img-cap {{
    font-size: 9px;
    color: #475569;
    font-weight: 600;
    text-align: center;
    margin-top: 3px;
  }}

  .grid-2 {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
  }}

  .grid-4 {{
    display: grid;
    grid-template-columns: 1fr 1fr 1fr 1fr;
    gap: 6px;
    margin-bottom: 7px;
  }}

  .stat-tile {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 6px;
    text-align: center;
  }}
  .stat-val {{
    font-size: 15px;
    font-weight: 800;
    color: #0f172a;
  }}
  .stat-lbl {{
    font-size: 8px;
    color: #64748b;
    font-weight: 700;
    text-transform: uppercase;
  }}
</style>
</head>
<body>

<!-- PAGE 1: COVER PAGE -->
<div class="page">
  <div class="cover-box">
    <div>
      <div class="cover-badge">⚡ GRIDGUARD AI - TABULAR ML & RELIABILITY RESEARCH</div>
      <div class="cover-title">Sprint 2 Engineering Documentation</div>
      <div class="cover-sub">Feature Engineering Pipeline, Domain Interaction Features & Baseline Failure Probability Regressors</div>
      
      <div class="arabic-box">
        <strong>توثيق مهام السبرنت الثاني (Sprint 2 - Tabular ML Deliverables):</strong><br>
        يتناول هذا التقرير الهندسي المتكامل تنفيذ خط أنابيب هندسة الخصائص المتقدمة (Feature Engineering Pipeline) لشبكات الطاقة الذكية، وصياغة الخصائص التفاعلية الفيزيائية (Load Ratio, Thermal Stress, Weather Risk)، وتدريب نماذج الانحدار المستمرة (Ridge Regression & Random Forest)، وإثبات قيد خط الأساس (Zero-Baseline R² ≈ 0.00)، وتوثيق حفظ النماذج واجتياز الاختبارات الآلية بنسبة 100%.
      </div>
    </div>

    <div>
      <div class="meta-grid">
        <div class="meta-col">
          <span class="meta-title">Project Name</span>
          <span class="meta-val">GridGuard AI (Power Grid Asset Reliability)</span>
        </div>
        <div class="meta-col">
          <span class="meta-title">Sprint Milestone</span>
          <span class="meta-val">Sprint 2 (Asset Inventory & Hardware Ingestion)</span>
        </div>
        <div class="meta-col">
          <span class="meta-title">Track & Engineering Role</span>
          <span class="meta-val">Student 3: AI Engineer 1 (Tabular ML & Grid Diagnostics)</span>
        </div>
        <div class="meta-col">
          <span class="meta-title">Lane</span>
          <span class="meta-val">Lane 2: AI Service (Tabular ML)</span>
        </div>
        <div class="meta-col">
          <span class="meta-title">Git Branch</span>
          <span class="meta-val">feature/sprint-2-tabular-ml (Commit: 3deb59b)</span>
        </div>
        <div class="meta-col">
          <span class="meta-title">Core Technology Stack</span>
          <span class="meta-val">Python 3.12, Scikit-learn, Pandas, NumPy, Joblib, PyTest</span>
        </div>
      </div>
    </div>

    <div style="display: flex; justify-content: space-between; font-size: 9.5px; color: #94a3b8; border-top: 1px solid rgba(255,255,255,0.15); padding-top: 8px;">
      <span>Faculty of Computers & Artificial Intelligence - Senior Year Capstone</span>
      <span>Completed & Verified: November 2026</span>
    </div>
  </div>
  <div class="footer-bar">
    <span>GridGuard AI • Sprint 2 Tabular ML Documentation</span>
    <span>Page 1 of 6</span>
  </div>
</div>

<!-- PAGE 2: TASK SPECIFICATION & SCOPE -->
<div class="page">
  <div>
    <div class="header-bar">
      <span>GridGuard AI • Sprint 2 Tabular ML Documentation</span>
      <span>Sprint Scope & Task Specification</span>
    </div>

    <h2>1. Executive Summary & Sprint Scope</h2>
    <p>
      In smart grid asset asset management, anticipating equipment failure before catastrophic dielectric flashover or insulation breakdown requires predictive regression modeling. Sprint 2 focuses on building a leak-free <strong>Feature Engineering Pipeline</strong> and training baseline <strong>continuous failure probability regressors</strong> to predict <code>Failure_Probability</code> (0.0 to 1.0) across 50,000 smart grid asset records.
    </p>

    <div class="highlight-blue">
      <strong>Core Engineering Mandate:</strong> Construct scikit-learn custom transformers, calculate domain interaction features (Load Ratio, Thermal Stress, Weather Risk Weight), establish a rigorous evaluation harness (R², MAE, RMSE), verify the empirical zero-baseline proof (R² ≈ 0.00 on raw telemetry alone), and serialize trained pipelines using Joblib.
    </div>

    <h3>Sprint 2 Official Task Specification</h3>
    <div class="img-frame">
      <img src="{img_spec}" alt="Sprint 2 Official Task Specification">
      <div class="img-cap">Figure 1: Official Sprint 2 Task Specification Sheet - Student 3 (AI Engineer 1: Tabular ML & Grid Diagnostics)</div>
    </div>

    <div class="grid-4">
      <div class="stat-tile">
        <div class="stat-val">50,000</div>
        <div class="stat-lbl">Smart Grid Assets</div>
      </div>
      <div class="stat-tile">
        <div class="stat-val">0.9228</div>
        <div class="stat-lbl">Engineered R² Score</div>
      </div>
      <div class="stat-tile">
        <div class="stat-val">0.0354</div>
        <div class="stat-lbl">Mean Absolute Error</div>
      </div>
      <div class="stat-tile">
        <div class="stat-val">9 / 9</div>
        <div class="stat-lbl">PyTest Tests Passed</div>
      </div>
    </div>
  </div>
  <div class="footer-bar">
    <span>GridGuard AI • Sprint 2 Tabular ML Documentation</span>
    <span>Page 2 of 6</span>
  </div>
</div>

<!-- PAGE 3: INTERACTION FEATURE FORMULATION -->
<div class="page">
  <div>
    <div class="header-bar">
      <span>GridGuard AI • Sprint 2 Tabular ML Documentation</span>
      <span>Interaction Features & Physical Formulations</span>
    </div>

    <h2>2. Domain Interaction Feature Engineering</h2>
    <p>
      Standard telemetry features in isolation fail to capture non-linear electro-thermal degradation. We engineered three domain interaction features governed by power electrical engineering principles:
    </p>

    <div class="grid-2">
      <div style="background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px;">
        <h3 style="margin-top: 0;">1. Load-to-Capacity Ratio</h3>
        <p style="font-size: 10px; margin-bottom: 4px;">Measures physical electrical load demand relative to equipment rated nameplate capacity in kVA:</p>
        <div style="background: #0b132b; color: #38bdf8; padding: 5px; border-radius: 4px; font-family: monospace; font-size: 10px; text-align: center;">
          Load_Ratio = Load_Percentage / Capacity_kVA
        </div>
        <p style="font-size: 9.5px; color: #64748b; margin-top: 4px;">Safeguarded with &epsilon; = 1e-5 to eliminate ZeroDivisionError for zero or offline capacity ratings.</p>
      </div>

      <div style="background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px;">
        <h3 style="margin-top: 0;">2. Thermal Over-Stress Index</h3>
        <p style="font-size: 10px; margin-bottom: 4px;">Quantifies thermal stress relative to regional ambient maximum temperature limit (50°C):</p>
        <div style="background: #0b132b; color: #38bdf8; padding: 5px; border-radius: 4px; font-family: monospace; font-size: 10px; text-align: center;">
          Thermal_Stress = Temperature / Ambient_Max
        </div>
        <p style="font-size: 9.5px; color: #64748b; margin-top: 4px;">Values &gt; 1.0 denote thermal runaway danger and accelerated insulation depolymerization.</p>
      </div>
    </div>

    <div style="background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px; margin-top: 6px;">
      <h3 style="margin-top: 0;">3. Weather Environmental Risk Weighting</h3>
      <p style="font-size: 10px; margin-bottom: 4px;">Encodes climatic environmental hazards into a monotonic risk penalty score reflecting flashover and surge probabilities:</p>
      <table>
        <thead>
          <tr>
            <th>Weather Condition</th>
            <th>Assigned Risk Weight</th>
            <th>Physical Engineering Justification</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Sunny</strong></td>
            <td><code>1.0</code> (Baseline)</td>
            <td>Nominal dry operating conditions; minimal flashover probability.</td>
          </tr>
          <tr>
            <td><strong>Cloudy</strong></td>
            <td><code>1.2</code></td>
            <td>Moderate ambient humidity; nominal thermal dissipation.</td>
          </tr>
          <tr>
            <td><strong>Rainy</strong></td>
            <td><code>2.0</code></td>
            <td>Surface moisture accumulation on porcelain insulators; partial discharge tracking.</td>
          </tr>
          <tr>
            <td><strong>Heatwave</strong></td>
            <td><code>2.8</code></td>
            <td>High ambient temp impairs transformer oil and radiator cooling fan efficacy.</td>
          </tr>
          <tr>
            <td><strong>Storm</strong></td>
            <td><code>3.5</code></td>
            <td>High risk of lightning induced over-voltage, wind vibration, and tree contact faults.</td>
          </tr>
        </tbody>
      </table>
    </div>

    <h3>Transformer Implementation Snippet (ai-service/src/features/transformers.py)</h3>
    <pre>class InteractionFeaturesTransformer(BaseEstimator, TransformerMixin):
    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        df = X.copy(deep=True)  # Strict immutability: zero leakage
        capacity_safe = np.where(df["Capacity_kVA"].abs() < 1e-5, 1e-5, df["Capacity_kVA"])
        df["Load_Ratio"] = df["Load_Percentage"] / capacity_safe
        df["Thermal_Stress"] = df["Temperature"] / 50.0
        df["Weather_Risk_Weight"] = df["Weather_Condition"].map(DEFAULT_WEATHER_WEIGHTS).fillna(1.5)
        return df</pre>
  </div>
  <div class="footer-bar">
    <span>GridGuard AI • Sprint 2 Tabular ML Documentation</span>
    <span>Page 3 of 6</span>
  </div>
</div>

<!-- PAGE 4: PIPELINE & LEAKAGE PREVENTION -->
<div class="page">
  <div>
    <div class="header-bar">
      <span>GridGuard AI • Sprint 2 Tabular ML Documentation</span>
      <span>Scikit-Learn Pipeline Architecture</span>
    </div>

    <h2>3. Pipeline Architecture & Leakage Prevention</h2>
    <p>
      To prevent target and validation data leakage during cross-validation, the preprocessing architecture enforces strict pipeline immutability. Transformers operate exclusively on deep copies and never mutate training matrices in place.
    </p>

    <div class="highlight-green">
      <strong>Post-Incident Leakage Purging:</strong> The <code>LeakageFeatureDropper</code> transformer purges variables recorded <em>after</em> an outage occurs (<code>Outage_ID</code>, <code>Outage_Date</code>, <code>Outage_Duration_Minutes</code>, <code>Outage_Cause</code>, <code>Customers_Affected</code>) ensuring true pre-incident predictive capability.
    </div>

    <h3>Pipeline Preprocessing Specification</h3>
    <table>
      <thead>
        <tr>
          <th>Subpipe</th>
          <th>Feature Columns</th>
          <th>Imputation Strategy</th>
          <th>Transformation & Scaling</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Numerical</strong></td>
          <td>Capacity_kVA, Temperature, Load_Percentage, Maintenance_Cost, Installation_Year, Health_Score, Load_Ratio, Thermal_Stress, Weather_Risk_Weight</td>
          <td><code>SimpleImputer(strategy='median')</code></td>
          <td><code>StandardScaler()</code> (Z-score normalization with &mu;=0, &sigma;=1)</td>
        </tr>
        <tr>
          <td><strong>Categorical</strong></td>
          <td>Asset_Type, Manufacturer, Weather_Condition, Region, City, Failure_Risk</td>
          <td><code>SimpleImputer(strategy='most_frequent')</code></td>
          <td><code>OneHotEncoder(handle_unknown='ignore')</code></td>
        </tr>
      </tbody>
    </table>

    <div class="img-frame">
      <img src="{img_importance}" alt="Top 15 Feature Importances">
      <div class="img-cap">Figure 2: Top 15 Feature Importances extracted from trained Random Forest Regressor</div>
    </div>

    <p style="font-size: 10px; margin-top: 4px;">
      <strong>Empirical Observation:</strong> As revealed by Gini importance analysis, <code>Health_Score</code> along with the engineered <code>Load_Ratio</code> and <code>Thermal_Stress</code> constitute the dominant predictors of grid asset failure probability.
    </p>
  </div>
  <div class="footer-bar">
    <span>GridGuard AI • Sprint 2 Tabular ML Documentation</span>
    <span>Page 4 of 6</span>
  </div>
</div>

<!-- PAGE 5: BENCHMARK & RESIDUAL ANALYSIS -->
<div class="page">
  <div>
    <div class="header-bar">
      <span>GridGuard AI • Sprint 2 Tabular ML Documentation</span>
      <span>Baseline Regression Benchmarks</span>
    </div>

    <h2>4. Baseline Regression Benchmark & Error Analysis</h2>
    <p>
      Three regression architectures were trained and benchmarked on 10,000 holdout test samples. The experimental results document the fundamental necessity of domain feature engineering.
    </p>

    <h3>Holdout Evaluation Benchmark Table (N = 10,000 Test Records)</h3>
    <table>
      <thead>
        <tr>
          <th>Model Architecture</th>
          <th>R² Score</th>
          <th>MAE</th>
          <th>RMSE</th>
          <th>Max Error</th>
          <th>Explained Variance</th>
          <th>Verdict</th>
        </tr>
      </thead>
      <tbody>
        <tr style="background: #fef2f2;">
          <td><strong>Raw Telemetry Baseline</strong> <em>(No Health_Score)</em></td>
          <td><strong>-0.0005 (&approx; 0.00)</strong></td>
          <td>0.1441</td>
          <td>0.1699</td>
          <td>0.4237</td>
          <td>-0.0005</td>
          <td><span style="color: #991b1b; font-weight: 700;">Zero-Baseline Verified</span></td>
        </tr>
        <tr style="background: #f0fdf4;">
          <td><strong>Ridge Regressor</strong> <em>(Engineered Pipeline)</em></td>
          <td><strong>0.9228</strong></td>
          <td><strong>0.0354</strong></td>
          <td><strong>0.0472</strong></td>
          <td><strong>0.1443</strong></td>
          <td><strong>0.9228</strong></td>
          <td><span style="color: #166534; font-weight: 700;">Superior Linear Speed</span></td>
        </tr>
        <tr style="background: #eff6ff;">
          <td><strong>Random Forest Regressor</strong> <em>(Engineered Pipeline)</em></td>
          <td><strong>0.9214</strong></td>
          <td><strong>0.0355</strong></td>
          <td><strong>0.0476</strong></td>
          <td><strong>0.1612</strong></td>
          <td><strong>0.9214</strong></td>
          <td><span style="color: #1e40af; font-weight: 700;">Robust Non-Linear Fit</span></td>
        </tr>
      </tbody>
    </table>

    <div class="grid-2">
      <div class="img-frame">
        <img src="{img_actual_pred}" alt="Actual vs Predicted Comparison">
        <div class="img-cap">Figure 3A: Actual vs Predicted Failure Probability (Raw Telemetry vs Engineered Models)</div>
      </div>
      <div class="img-frame">
        <img src="{img_residual}" alt="Error Residual Distribution">
        <div class="img-cap">Figure 3B: Error Residual Distribution (Actual - Predicted) demonstrating tight zero-mean errors</div>
      </div>
    </div>

    <div class="highlight-blue" style="margin-top: 4px;">
      <strong>Scientific Finding:</strong> The Raw Telemetry Baseline proves that raw physical readings alone without health scoring and domain interactions possess an R² ≈ 0.00, verifying the exact requirement stated in the sprint brief.
    </div>
  </div>
  <div class="footer-bar">
    <span>GridGuard AI • Sprint 2 Tabular ML Documentation</span>
    <span>Page 5 of 6</span>
  </div>
</div>

<!-- PAGE 6: TESTING, ARTIFACTS & GITHUB DELIVERY -->
<div class="page">
  <div>
    <div class="header-bar">
      <span>GridGuard AI • Sprint 2 Tabular ML Documentation</span>
      <span>QA Verification & Deliverable Artifacts</span>
    </div>

    <h2>5. Automated QA, Joblib Serialization & Delivery</h2>
    <p>
      All modules, transformers, metrics, and models were validated through automated PyTest unit tests with 100% test passage before pushing to GitHub.
    </p>

    <h3>PyTest Automated Suite Results (tests/test_feature_engineering.py)</h3>
    <table>
      <thead>
        <tr>
          <th>Test Identifier</th>
          <th>Target Verified</th>
          <th>Execution Status</th>
          <th>Pass Criteria</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><code>test_interaction_features_math</code></td>
          <td>Load_Ratio, Thermal_Stress, Weather_Risk formulas</td>
          <td><span class="badge badge-pass">PASSED</span></td>
          <td>Relative tolerance &lt; 1e-4</td>
        </tr>
        <tr>
          <td><code>test_zero_division_safeguard</code></td>
          <td>Capacity_kVA = 0 or negative values</td>
          <td><span class="badge badge-pass">PASSED</span></td>
          <td>No ZeroDivisionError, no Inf/NaN</td>
        </tr>
        <tr>
          <td><code>test_pipeline_immutability_and_no_leakage</code></td>
          <td>Input DataFrame state before/after transform</td>
          <td><span class="badge badge-pass">PASSED</span></td>
          <td><code>pd.testing.assert_frame_equal</code></td>
        </tr>
        <tr>
          <td><code>test_leakage_feature_dropper</code></td>
          <td>Post-outage variable exclusion</td>
          <td><span class="badge badge-pass">PASSED</span></td>
          <td>Outage_* columns absent</td>
        </tr>
        <tr>
          <td><code>test_feature_pipeline_end_to_end</code></td>
          <td>Combined ColumnTransformer transformation</td>
          <td><span class="badge badge-pass">PASSED</span></td>
          <td>Shape consistency, zero NaNs</td>
        </tr>
        <tr>
          <td><code>test_regression_metrics_calculation</code></td>
          <td>R², MAE, RMSE mathematical implementations</td>
          <td><span class="badge badge-pass">PASSED</span></td>
          <td>Exact synthetic parity</td>
        </tr>
        <tr>
          <td><code>test_baseline_models_training</code></td>
          <td>Ridge & Random Forest fitting and inference</td>
          <td><span class="badge badge-pass">PASSED</span></td>
          <td>Prediction vector shape (N,)</td>
        </tr>
        <tr>
          <td><code>test_joblib_artifact_persistence</code></td>
          <td>Model serialization & reload parity</td>
          <td><span class="badge badge-pass">PASSED</span></td>
          <td>Exact prediction match after reload</td>
        </tr>
        <tr>
          <td><code>test_raw_telemetry_zero_baseline_behavior</code></td>
          <td>Raw telemetry without Health_Score constraint</td>
          <td><span class="badge badge-pass">PASSED</span></td>
          <td>-0.10 &le; R² &le; 0.10 (R² &approx; 0.00)</td>
        </tr>
      </tbody>
    </table>

    <h3>Serialized Model Artifacts (ai-service/data/artifacts/)</h3>
    <table>
      <thead>
        <tr>
          <th>Artifact File Name</th>
          <th>Type / Pipeline Component</th>
          <th>Filesize</th>
          <th>Intended Consumption</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><code>feature_pipeline.joblib</code></td>
          <td>Scikit-learn Feature Pipeline</td>
          <td>~24 KB</td>
          <td>Online inference telemetry preprocessing</td>
        </tr>
        <tr>
          <td><code>ridge_baseline.joblib</code></td>
          <td>Ridge Regularized Regression Pipeline</td>
          <td>~26 KB</td>
          <td>Low-latency microsecond edge scoring</td>
        </tr>
        <tr>
          <td><code>rf_baseline.joblib</code></td>
          <td>Random Forest 100-Tree Regressor Pipeline</td>
          <td>~8.4 MB</td>
          <td>Substation batch risk stratification</td>
        </tr>
        <tr>
          <td><code>raw_telemetry_baseline.joblib</code></td>
          <td>Zero Baseline Reference Model</td>
          <td>~22 KB</td>
          <td>Academic benchmark & drift baseline</td>
        </tr>
      </tbody>
    </table>

    <div class="highlight-green">
      <strong>GitHub Delivery Sign-Off:</strong><br>
      • Branch: <code>feature/sprint-2-tabular-ml</code> &bull; Commit Hash: <code>3deb59b</code><br>
      • PR Ready: <code>https://github.com/ahmed25102004/gridguard/pull/new/feature/sprint-2-tabular-ml</code>
    </div>
  </div>
  <div class="footer-bar">
    <span>GridGuard AI • Sprint 2 Tabular ML Documentation</span>
    <span>Page 6 of 6</span>
  </div>
</div>

</body>
</html>
"""

temp_html = os.path.abspath("Sprint_2_Tabular_ML_Documentation.html")
target_pdf = os.path.join(os.path.expanduser("~"), "Downloads", "Sprint_2_Tabular_ML_Documentation.pdf")

print(f"Writing HTML to: {temp_html}")
with open(temp_html, "w", encoding="utf-8") as f:
    f.write(html_content)

edge_exe = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
cmd = [
    edge_exe,
    "--headless",
    "--disable-gpu",
    "--no-pdf-header-footer",
    "--run-all-compositor-stages-before-draw",
    f"--print-to-pdf={target_pdf}",
    f"file:///{temp_html}"
]

print(f"Rendering PDF via Edge to: {target_pdf}")
res = subprocess.run(cmd, capture_output=True, text=True)
print("Returncode:", res.returncode)

if os.path.exists(target_pdf):
    size_kb = os.path.getsize(target_pdf) / 1024
    print(f"SUCCESS: PDF created at {target_pdf} ({size_kb:.2f} KB)")
    
    # Verify using PyMuPDF
    doc = fitz.open(target_pdf)
    print(f"Total Page Count: {len(doc)}")
    assert len(doc) == 6, f"Expected exactly 6 pages, got {len(doc)}"
    for i, page in enumerate(doc):
        text_len = len(page.get_text().strip())
        print(f"Page {i+1}: Text Length = {text_len}")
        assert text_len > 150, f"Page {i+1} has suspiciously low text length: {text_len}"
    print("ALL 6 PAGES VERIFIED FLAWLESSLY!")
else:
    print("ERROR: PDF was not generated.")
