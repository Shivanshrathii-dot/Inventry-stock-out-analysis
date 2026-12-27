# Reorder Recommendation Report

> **Assumption Disclosure (Important)**: Supplier lead times and service-level SLAs are **NOT** present in the raw dataset. This engine uses configurable project assumptions: **`LEAD_TIME_DAYS = 7`** and **`SERVICE_LEVEL_Z = 1.65`** (~95% cycle service level). Do **not** interpret these as actual supplier contracts or lead times.

## 1. Calculation Methodology

- **Snapshot date**: `2024-01-01` (all **100** unique `Store ID + Product ID` pairs included, including zero-reorder pairs)
- **Historical velocity window**: `2023-12-02` to `2023-12-31` (**30 calendar days strictly before snapshot date** — zero future leakage)
- **Formulas** (all quantities rounded to 2 decimal places):
  - `Safety Stock = 1.65 × Daily Sales Std (30d) × sqrt(7)`
  - `Reorder Point = (Avg Daily Demand (30d) × 7) + Safety Stock`
  - `Recommended Reorder Quantity = max(Reorder Point - Current Inventory, 0)`
  - `Inventory Coverage (Days) = Current Inventory / Avg Daily Demand (30d)` (`NaN` if avg demand = 0)
- **Why `Stock-Out Risk` and `Reorder Priority` are kept separate**:
  - **`Historical Risk Tier` / `Hist High Risk Days`**: Past frequency of daily shortages over 2022–2024.
  - **`Reorder Priority`**: Current action urgency comparing `Current Inventory` against `Safety Stock` and `Reorder Point`.

## 2. Portfolio Summary (100 Store-Product Pairs)

- **Total pairs evaluated**: **100** (0 duplicates)
- **Pairs requiring reorder (`Qty > 0`)**: **100**
- **Pairs with zero reorder needed (`Qty = 0`)**: **0** (retained in CSV)
- **Total recommended reorder units**: **114,195.63**
- **Average safety stock**: **457.58 units**
- **Average reorder point**: **1,406.72 units**

| Reorder Priority | Rule | Pairs | Total Reorder Units |
| :--- | :--- | ---: | ---: |
| Critical | Inventory ≤ Safety Stock | 92 | 107,542.48 |
| Urgent | Safety Stock < Inventory ≤ Reorder Point | 8 | 6,653.15 |
| Moderate | Reorder Point < Inventory ≤ 1.25 × Reorder Point | 0 | 0.00 |
| Normal | Inventory > 1.25 × Reorder Point | 0 | 0.00 |

## 3. Store-Level Reorder Summary

| Store ID | Total Pairs | Pairs Needing Reorder | Total Reorder Qty | Avg Coverage (Days) |
| :--- | ---: | ---: | ---: | ---: |
| S001 | 20 | 20 | 22,882.82 | 1.90 |
| S002 | 20 | 20 | 23,473.80 | 2.06 |
| S003 | 20 | 20 | 22,212.36 | 2.10 |
| S004 | 20 | 20 | 22,541.70 | 1.72 |
| S005 | 20 | 20 | 23,084.95 | 2.13 |

## 4. Top 15 Highest-Priority Reorder Recommendations

| Store ID | Product ID | Inv | Avg 30d | Std 30d | Safety Stock | Reorder Pt | Reorder Qty | Priority | Coverage (d) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- | ---: |
| S002 | P0007 | 53 | 170.93 | 139.67 | 609.73 | 1806.24 | 1753.24 | Critical | 0.31 |
| S005 | P0002 | 253 | 180.03 | 134.46 | 586.98 | 1847.19 | 1594.19 | Critical | 1.41 |
| S004 | P0009 | 115 | 163.57 | 125.76 | 549.00 | 1693.99 | 1578.99 | Critical | 0.70 |
| S002 | P0009 | 62 | 158.80 | 117.26 | 511.90 | 1623.50 | 1561.50 | Critical | 0.39 |
| S001 | P0016 | 74 | 154.60 | 117.94 | 514.87 | 1597.07 | 1523.07 | Critical | 0.48 |
| S004 | P0017 | 100 | 160.57 | 113.55 | 495.70 | 1619.69 | 1519.69 | Critical | 0.62 |
| S005 | P0003 | 98 | 153.57 | 123.89 | 540.84 | 1615.83 | 1517.83 | Critical | 0.64 |
| S002 | P0018 | 151 | 161.57 | 123.00 | 536.96 | 1667.95 | 1516.95 | Critical | 0.93 |
| S003 | P0011 | 137 | 157.13 | 117.10 | 511.20 | 1611.11 | 1474.11 | Critical | 0.87 |
| S005 | P0020 | 117 | 145.27 | 117.20 | 511.64 | 1528.53 | 1411.53 | Critical | 0.81 |
| S001 | P0003 | 69 | 139.13 | 114.48 | 499.76 | 1473.67 | 1404.67 | Critical | 0.50 |
| S002 | P0016 | 258 | 163.60 | 114.43 | 499.54 | 1644.74 | 1386.74 | Critical | 1.58 |
| S003 | P0014 | 230 | 155.60 | 119.89 | 523.38 | 1612.58 | 1382.58 | Critical | 1.48 |
| S001 | P0007 | 256 | 163.17 | 111.57 | 487.06 | 1629.25 | 1373.25 | Critical | 1.57 |
| S005 | P0016 | 96 | 146.83 | 100.52 | 438.82 | 1466.63 | 1370.63 | Critical | 0.65 |

## 5. Outputs Generated

- `dataset/reorder_recommendations.csv` (all 100 unique `Store ID + Product ID` pairs)
- `reports/figures/13_reorder_recommendations.png`

> **Business Note**: With a 7-day assumed lead time and 95% service level, average Reorder Points are much higher than a single day's forecast (mean **> 1,000 units** vs daily inventory capped at **500 units** in this synthetic dataset). In a real retail operation, you would either source faster local replenishment (shorter lead time) or raise maximum shelf/warehouse capacity to avoid recurring stock-outs.
