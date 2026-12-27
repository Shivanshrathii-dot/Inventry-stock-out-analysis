# Stock-Out Risk Analysis Report

## 1. Methodology & Safeguards

- **Input**: `dataset/cleaned_inventory.csv` (**73,100** daily records across **100** unique `Store ID + Product ID` pairs)
- **Forecast column used**: `Demand Forecast Cleaned` (non-negative, original column preserved untouched)
- **Inventory Coverage formula**: `Inventory Level / Demand Forecast Cleaned` (rounded to 2 decimals; set to **`NaN`** when cleaned forecast = `0` — **never negative**)
- **Risk classification rules** (historical record-level):
  - **High Risk**: `Inventory Level <= Demand Forecast Cleaned`
  - **Medium Risk**: `Demand Forecast Cleaned < Inventory Level <= 1.5 × Demand Forecast Cleaned`
  - **Low Risk**: `Inventory Level > 1.5 × Demand Forecast Cleaned`
- **Verification checks**:
  - Negative `Inventory Coverage` values: **0** (fixed from 673 in the old script)
  - Infinite `Inventory Coverage` values: **0**
  - Zero cleaned forecast records safely mapped to `NaN`: **673** (total `NaN` coverage rows: **673**)
  - Valid coverage ratio range: **`0.73`** to **`22300.00`**

> **Important Distinction**: `Stock-Out Risk` measures **historical risk frequency** across the 731-day dataset. It is intentionally kept separate from `Reorder Priority` (in Phase 3B), which evaluates the **latest snapshot inventory** relative to the calculated Reorder Point.

## 2. Overall Record-Level Risk Summary (73,100 records)

| Risk Tier | Record Count | Share (%) |
| :--- | ---: | ---: |
| High Risk | 2,588 | 3.54% |
| Medium Risk | 23,427 | 32.05% |
| Low Risk | 47,085 | 64.41% |

### Latest Snapshot (2024-01-01) — 100 Unique Store-Product Pairs

- **High Risk**: **5** pairs | **Medium Risk**: **31** pairs | **Low Risk**: **64** pairs

## 3. Risk Breakdown by Store ID

| Store ID | High Risk | Medium Risk | Low Risk | Total Records | High Risk % |
| :--- | ---: | ---: | ---: | ---: | ---: |
| S004 | 547 | 4,685 | 9,388 | 14,620 | 3.74% |
| S005 | 527 | 4,651 | 9,442 | 14,620 | 3.60% |
| S002 | 524 | 4,617 | 9,479 | 14,620 | 3.58% |
| S003 | 507 | 4,738 | 9,375 | 14,620 | 3.47% |
| S001 | 483 | 4,736 | 9,401 | 14,620 | 3.30% |

## 4. Risk Breakdown by Category (Transaction-Level)

| Category | High Risk | Medium Risk | Low Risk | Total Records | High Risk % |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Groceries | 536 | 4,702 | 9,373 | 14,611 | 3.67% |
| Furniture | 526 | 4,742 | 9,431 | 14,699 | 3.58% |
| Electronics | 508 | 4,617 | 9,396 | 14,521 | 3.50% |
| Clothing | 510 | 4,676 | 9,440 | 14,626 | 3.49% |
| Toys | 508 | 4,690 | 9,445 | 14,643 | 3.47% |

> **Note**: `Category` and `Region` change across dates in this synthetic dataset. Product-level risk below aggregates across all 5 stores; the store-product table is the true SKU-location level.

## 5. Top 15 Highest-Risk `Store ID + Product ID` Pairs (Historical Frequency)

| Store ID | Product ID | High Risk Days | High Risk % | Medium Risk Days | Avg Inventory | Avg Forecast | Latest Tier |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| S003 | P0004 | 36 | 4.92% | 235 | 269.94 | 137.62 | Low Risk |
| S004 | P0010 | 36 | 4.92% | 229 | 280.39 | 142.70 | Low Risk |
| S005 | P0013 | 36 | 4.92% | 221 | 283.81 | 144.62 | Medium Risk |
| S002 | P0008 | 36 | 4.92% | 211 | 268.77 | 134.10 | Low Risk |
| S005 | P0015 | 35 | 4.79% | 263 | 277.91 | 154.85 | Medium Risk |
| S002 | P0004 | 35 | 4.79% | 229 | 272.06 | 143.68 | Low Risk |
| S002 | P0020 | 34 | 4.65% | 227 | 276.31 | 148.90 | Medium Risk |
| S005 | P0019 | 34 | 4.65% | 219 | 277.93 | 139.80 | Medium Risk |
| S004 | P0008 | 34 | 4.65% | 218 | 273.29 | 139.08 | Medium Risk |
| S003 | P0016 | 33 | 4.51% | 246 | 277.99 | 146.32 | Medium Risk |
| S001 | P0011 | 33 | 4.51% | 228 | 269.19 | 137.19 | Low Risk |
| S001 | P0001 | 31 | 4.24% | 246 | 272.82 | 143.11 | Low Risk |
| S003 | P0019 | 31 | 4.24% | 243 | 277.97 | 148.69 | Medium Risk |
| S004 | P0006 | 31 | 4.24% | 242 | 273.60 | 146.06 | Low Risk |
| S002 | P0013 | 31 | 4.24% | 219 | 277.55 | 139.86 | Low Risk |

## 6. Top 10 Products by High-Risk Records (Aggregated Across All 5 Stores)

| Product ID | High Risk Records | Total Records (5 Stores) | High Risk % |
| :--- | ---: | ---: | ---: |
| P0004 | 149 | 3,655 | 4.08% |
| P0019 | 146 | 3,655 | 3.99% |
| P0013 | 143 | 3,655 | 3.91% |
| P0010 | 141 | 3,655 | 3.86% |
| P0009 | 140 | 3,655 | 3.83% |
| P0008 | 138 | 3,655 | 3.78% |
| P0020 | 130 | 3,655 | 3.56% |
| P0003 | 129 | 3,655 | 3.53% |
| P0002 | 128 | 3,655 | 3.50% |
| P0011 | 127 | 3,655 | 3.47% |

## 7. Outputs Generated

- `dataset/stockout_risk_results.csv` (73,100 rows)
- `dataset/stockout_high_risk_summary.csv` (100 unique `Store ID + Product ID` pairs)
- `reports/figures/11_stockout_risk_distribution.png`
- `reports/figures/12_stockout_risk_heatmap.png`
