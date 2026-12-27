# SQLite Database & Query Verification Report

## 1. Database Summary

- **Database file**: `sql/inventory.db` (**20.72 MB**)
- **Query file**: `sql/analysis_queries.sql`
- **Foreign-key integrity (`PRAGMA foreign_key_check`)**: **0 violations (PASS)**
- **Idempotent rebuild**: Safe to rerun `sql/setup_database.py` repeatedly without duplicate records.
- **Schema design note**: `category` and `region` are stored on transaction/snapshot tables (NOT on `stores` or `products`) because those values change across dates in this synthetic dataset.

### Table Row Counts

| Table | Rows Imported | Primary Key |
| :--- | ---: | :--- |
| `stores` | 5 | `(store_id)` |
| `products` | 20 | `(product_id)` |
| `inventory_records` | 73,100 | `(date, store_id, product_id)` |
| `stockout_risk_summary` | 100 | `(store_id, product_id)` |
| `reorder_recommendations` | 100 | `(store_id, product_id)` |
| `ml_model_metrics` | 5 | `(model_name)` |
| `ml_test_predictions` | 14,100 | `(date, store_id, product_id)` |

### Indexes Created

`idx_inv_category`, `idx_inv_date`, `idx_inv_risk`, `idx_inv_store_product`, `idx_pred_store_prod`, `idx_reorder_priority`

## 2. Python vs SQL Parity Check

| Metric | Pandas CSV | SQLite SQL | Status |
| :--- | ---: | ---: | :---: |
| Total Units Sold | 9,975,582 | 9,975,582 | **PASS** |
| Total Net Revenue (USD) | $494,971,502.82 | $494,971,502.82 | **PASS** |
| Total Recommended Reorder Qty | 114,195.63 | 114,195.63 | **PASS** |

## 3. Executed Business Query Outputs

### QUERY 1: Total Sales, Net Revenue, Average Inventory & Risk Summary

| total_records | start_date | end_date | total_units_sold | total_net_revenue | avg_inventory_level | high_risk_records | flagged_negative_forecasts |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 73,100 | 2022-01-01 | 2024-01-01 | 9,975,582 | 494,971,502.82 | 274.47 | 2,588 | 673 |

### QUERY 2: Category-Wise Sales and Net Revenue (Transaction-Level)

| category | record_count | total_units_sold | total_net_revenue | revenue_share_pct | avg_inventory_level |
| --- | --- | --- | --- | --- | --- |
| Furniture | 14,699 | 2,025,017 | 100,230,805.63 | 20.25 | 275.82 |
| Groceries | 14,611 | 2,000,482 | 99,948,973.44 | 20.19 | 275.76 |
| Toys | 14,643 | 1,990,485 | 98,729,255.06 | 19.95 | 273.65 |
| Clothing | 14,626 | 1,999,166 | 98,676,813.57 | 19.94 | 274.60 |
| Electronics | 14,521 | 1,960,432 | 97,385,655.12 | 19.68 | 272.51 |

### QUERY 3: Store-Wise Performance (Aggregated Across All Dates)

| store_id | record_count | total_units_sold | total_net_revenue | avg_inventory_level | high_risk_records | high_risk_pct |
| --- | --- | --- | --- | --- | --- | --- |
| S005 | 14,620 | 2,010,176 | 100,503,708.46 | 276.50 | 527 | 3.60 |
| S003 | 14,620 | 2,022,696 | 100,034,422.83 | 276.87 | 507 | 3.47 |
| S002 | 14,620 | 1,987,715 | 98,950,020.48 | 273.33 | 524 | 3.58 |
| S004 | 14,620 | 1,979,245 | 98,057,069.66 | 272.30 | 547 | 3.74 |
| S001 | 14,620 | 1,975,750 | 97,426,281.39 | 273.34 | 483 | 3.30 |

### QUERY 4: Top 10 Selling Products (Aggregated Across All Stores)

