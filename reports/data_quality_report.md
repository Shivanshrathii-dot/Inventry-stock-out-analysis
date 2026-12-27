# Data Quality Report

## 1. Overview

- **Raw file**: `dataset/retail_store_inventory.csv`
- **Cleaned file**: `dataset/cleaned_inventory.csv`
- **Raw shape**: 73,100 rows × 15 columns
- **Cleaned shape**: 73,100 rows × 19 columns
- **Records deleted**: **0** (all 73,100 records are preserved; issues are flagged rather than silently dropped)
- **Schema check**: All 15 expected columns are present

## 2. Data Types & Missing Values

| Column | Raw Dtype | Cleaned Dtype | Missing Count | Unique Values |
| :--- | :--- | :--- | ---: | ---: |
| Date | `str` | `datetime64[ns] (stored as YYYY-MM-DD in CSV)` | 0 | 731 |
| Store ID | `str` | `str` | 0 | 5 |
| Product ID | `str` | `str` | 0 | 20 |
| Category | `str` | `str` | 0 | 5 |
| Region | `str` | `str` | 0 | 4 |
| Inventory Level | `int64` | `int64` | 0 | 451 |
| Units Sold | `int64` | `int64` | 0 | 498 |
| Units Ordered | `int64` | `int64` | 0 | 181 |
| Demand Forecast | `float64` | `float64` | 0 | 31,608 |
| Price | `float64` | `float64` | 0 | 8,999 |
| Discount | `int64` | `int64` | 0 | 5 |
| Weather Condition | `str` | `str` | 0 | 4 |
| Holiday/Promotion | `int64` | `int64` | 0 | 2 |
| Competitor Pricing | `float64` | `float64` | 0 | 9,751 |
| Seasonality | `str` | `str` | 0 | 4 |

**Finding**: No missing values were found in any column.

## 3. Duplicate Record Check

- **Exact duplicate rows**: 0
- **Duplicate `(Date, Store ID, Product ID)` keys**: 0

Every date × store × product combination appears exactly once.

## 4. Date Consistency Check

- **Invalid / unparseable dates**: 0
- **Date range**: `2022-01-01` to `2024-01-01`
- **Unique dates**: 731
- **Missing calendar days**: 0
- **Records per day**: min = 100, max = 100 (expected: 5 stores × 20 products = 100)
- **Chronological sort**: Verified ascending by `(Date, Store ID, Product ID)` in cleaned file

## 5. Invalid, Negative & Zero Value Check

| Column | Min | Max | Negative Count | Zero Count | Notes |
| :--- | ---: | ---: | ---: | ---: | :--- |
| Inventory Level | 50.0 | 500.0 | 0 | 0 | All positive (50–500) |
| Units Sold | 0.0 | 499.0 | 0 | 360 | Zero means no units sold that day (valid) |
| Units Ordered | 20.0 | 200.0 | 0 | 0 | All positive (20–200) |
| Demand Forecast | -9.99 | 518.55 | 673 | 0 | 673 negative values preserved + flagged |
| Price | 10.0 | 100.0 | 0 | 0 | All positive |
| Discount | 0.0 | 20.0 | 0 | 14,662 | Percentage discount (0, 5, 10, 15, 20) |
| Holiday/Promotion | 0.0 | 1.0 | 0 | 36,747 | Binary flag (0 = No, 1 = Yes) |
| Competitor Pricing | 5.03 | 104.94 | 0 | 0 | All positive |

## 6. Treatment of Negative `Demand Forecast` Values

- **Count of negative values**: **673** (0.92% of records)
- **Range of negative values**: `-9.99` to `-0.01`
- **Why they occur**: `Demand Forecast` closely tracks actual `Units Sold` (Pearson correlation = **0.996853**), with `Demand Forecast - Units Sold` ranging from **-10.00** to **20.00** (mean = **5.03**). When actual sales are very small (typically 0–10 units), negative noise pushes the forecast below zero.
- **How we handled them (non-destructive)**:
  1. Original **`Demand Forecast`** column is preserved **exactly as-is** (never modified or deleted).
  2. Added **`Negative Forecast Flag`** (`1` if original `Demand Forecast < 0`, else `0`).
  3. Added **`Demand Forecast Cleaned`** = `max(Demand Forecast, 0.0)`, rounded to 2 decimal places, for safe downstream coverage ratios and reorder math.
  4. **ML Leakage Warning**: Because `Demand Forecast` has a 0.997 correlation with same-day `Units Sold`, it **must NOT** be used as an input feature when training demand forecasting models.

Sample negative `Demand Forecast` records:

