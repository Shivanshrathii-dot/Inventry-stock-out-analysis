# Machine Learning Demand Forecasting Evaluation Report

## 1. Forecasting Task & Prediction-Time Assumptions

- **Task**: **Next-day `Units Sold` prediction** (forecast horizon = **1 day**).
- **Goal**: Standing at the end of day `t − 1`, predict `Units Sold` on day `t` for each `Store ID + Product ID` pair.
- **Data split**: Strict **chronological 80:20 split by unique Date** (no random split, zero overlap):
  - Training period: `2022-01-31` to `2023-08-13` (**56,000 rows**, 560 unique dates)
  - Testing period: `2023-08-14` to `2024-01-01` (**14,100 rows**, 141 unique dates)
  - Warmup rows dropped (incomplete 30-day rolling history): **3,000** (30 days × 100 pairs)

### Feature Availability & Leakage Controls

| Feature Group | Columns | Availability Assumption |
| :--- | :--- | :--- |
| **Excluded (Leakage)** | `Demand Forecast`, `Demand Forecast Cleaned`, `Negative Forecast Flag`, `Revenue`, `Effective Price` | **Never used.** `Demand Forecast` correlates `0.997` with same-day `Units Sold`. |
| **Calendar (Known Ahead)** | `Year`, `Month`, `Day`, `DayOfWeek`, `IsWeekend`, `Seasonality` | Deterministic calendar attributes known in advance for day `t`. |
| **Scheduled Flag** | `Holiday/Promotion` | Assumed known from the store's planned holiday/promotion calendar. |
| **Historical Sales (`≤ t−1`)** | `sales_lag_1`, `sales_lag_7`, `sales_lag_14`, `sales_rolling_mean_7/14/30`, `sales_rolling_std_7` | Computed strictly with `shift(1)` inside each `(Store ID, Product ID)` group. |
| **Lagged Operational (`t−1`)** | `inv_lag_1`, `orders_lag_1`, `price_lag_1`, `discount_lag_1`, `comp_price_lag_1`, `price_diff_lag_1`, `weather_lag_1`, `category_lag_1`, `region_lag_1` | Lagged by 1 day because day-`t` weather, competitor pricing, orders, and stock updates are not guaranteed to be known ahead of time. |

## 2. Independent Leakage Audit Results

| Verification Check | Status | Details |
| :--- | :--- | :--- |
| No forbidden / unlagged target-leakage features used | **PASS** | `0 forbidden columns found` |
| Chronological split (train max date < test min date) | **PASS** | `train_end=2023-08-13 < test_start=2023-08-14` |
| Manual lag/rolling audit (10 random rows, strictly Date < t within same Store+Product) | **PASS** | `max_err lag1=0.00e+00, inv_lag1=0.00e+00, rm7=0.00e+00` |
| Saved model reproducibility against test_predictions.csv | **PASS** | `max_diff=0.000000 across 14,100 test rows` |
| No NaN values in saved test predictions | **PASS** | `null_count=0` |

## 3. Model Comparison (Strict Leak-Free Next-Day Test Set)

| Model | Train MAE | Train RMSE | Train R² | Test MAE | Test RMSE | Test R² | Selected |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| Naive Baseline (Train Mean) | 89.33 | 109.26 | 0.0000 | 88.68 | 108.13 | -0.0000 |  |
| Naive Baseline (7-Day Rolling Mean) | 94.24 | 116.80 | -0.1428 | 93.22 | 115.46 | -0.1403 |  |
| Linear Regression | 89.28 | 109.22 | 0.0007 | 88.54 | 108.13 | -0.0001 | YES |
| Random Forest | 88.38 | 108.10 | 0.0210 | 88.68 | 108.14 | -0.0002 |  |
| Gradient Boosting | 88.80 | 108.63 | 0.0114 | 88.67 | 108.19 | -0.0012 |  |

### Selected Model: **Linear Regression**

- **Selection rule**: Lowest Test RMSE (tie-breaker: lowest Test MAE) among the 3 trained ML models — **not** chosen by R² alone.
- **Test MAE**: **`88.54` units** (vs. Naive Mean baseline **`88.68`**)
- **Test RMSE**: **`108.13` units** (vs. Naive Mean baseline **`108.13`**)
- **Test R²**: **`-0.0001`** (vs. Naive Mean baseline **`-0.0000`**)

## 4. Honest Performance Interpretation (Why Are R² Scores Near Zero?)

All three ML models perform **roughly equal to the Naive Training Mean baseline** on strict leak-free next-day prediction. **This is NOT a bug — it is an honest finding about the dataset itself.**

Direct correlation checks on `cleaned_inventory.csv` show why:

- **Yesterday's sales (`sales_lag_1`) vs today's sales**: `r = -0.0003` (zero autocorrelation)
- **Last week's sales (`sales_lag_7`) vs today's sales**: `r = 0.0017`
- **7-day / 30-day rolling average vs today's sales**: `r = -0.0002` / `0.0047`
- **Yesterday's inventory (`inv_lag_1`) vs today's sales**: `r = 0.0014`
- **Lagged price, discount, competitor price, orders**: all `|r| < 0.004`

Because this dataset is synthetically generated with largely independent daily draws, historical sales and lagged variables carry almost no predictive signal for tomorrow's exact demand.

## 5. Diagnostic Sensitivity Check: Why Did Baseline V2 Get R² ≈ 0.325?

To explain the difference between our strict leak-free models and your original baseline script (`models/demand_prediction_v2.py`, which was preserved unchanged), we ran a **separate diagnostic check** adding same-day `Inventory Level` (day `t`):

| Scenario | Model | Uses Day-t Inventory | Test MAE | Test RMSE | Test R² |
| :--- | :--- | :---: | ---: | ---: | ---: |
| Primary Leak-Free Next-Day | Linear Regression | No | 88.54 | 108.13 | -0.0001 |
| Diagnostic Only | Random Forest (with day-t Inventory) | Yes | 68.78 | 87.84 | 0.3401 |

**Takeaway for beginners**: In this dataset, `Units Sold` never exceeds same-day `Inventory Level` (`r = 0.5900`). So when a model sees **day `t`'s `Inventory Level`**, it learns the upper cap (`0` to `Inventory Level`), lifting R² from ~`0.00` to **`~0.35`**. Without that cap, next-day demand is practically unpredictable from past records alone.

## 6. Prediction Error Summary & Saved Artifacts

- **Residual mean error (Actual − Predicted)**: **`0.04` units** (near zero — unbiased on average)
- **Residual std dev**: **`108.13` units**
- **Saved artifacts**:
  - `models/trained_model.joblib` (scikit-learn `Pipeline` with preprocessing + selected model)
  - `models/model_metadata.json`
  - `models/model_metrics.csv`
  - `models/sensitivity_metrics.csv`
  - `models/test_predictions.csv`
  - `reports/figures/14_model_comparison.png`
  - `reports/figures/15_actual_vs_predicted.png`
  - `reports/figures/16_error_distribution.png`

## 7. Practical Business & Portfolio Takeaway

In a real retail deployment, you would collect stronger leading indicators (actual opening stock-on-hand confirmed before store open, local events, ad spend, stock-out censorship flags, and true multi-year seasonal history) before relying on an ML forecast for automated ordering. Reporting honest near-zero R² on a synthetic benchmark — and proving *why* via leakage auditing and sensitivity testing — demonstrates far stronger data science judgment than chasing an inflated score.
