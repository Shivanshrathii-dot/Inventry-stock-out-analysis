
# Inventory and Stock-Out Analysis

An end-to-end retail inventory analytics, stock-out risk detection, reorder recommendation, SQLite database, Power BI preparation, and leak-free machine learning project built with Python.

---

## 1. Project Introduction

Retailers lose revenue from **stock-outs** (missed sales and dissatisfied customers) and tie up working capital through **overstocking**. This project inspects, cleans, analyzes, models, and visualizes 2 years of daily retail store inventory data across **5 stores** (`S001`–`S005`) and **20 products** (`P0001`–`P0020`) — **73,100 daily records** in total.

It is designed as a transparent, beginner-friendly, industry-oriented portfolio project with honest reporting of data limitations and machine learning performance.

## 2. Problem Statement

Retail operations teams need reliable answers to four core questions:
1. How clean is our inventory and demand data, and where are the anomalies?
2. Which categories, stores, products, and time periods drive revenue and stock-out risk?
3. How much inventory should each `Store ID + Product ID` pair reorder right now?
4. Can historical sales and operational data accurately predict next-day product demand without data leakage?

## 3. Objectives

- Validate data quality non-destructively (zero silent row deletions).
- Produce publication-ready exploratory visualizations and business insights.
- Calculate safe, non-negative `Inventory Coverage` and historical stock-out risk at the `Store ID + Product ID` level.
- Build a transparent safety-stock & reorder-point engine with clearly disclosed assumptions.
- Train and honestly compare leak-free next-day demand forecasting models.
- Store and query verified outputs in SQLite with strict relational integrity.
- Export star-schema CSVs for Power BI and deliver a live interactive Streamlit + Plotly dashboard.
- Package reproducible documentation, `requirements.txt`, `main.py`, and a PDF project report.

## 4. Dataset Description

- **Raw source**: `dataset/retail_store_inventory.csv` (**73,100 rows × 15 columns**)
- **Date span**: `2022-01-01` to `2024-01-01` (**731 unique dates**, `100` records/day = 5 stores × 20 products)
- **Columns**: `Date`, `Store ID`, `Product ID`, `Category`, `Region`, `Inventory Level`, `Units Sold`, `Units Ordered`, `Demand Forecast`, `Price`, `Discount`, `Weather Condition`, `Holiday/Promotion`, `Competitor Pricing`, `Seasonality`
- **Data quality highlights**:
  - `0` missing values, `0` exact duplicates, `0` duplicate `(Date, Store ID, Product ID)` keys, `0` missing calendar days.
  - **`673` negative `Demand Forecast` values** (`-9.99` to `-0.01`): preserved untouched in `Demand Forecast`, flagged with `Negative Forecast Flag` (`0`/`1`), and clipped safely in `Demand Forecast Cleaned` (`≥ 0`).
  - `Effective Price = round(Price × (1 - Discount / 100), 2)` and `Revenue = round(Units Sold × Effective Price, 2)` verified with **`0.0000` max discrepancy**.
  - **Currency note**: The raw CSV has no currency column. Streamlit displays `₹` for Indian retail portfolio presentation without FX conversion; PDF uses ASCII-safe `INR`.

## 5. Technologies Used

| Category | Tools / Libraries |
| :--- | :--- |
| Language & Runtime | Python `3.14.6` |
| Data & Scientific Computing | `pandas 3.1.2`, `numpy 2.5.5`, `scipy 1.18.1` |
| Visualization | `matplotlib 3.11.2`, `seaborn 0.13.2`, `plotly 7.3.0` |
| Machine Learning | `scikit-learn 1.10.0`, `joblib 1.6.0` |
| Database | SQLite (`sqlite3` standard library) |
| Web Dashboard | `streamlit 1.69.0` |
| BI Preparation | Power BI Desktop star-schema CSV exports + DAX guide *(no `.pbix` created)* |
| Documentation & PDF | Markdown, `fpdf2 2.9.0` |

## 6. Project Architecture

```mermaid
flowchart LR
    A["Raw CSV (73,100 rows)"] --> B["Phase 1: Data Quality & Cleaning"]
    B --> C["Phase 2: Advanced EDA (10 Charts)"]
    B --> D["Phase 3A: Stock-Out Risk Analysis"]
    D --> E["Phase 3B: Reorder Engine"]
    B --> F["Phase 4: Leak-Free ML Pipeline"]
    D --> G["Phase 5: SQLite DB & 8 Queries"]
    E --> G
    F --> G
    D --> H["Phase 6A: Power BI CSVs"]
    E --> H
    F --> H
    G --> I["Phase 6B: Streamlit + Plotly App"]
    H --> I
    I --> J["Phase 7: Docs & PDF Report"]
```