| Date | Store ID | Product ID | Inventory Level | Units Sold | Demand Forecast | Demand Forecast Cleaned | Negative Forecast Flag |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| 2022-01-01 | S004 | P0004 | 437 | 0 | -2.40 | 0.00 | 1 |
| 2022-01-02 | S003 | P0002 | 175 | 2 | -3.40 | 0.00 | 1 |
| 2022-01-03 | S004 | P0019 | 140 | 1 | -3.91 | 0.00 | 1 |
| 2022-01-06 | S001 | P0012 | 59 | 1 | -8.37 | 0.00 | 1 |
| 2022-01-08 | S002 | P0011 | 64 | 7 | -2.99 | 0.00 | 1 |

## 7. Outlier Detection (IQR Method)

Using the standard Tukey fence rule (`Q1 - 1.5 × IQR`, `Q3 + 1.5 × IQR`). **No rows were removed** because observed extremes represent valid high-demand or retail pricing variation.

| Column | Min | Q1 | Median | Q3 | Max | Lower Fence | Upper Fence | Outliers | % of Data |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Inventory Level | 50.0 | 162.0 | 273.0 | 387.0 | 500.0 | -175.5 | 724.5 | 0 | 0.00% |
| Units Sold | 0.0 | 49.0 | 107.0 | 203.0 | 499.0 | -182.0 | 434.0 | 715 | 0.98% |
| Units Ordered | 20.0 | 65.0 | 110.0 | 155.0 | 200.0 | -70.0 | 290.0 | 0 | 0.00% |
| Demand Forecast | -9.99 | 53.67 | 113.02 | 208.05 | 518.55 | -177.9 | 439.63 | 732 | 1.00% |
| Price | 10.0 | 32.65 | 55.05 | 77.86 | 100.0 | -35.16 | 145.68 | 0 | 0.00% |
| Discount | 0.0 | 5.0 | 10.0 | 15.0 | 20.0 | -10.0 | 30.0 | 0 | 0.00% |
| Competitor Pricing | 5.03 | 32.68 | 55.01 | 77.82 | 104.94 | -35.03 | 145.53 | 0 | 0.00% |

## 8. Business Logic & Synthetic Data Consistency Checks

- **Records where `Units Sold > Inventory Level`**: 0 (consistent — sales never exceed available stock)
- **Records where `Price <= 0` or `Competitor Pricing <= 0`**: 0
- **Unique `Store ID`s**: 5 (`S001`–`S005`)
- **Unique `Product ID`s**: 20 (`P0001`–`P0020`)
- **Unique `(Store ID, Product ID)` pairs**: 100 (every store stocks all 20 products)
- **Allowed `Discount` values (%)**: [0, 5, 10, 15, 20]
- **Allowed `Holiday/Promotion` values**: [0, 1]
- **Allowed `Category` values**: ['Clothing', 'Electronics', 'Furniture', 'Groceries', 'Toys']
- **Allowed `Region` values**: ['East', 'North', 'South', 'West']
- **Allowed `Weather Condition` values**: ['Cloudy', 'Rainy', 'Snowy', 'Sunny']
- **Allowed `Seasonality` values**: ['Autumn', 'Spring', 'Summer', 'Winter']

> **Important Synthetic Dataset Limitation**:
> - **`Category` varies over time for the same `(Store ID, Product ID)`**: 100 / 100 store-product pairs appear under multiple categories (and 20 / 20 `Product ID`s span multiple categories).
> - **`Region` varies over time for the same `Store ID`**: 5 / 5 stores appear in multiple regions.
> - **Analytical implication**: Category-level and region-level aggregations are accurate across transaction records, but a single `Product ID` should not be assumed to belong permanently to one `Category`, nor a `Store ID` to one `Region`. Reorder and risk tables therefore report the **most recent observed** `Category` and `Region` for each `(Store ID, Product ID)` snapshot.

## 9. New Columns Added in `dataset/cleaned_inventory.csv`

| Column | Formula / Rule | Purpose |
| :--- | :--- | :--- |
| `Negative Forecast Flag` | `1` if `Demand Forecast < 0`, else `0` | Flags invalid negative forecasts transparently |
| `Demand Forecast Cleaned` | `max(Demand Forecast, 0.0)` (2 decimals) | Safe non-negative demand for ratios & reorder formulas |
| `Effective Price` | `Price × (1 - Discount / 100)` (2 decimals) | Actual unit selling price after discount |
| `Revenue` | `Units Sold × Effective Price` (2 decimals) | Net transaction revenue (consistent across EDA, SQL, BI) |
