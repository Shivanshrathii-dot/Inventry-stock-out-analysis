# Phase 6 Verification Report — Power BI Prep & Streamlit Dashboard

## 1. Files Created

- `dashboard/prepare_powerbi_data.py` — Generates and verifies 8 star-schema-ready CSV exports
- `dataset/powerbi/` — All 8 clean CSV exports (listed below)
- `reports/powerbi_guide.md` — Beginner-friendly Power BI Desktop import, relationship, DAX, slicer, and 4-page build guide *(no `.pbix` file created)*
- `dashboard/app.py` — Light-themed interactive 7-page Streamlit + Plotly web application
- `.streamlit/config.toml` — Light-theme palette and headless configuration
- `reports/phase6_verification_report.md` — This verification report

## 2. Installed Package Versions (Python 3.14.6)

| Package | Version |
| :--- | :--- |
| `streamlit` | `1.69.0` |
| `plotly` | `7.3.0` |
| `pandas` | `3.1.2` |
| `numpy` | `2.5.5` |

## 3. Power BI CSV Export Verification (`dataset/powerbi/`)

| File | Rows | Columns | Size (KB) | PK Duplicates | Nulls | Notes |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| `fact_inventory.csv` | 73,100 | 23 | 9,995.1 | 0 | 673 | Nulls strictly in `Inventory Coverage` (zero cleaned forecast) |
| `dim_date.csv` | 731 | 12 | 41.7 | 0 | 0 | Full calendar hierarchy + `IsFullMonth` flag |
| `dim_store.csv` | 5 | 2 | 0.1 | 0 | 0 | Static `Store ID` only (no permanent Region) |
| `dim_product.csv` | 20 | 2 | 0.4 | 0 | 0 | Static `Product ID` only (no permanent Category) |
| `stockout_risk_summary.csv` | 100 | 22 | 13.7 | 0 | 2 | Nulls strictly in `Latest Coverage Ratio` (`2024-01-01` forecast = 0) |
| `reorder_recommendations.csv` | 100 | 23 | 15.9 | 0 | 0 | All 100 unique pairs retained |
| `ml_model_metrics.csv` | 5 | 8 | 0.4 | 0 | 0 | Baselines + 3 ML models |
| `ml_test_predictions.csv` | 14,100 | 10 | 1,134.7 | 0 | 0 | Chronological test period |

**Relationship integrity check**: 0 orphan keys across `Date`, `Store ID`, `Product ID`, and `StoreProductKey`.

## 4. Streamlit Dashboard Test Results

### Server Startup & HTTP Probe
- `GET /_stcore/health` → **HTTP 200 (`ok`)**
- `GET /` → **HTTP 200**

### Automated Page Sweep (`streamlit.testing.v1.AppTest`)

| Page | Exceptions | Plotly Charts | Download Buttons | Status |
| :--- | ---: | ---: | ---: | :---: |
| 1. Project Overview | 0 | 2 | 1 | **PASS** |
| 2. Sales Analytics | 0 | 7 | 1 | **PASS** |
| 3. Inventory Monitoring | 0 | 3 | 1 | **PASS** |
| 4. Stock-Out Risk Analysis | 0 | 3 | 1 | **PASS** |
| 5. Reorder Recommendations | 0 | 2 | 1 | **PASS** |
| 6. Demand Forecasting | 0 | 3 | 1 | **PASS** |
| 7. Model Performance | 0 | 2 | 1 | **PASS** |

- Store filter (`S001`) test: **PASS** (0 exceptions)
- Interactive What-If lead-time slider (`LT = 3`) test: **PASS** (0 exceptions)
- Default Reorder total parity (`114,195.63` units at `LT=7`, `Z=1.65`): **PASS**
- Deprecated `use_container_width` replaced with `width="stretch"` across all 28 call sites.

## 5. Known Limitations & Disclosures

- **No `.pbix` file created**: Power BI Desktop is a Windows GUI application; follow `reports/powerbi_guide.md` to build the `.pbix` from `dataset/powerbi/`.
- **Currency display (`₹`)**: Raw dataset contains no explicit currency symbol; values are formatted in `₹` for Indian retail portfolio presentation without FX conversion.
- **Reorder assumptions**: `LEAD_TIME_DAYS = 7` and `SERVICE_LEVEL_Z = 1.65` are configurable project assumptions, NOT actual supplier contracts.
- **Dynamic labels**: `Category` and `Region` change across dates in this synthetic dataset.
- **ML forecasting honesty**: Leak-free next-day `Linear Regression` achieves Test `R² = -0.0001` (near naive mean baseline). Model accuracy is NOT exaggerated.

## 6. Exact Command to Launch the Dashboard

```powershell
& "C:\Users\Shiavnsh Rathi\AppData\Local\Programs\Python\Python314\python.exe" -m streamlit run dashboard/app.py
```