| product_id | total_units_sold | total_net_revenue | avg_effective_price | avg_inventory_level |
| --- | --- | --- | --- | --- |
| P0016 | 508,472 | 25,319,486.90 | 49.31 | 277.51 |
| P0020 | 507,708 | 25,502,317.16 | 49.99 | 276.80 |
| P0014 | 507,622 | 25,268,848.78 | 50.21 | 277.89 |
| P0015 | 507,283 | 24,946,887.42 | 49.30 | 276.41 |
| P0005 | 503,648 | 25,164,443.64 | 49.60 | 273.04 |
| P0009 | 502,086 | 24,829,681.38 | 49.52 | 275.32 |
| P0013 | 500,619 | 25,117,334.78 | 49.54 | 275.11 |
| P0017 | 500,510 | 24,330,064.09 | 49.13 | 278.32 |
| P0011 | 499,362 | 25,456,705.80 | 51.05 | 272.81 |
| P0007 | 499,321 | 24,782,934.09 | 49.34 | 274.71 |

### QUERY 5: Low-Inventory Products at Latest Snapshot (Lowest 15 Store-Product Pairs)

| snapshot_date | store_id | product_id | latest_category | inventory_level | demand_forecast_cleaned | inventory_coverage | stockout_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2024-01-01 | S002 | P0007 | Toys | 53 | 0.00 | N/A | Low Risk |
| 2024-01-01 | S004 | P0015 | Toys | 56 | 0.00 | N/A | Low Risk |
| 2024-01-01 | S005 | P0007 | Groceries | 59 | 3.95 | 14.94 | Low Risk |
| 2024-01-01 | S002 | P0009 | Electronics | 62 | 38.26 | 1.62 | Low Risk |
| 2024-01-01 | S004 | P0019 | Clothing | 65 | 43.07 | 1.51 | Low Risk |
| 2024-01-01 | S001 | P0003 | Toys | 69 | 76.85 | 0.9000 | High Risk |
| 2024-01-01 | S001 | P0016 | Electronics | 74 | 27.53 | 2.69 | Low Risk |
| 2024-01-01 | S004 | P0018 | Toys | 83 | 6.92 | 11.99 | Low Risk |
| 2024-01-01 | S004 | P0012 | Clothing | 85 | 63.69 | 1.33 | Medium Risk |
| 2024-01-01 | S005 | P0016 | Furniture | 96 | 18.46 | 5.20 | Low Risk |
| 2024-01-01 | S005 | P0003 | Furniture | 98 | 105.61 | 0.9300 | High Risk |
| 2024-01-01 | S004 | P0017 | Electronics | 100 | 20.44 | 4.89 | Low Risk |
| 2024-01-01 | S003 | P0008 | Furniture | 103 | 82.87 | 1.24 | Medium Risk |
| 2024-01-01 | S004 | P0004 | Furniture | 105 | 4.48 | 23.44 | Low Risk |
| 2024-01-01 | S003 | P0007 | Electronics | 108 | 108.96 | 0.9900 | High Risk |

### QUERY 6: Top 15 High Stock-Out Risk Store ID + Product ID Pairs (Historical Frequency)

| store_id | product_id | latest_category | high_risk_days | high_risk_pct | medium_risk_days | avg_inventory | avg_cleaned_forecast | latest_inventory | latest_risk_tier |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S003 | P0004 | Groceries | 36 | 4.92 | 235 | 269.94 | 137.62 | 415 | Low Risk |
| S004 | P0010 | Toys | 36 | 4.92 | 229 | 280.39 | 142.70 | 382 | Low Risk |
| S005 | P0013 | Electronics | 36 | 4.92 | 221 | 283.81 | 144.62 | 389 | Medium Risk |
| S002 | P0008 | Furniture | 36 | 4.92 | 211 | 268.77 | 134.10 | 218 | Low Risk |
| S005 | P0015 | Furniture | 35 | 4.79 | 263 | 277.91 | 154.85 | 408 | Medium Risk |
| S002 | P0004 | Toys | 35 | 4.79 | 229 | 272.06 | 143.68 | 133 | Low Risk |
| S002 | P0020 | Groceries | 34 | 4.65 | 227 | 276.31 | 148.90 | 284 | Medium Risk |
| S005 | P0019 | Toys | 34 | 4.65 | 219 | 277.93 | 139.80 | 374 | Medium Risk |
| S004 | P0008 | Furniture | 34 | 4.65 | 218 | 273.29 | 139.08 | 390 | Medium Risk |
| S003 | P0016 | Furniture | 33 | 4.51 | 246 | 277.99 | 146.32 | 166 | Medium Risk |
| S001 | P0011 | Electronics | 33 | 4.51 | 228 | 269.19 | 137.19 | 449 | Low Risk |
| S001 | P0001 | Toys | 31 | 4.24 | 246 | 272.82 | 143.11 | 223 | Low Risk |
| S003 | P0019 | Electronics | 31 | 4.24 | 243 | 277.97 | 148.69 | 253 | Medium Risk |
| S004 | P0006 | Toys | 31 | 4.24 | 242 | 273.60 | 146.06 | 364 | Low Risk |
| S002 | P0013 | Electronics | 31 | 4.24 | 219 | 277.55 | 139.86 | 472 | Low Risk |