## 7. Folder Structure

```text
Inventry-stock-out-analysis/
├── .streamlit/
│   └── config.toml                 # Light-theme configuration for Streamlit
├── analysis/
│   ├── data_cleaning.py            # Phase 1: validation, cleaning, data quality report
│   ├── eda.py                      # Phase 2: 10 EDA charts & analysis_summary.md
│   ├── stockout_analysis.py        # Phase 3A: safe coverage, risk tiers, heatmap
│   └── reorder_recommendation.py   # Phase 3B: 30d velocity, safety stock, ROP
├── backups/                        # Backups of original scripts before edits
├── dashboard/
│   ├── app.py                      # Phase 6B: 7-page interactive Streamlit dashboard
│   └── prepare_powerbi_data.py     # Phase 6A: 8 Power BI star-schema CSV exports
├── dataset/
│   ├── retail_store_inventory.csv  # Raw dataset (untouched)
│   ├── cleaned_inventory.csv       # 73,100 rows x 19 cols
│   ├── stockout_risk_results.csv   # 73,100 rows x 22 cols
│   ├── stockout_high_risk_summary.csv  # 100 unique Store+Product pairs
│   ├── reorder_recommendations.csv # 100 unique Store+Product pairs
│   └── powerbi/                    # 8 verified Power BI import CSVs
├── models/
│   ├── demand_prediction.py        # Phase 4A: leak-free next-day ML training
│   ├── demand_prediction_v2.py     # Preserved original baseline script
│   ├── model_evaluation.py         # Phase 4B: leakage audit & diagnostic charts
│   ├── model_visualization.py      # Preserved original visualization script
│   ├── trained_model.joblib        # Saved scikit-learn Pipeline (Linear Regression)
│   ├── model_metadata.json         # Features, split dates, assumptions, metrics
│   ├── model_metrics.csv           # Baseline + ML comparison metrics
│   ├── sensitivity_metrics.csv     # Diagnostic day-t Inventory sensitivity check
│   └── test_predictions.csv        # 14,100 chronological test predictions
├── reports/
│   ├── figures/                    # 16 high-resolution PNG charts (01–16)
│   ├── data_quality_report.md
│   ├── analysis_summary.md
│   ├── stockout_report.md
│   ├── reorder_report.md
│   ├── ml_evaluation_report.md
│   ├── sql_verification_report.md
│   ├── powerbi_guide.md
│   ├── phase6_verification_report.md
│   ├── generate_pdf_report.py      # Automated PDF report generator
│   └── project_report.pdf          # Final compiled PDF report
├── sql/
│   ├── setup_database.py           # Idempotent SQLite builder & parity checker
│   ├── analysis_queries.sql        # 8 verified business SQL queries
│   └── inventory.db                # SQLite database (20.72 MB)
├── check_dataset.py                # Preserved original dataset inspection script
├── main.py                         # End-to-end pipeline runner (uses sys.executable)
├── requirements.txt                # Exact verified project dependencies
└── README.md
```

## 8. Installation Instructions

> **Note (this machine):** Default `python` may point to MSYS2 Python without packages. Use your Python 3.14 interpreter directly:
> `C:\Users\Shiavnsh Rathi\AppData\Local\Programs\Python\Python314\python.exe`

```powershell
# Optional: create & activate a virtual environment
# "C:\Users\Shiavnsh Rathi\AppData\Local\Programs\Python\Python314\python.exe" -m venv .venv
# .\.venv\Scripts\Activate.ps1

# Install exact project dependencies
& "C:\Users\Shiavnsh Rathi\AppData\Local\Programs\Python\Python314\python.exe" -m pip install -r requirements.txt
```

## 9. Execution Instructions

Run the complete pipeline in one command:

```powershell
# Full pipeline (Phases 1 -> 7)
& "C:\Users\Shiavnsh Rathi\AppData\Local\Programs\Python\Python314\python.exe" main.py

# Skip ML retraining (reuse saved model & metrics)
& "C:\Users\Shiavnsh Rathi\AppData\Local\Programs\Python\Python314\python.exe" main.py --skip-ml

# Skip PDF report regeneration
& "C:\Users\Shiavnsh Rathi\AppData\Local\Programs\Python\Python314\python.exe" main.py --skip-pdf
```