### QUERY 7: Top 15 Reorder Recommendations (Assumptions: Lead Time = 7d, Z = 1.65)

| snapshot_date | store_id | product_id | latest_category | current_inventory | avg_daily_demand_30d | safety_stock | reorder_point | recommended_reorder_qty | reorder_priority | inventory_status | hist_high_risk_days |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2024-01-01 | S002 | P0007 | Toys | 53 | 170.93 | 609.73 | 1,806.24 | 1,753.24 | Critical | Below Safety Stock | 24 |
| 2024-01-01 | S005 | P0002 | Groceries | 253 | 180.03 | 586.98 | 1,847.19 | 1,594.19 | Critical | Below Safety Stock | 30 |
| 2024-01-01 | S004 | P0009 | Clothing | 115 | 163.57 | 549.00 | 1,693.99 | 1,578.99 | Critical | Below Safety Stock | 30 |
| 2024-01-01 | S002 | P0009 | Electronics | 62 | 158.80 | 511.90 | 1,623.50 | 1,561.50 | Critical | Below Safety Stock | 27 |
| 2024-01-01 | S001 | P0016 | Electronics | 74 | 154.60 | 514.87 | 1,597.07 | 1,523.07 | Critical | Below Safety Stock | 23 |
| 2024-01-01 | S004 | P0017 | Electronics | 100 | 160.57 | 495.70 | 1,619.69 | 1,519.69 | Critical | Below Safety Stock | 26 |
| 2024-01-01 | S005 | P0003 | Furniture | 98 | 153.57 | 540.84 | 1,615.83 | 1,517.83 | Critical | Below Safety Stock | 25 |
| 2024-01-01 | S002 | P0018 | Groceries | 151 | 161.57 | 536.96 | 1,667.95 | 1,516.95 | Critical | Below Safety Stock | 29 |
| 2024-01-01 | S003 | P0011 | Toys | 137 | 157.13 | 511.20 | 1,611.11 | 1,474.11 | Critical | Below Safety Stock | 20 |
| 2024-01-01 | S005 | P0020 | Groceries | 117 | 145.27 | 511.64 | 1,528.53 | 1,411.53 | Critical | Below Safety Stock | 19 |
| 2024-01-01 | S001 | P0003 | Toys | 69 | 139.13 | 499.76 | 1,473.67 | 1,404.67 | Critical | Below Safety Stock | 29 |
| 2024-01-01 | S002 | P0016 | Toys | 258 | 163.60 | 499.54 | 1,644.74 | 1,386.74 | Critical | Below Safety Stock | 20 |
| 2024-01-01 | S003 | P0014 | Electronics | 230 | 155.60 | 523.38 | 1,612.58 | 1,382.58 | Critical | Below Safety Stock | 26 |
| 2024-01-01 | S001 | P0007 | Clothing | 256 | 163.17 | 487.06 | 1,629.25 | 1,373.25 | Critical | Below Safety Stock | 21 |
| 2024-01-01 | S005 | P0016 | Furniture | 96 | 146.83 | 438.82 | 1,466.63 | 1,370.63 | Critical | Below Safety Stock | 26 |

### QUERY 8: ML Demand Forecasting Model Performance Comparison

| model_name | test_mae | test_rmse | test_r2 | selected_model |
| --- | --- | --- | --- | --- |
| Naive Baseline (Train Mean) | 88.68 | 108.13 | 0.00 |  |
| Linear Regression | 88.54 | 108.13 | -0.0001 | YES |
| Random Forest | 88.68 | 108.14 | -0.0002 |  |
| Gradient Boosting | 88.67 | 108.19 | -0.0012 |  |
| Naive Baseline (7-Day Rolling Mean) | 93.22 | 115.46 | -0.1403 |  |