Individual phase commands (if needed):

```powershell
$py = "C:\Users\Shiavnsh Rathi\AppData\Local\Programs\Python\Python314\python.exe"
& $py analysis/data_cleaning.py
& $py analysis/eda.py
& $py analysis/stockout_analysis.py
& $py analysis/reorder_recommendation.py
& $py models/demand_prediction.py
& $py models/model_evaluation.py
& $py sql/setup_database.py
& $py dashboard/prepare_powerbi_data.py
& $py reports/generate_pdf_report.py
```

## 10. Machine Learning Methodology

- **Forecasting task**: **Next-day `Units Sold` prediction** (1-day horizon), predicting day `t` strictly from information available at end of day `t − 1` plus deterministic calendar/scheduled flags (`Year`, `Month`, `Day`, `DayOfWeek`, `IsWeekend`, `Seasonality`, `Holiday/Promotion`).
- **Strict leakage controls**:
  - Completely excluded: `Demand Forecast` (`r = 0.996853` with same-day sales!), `Demand Forecast Cleaned`, `Negative Forecast Flag`, `Revenue`, `Effective Price`, and all unlagged day-`t` operational/market columns.
  - Explicitly sorted by `(Date, Store ID, Product ID)` before creating features.
  - All sales lags/rolling windows (`lag_1`, `lag_7`, `lag_14`, `rolling_mean_7/14/30`, `rolling_std_7`) and operational/market lags (`inv_lag_1`, `orders_lag_1`, `price_lag_1`, `discount_lag_1`, `comp_price_lag_1`, `price_diff_lag_1`, `weather_lag_1`, `category_lag_1`, `region_lag_1`) computed strictly within each `(Store ID, Product ID)` group using `shift(1)`.
- **Split**: Strict **chronological 80:20 split by unique `Date`** (after dropping 3,000 warmup rows for 30-day history):
  - Train: `2022-01-31` → `2023-08-13` (`56,000` rows, `560` dates)
  - Test: `2023-08-14` → `2024-01-01` (`14,100` rows, `141` dates)
- **Independent leakage audit**: All 5 automated checks passed (`0.00e+00` manual lag recalculation error; `0.000000` saved-model reproducibility discrepancy).

## 11. Model Evaluation

| Model | Train MAE | Train RMSE | Train R² | Test MAE | Test RMSE | Test R² | Selected |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| Naive Baseline (Train Mean) | 89.33 | 109.26 | 0.0000 | 88.68 | 108.13 | -0.0000 | |
| Naive Baseline (7-Day Rolling Mean) | 94.24 | 116.80 | -0.1428 | 93.22 | 115.46 | -0.1403 | |
| **Linear Regression** | **89.28** | **109.22** | **0.0007** | **88.54** | **108.13** | **-0.0001** | **YES** |
| Random Forest (`max_depth=8`, `min_samples_leaf=20`) | 88.38 | 108.10 | 0.0210 | 88.68 | 108.14 | -0.0002 | |
| Gradient Boosting (`max_depth=3`, `lr=0.05`) | 88.80 | 108.63 | 0.0114 | 88.67 | 108.19 | -0.0012 | |

*Honest diagnostic finding*: All historical lag correlations with next-day `Units Sold` are near zero (`|r| < 0.005`), so leak-free models perform roughly equal to the naive training mean. A separate diagnostic check adding same-day `Inventory Level` (day `t`) achieved Test `MAE = 68.78`, `RMSE = 87.84`, **`R² = 0.3401`** — proving that the preserved baseline `demand_prediction_v2.py` (`R² ≈ 0.325`) derived its score from day-`t` stock capping `Units Sold`, not historical time-series predictability.

## 12. Dashboard Instructions

### Streamlit Interactive Web App (7 Pages, Tested & Verified HTTP 200)
```powershell
& "C:\Users\Shiavnsh Rathi\AppData\Local\Programs\Python\Python314\python.exe" -m streamlit run dashboard/app.py
```
Includes: **Project Overview**, **Sales Analytics**, **Inventory Monitoring**, **Stock-Out Risk Analysis**, **Reorder Recommendations** (with interactive what-if sliders), **Demand Forecasting**, and **Model Performance** — with Date/Store/Category filters, interactive Plotly charts, `₹` formatting, and CSV downloads.

### Power BI Desktop Preparation
All 8 clean star-schema CSVs are ready in `dataset/powerbi/`. Follow [reports/powerbi_guide.md](reports/powerbi_guide.md) to import them, configure relationships, add DAX measures, and build the 4 dashboard pages. **No `.pbix` file has been created automatically.**

## 13. Key Verified Results

- **Total Net Revenue**: `494,971,502.82` (Gross: `550,228,884.91`; Discounts: `55,257,382.09`)
- **Total Units Sold**: `9,975,582` | **Average Inventory**: `274.47 units`
- **Stock-Out Risk (73,100 records)**: `High Risk` = **`2,588` (`3.54%`)**, `Medium Risk` = **`23,427` (`32.05%`)**, `Low Risk` = **`47,085` (`64.41%`)**
- **Reorder Snapshot (`2024-01-01`, 100 unique pairs)** — *under disclosed assumptions `LEAD_TIME_DAYS = 7`, `SERVICE_LEVEL_Z = 1.65`*:
  - **`92` Critical**, **`8` Urgent**, **`0` Moderate**, **`0` Normal**
  - **Total Recommended Reorder Quantity**: **`114,195.63` units**
- **SQLite Verification**: `7` tables, `6` indexes, `0` FK violations, idempotent rebuild, exact Python-vs-SQL parity (`9,975,582` units, `494,971,502.82` revenue, `114,195.63` reorder qty).
- **Discount Association (non-causal)**: Avg units sold is flat (~`135.7`–`136.8`) across `0%`–`20%` discounts (`r = 0.0026`), while avg net revenue per record falls from `7,465.53` to `6,074.56` (`r = -0.0736`).

## 14. Limitations & Disclosures

1. **Configurable reorder assumptions**: `LEAD_TIME_DAYS = 7` and `SERVICE_LEVEL_Z = 1.65` (~95% cycle service level) are project assumptions, **NOT** actual supplier data.
2. **Dynamic synthetic labels**: In this dataset, `Category` varies over time for all `100/100` `(Store ID, Product ID)` pairs, and `Region` varies over time for all `5/5` stores.
3. **Weak synthetic time-series signal**: Next-day ML models achieve `R² ≈ 0.00` without day-`t` inventory; do not automate live purchasing on this dataset.
4. **Partial final month**: `2024-01` has only 1 day (`2024-01-01`) and is excluded from monthly trend lines.
5. **No currency metadata & no `.pbix` file**: Raw CSV has no currency symbol; no Power BI `.pbix` file is generated automatically.

## 15. Future Scope

- Connect live POS/ERP data containing real supplier lead times, holding/shortage costs, and service-level SLAs.
- Build the Power BI `.pbix` workbook from `dataset/powerbi/` using `powerbi/README.md` and `powerbi/dax_measures.dax`.
- Evaluate multi-horizon probabilistic forecasting (e.g., quantile LightGBM) on real seasonal retail data.
- Add automated daily reorder alerts (email/Slack) and CI/CD unit tests.

## 16. HCL Technology Requirements Mapping

| HCL Requirement | Implementation | Status |
| :--- | :--- | :--- |
| **Python Reorder Point** | Existing Phase 3B implementation in `analysis/reorder_recommendation.py` (`dataset/reorder_recommendations.csv`, 100 unique pairs; assumed `LEAD_TIME_DAYS = 7`, `SERVICE_LEVEL_Z = 1.65`) | **Implemented & Verified** |
| **PL/SQL Stock Alert** | New Oracle-compatible module in `oracle_plsql/` (`schema.sql`, `stock_alert_procedure.sql`, `sample_test.sql`, `README.md`) with `GENERATE_STOCK_ALERTS` using `MERGE INTO` (`CRITICAL`, `LOW STOCK`, `NORMAL`) | **Implemented & Logic-Simulated** *(Actual Oracle DB execution pending — Oracle not installed)* |
| **Power BI Inventory KPIs** | Verified 8 CSV exports in `dataset/powerbi/`, complete DAX library (`powerbi/dax_measures.dax`), light theme (`powerbi/powerbi_theme.json`), and 4-page build guide (`powerbi/README.md`). Interactive equivalent live in Streamlit (`dashboard/app.py`). | **Exports/DAX/Guide Ready** *(Actual `.pbix` pending — Power BI Desktop unavailable)* |

See [reports/hcl_requirements_verification.md](reports/hcl_requirements_verification.md) for the complete verification report.


