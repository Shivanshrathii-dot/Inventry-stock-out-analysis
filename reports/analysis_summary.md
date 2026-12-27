# Exploratory Data Analysis (EDA) Summary

## 1. Executive Snapshot

- **Dataset analyzed**: `dataset/cleaned_inventory.csv` (**73,100 records**, `2022-01-01` to `2024-01-01`)
- **Revenue verification**: Confirmed `Revenue = round(Units Sold × round(Price × (1 - Discount/100), 2), 2)` (max rounding diff: `$0.0000`)
- **Total Net Revenue (after discounts)**: **$494,971,502.82**
- **Total Gross Revenue (before discounts)**: **$550,228,884.91** (discount value given: **$55,257,382.09**)
- **Total Units Sold**: **9,975,582**
- **Average Daily Inventory Level**: **274.47 units/record**
- **Average Cleaned Demand Forecast**: **141.53 units/record**
- **High-Risk Records (Inventory ≤ Cleaned Forecast)**: **2,588** (**3.54%** of all records)

## 2. Category Performance

| Category | Net Revenue (USD) | Units Sold | Revenue Share |
| :--- | ---: | ---: | ---: |
| Furniture | $100,230,805.63 | 2,025,017 | 20.25% |
| Groceries | $99,948,973.44 | 2,000,482 | 20.19% |
| Toys | $98,729,255.06 | 1,990,485 | 19.95% |
| Clothing | $98,676,813.57 | 1,999,166 | 19.94% |
| Electronics | $97,385,655.12 | 1,960,432 | 19.68% |

**Observation**: **Furniture** leads in net revenue (**$100,230,805.63**) and **Furniture** leads in units sold (**2,025,017**). However, all five categories are remarkably balanced — the total spread between highest and lowest category revenue is only **2.87%** of the average.

## 3. Store & Region Performance

| Store ID | Net Revenue (USD) | Units Sold | Avg Inventory |
| :--- | ---: | ---: | ---: |
| S005 | $100,503,708.46 | 2,010,176 | 276.50 |
| S003 | $100,034,422.83 | 2,022,696 | 276.87 |
| S002 | $98,950,020.48 | 1,987,715 | 273.33 |
| S004 | $98,057,069.66 | 1,979,245 | 272.30 |
| S001 | $97,426,281.39 | 1,975,750 | 273.34 |

- **Highest-revenue store**: **S005** (**$100,503,708.46**)
- **Lowest-revenue store**: **S001** (**$97,426,281.39**)
- **Highest-revenue region (transaction-level)**: **East** (**$124,792,333.07**)

| Region | Net Revenue (USD) | Units Sold |
| :--- | ---: | ---: |
| East | $124,792,333.07 | 2,511,265 |
| South | $124,567,338.37 | 2,507,799 |
| North | $123,543,660.72 | 2,484,966 |
| West | $122,068,170.66 | 2,471,552 |

> **Limitation**: In this synthetic dataset, every `Store ID` appears in multiple `Region` values across dates. Region totals represent transaction-level labels, not fixed geographic store performance.

## 4. Top 10 Products by Units Sold

| Product ID | Total Units Sold | Total Net Revenue (USD) |
| :--- | ---: | ---: |
| P0016 | 508,472 | $25,319,486.90 |
| P0020 | 507,708 | $25,502,317.16 |
| P0014 | 507,622 | $25,268,848.78 |
| P0015 | 507,283 | $24,946,887.42 |
| P0005 | 503,648 | $25,164,443.64 |
| P0009 | 502,086 | $24,829,681.38 |
| P0013 | 500,619 | $25,117,334.78 |
| P0017 | 500,510 | $24,330,064.09 |
| P0011 | 499,362 | $25,456,705.80 |
| P0007 | 499,321 | $24,782,934.09 |

**Observation**: **P0016** has the highest total unit volume (**508,472** units). Because each `Product ID` spans multiple categories over time in this dataset, products are aggregated solely by `Product ID` without assuming a single static category.

## 5. Monthly Revenue Trend

- **Full months analyzed**: 24 (`2022-01` to `2023-12`)
- **Average full-month net revenue**: **$20,597,639.93**
- **Peak full month**: **2022-03** (**$21,522,682.50**)
- **Lowest full month**: **2022-02** (**$19,061,047.25**) — note that February has only 28 days (vs. 30–31 days in other months), explaining the recurring Feb 2022 & Feb 2023 dips.
- **Partial month excluded from trend line**: `2024-01` contains only **1 day** of data (**$628,144.39**). Keeping it on the line chart would create an artificial drop.

## 6. Discount Association Analysis (Non-Causal)

| Discount | Records | Avg Units Sold | Avg Net Revenue (USD) | Total Net Revenue (USD) |
| :--- | ---: | ---: | ---: | ---: |
| 0% | 14,662 | 135.69 | $7,465.53 | $109,459,609.78 |
| 5% | 14,591 | 136.57 | $7,172.55 | $104,654,658.74 |
| 10% | 14,508 | 136.77 | $6,734.87 | $97,709,438.79 |
| 15% | 14,624 | 136.66 | $6,411.42 | $93,760,613.36 |
| 20% | 14,715 | 136.64 | $6,074.56 | $89,387,182.15 |

- Linear correlation between `Discount` and `Units Sold`: **0.0026** (near zero)
- Linear correlation between `Discount` and `Revenue`: **-0.0736** (weakly negative, as expected when price is reduced without higher unit volume)
- **Important business interpretation**: Average units sold stays nearly flat (~135–138 units) across all discount levels from 0% to 20%. This **observational association** does *not* prove causality, but it strongly signals that in this dataset, higher discounts lower per-record revenue without visibly lifting unit volume.

## 7. Seasonal, Promotion & Weather Snapshot

| Season | Total Net Revenue (USD) | Total Units Sold | Avg Units Sold | Avg Cleaned Forecast |
| :--- | ---: | ---: | ---: | ---: |
| Spring | $123,295,722.72 | 2,487,940 | 135.83 | 140.86 |
| Summer | $123,167,595.20 | 2,479,015 | 135.43 | 140.50 |
| Autumn | $124,149,428.51 | 2,506,676 | 137.78 | 142.84 |
| Winter | $124,358,756.39 | 2,501,951 | 136.83 | 141.93 |

- **Highest-revenue season**: **Winter** (**$124,358,756.39**)
- **Holiday/Promotion = 0 vs 1 avg units sold**: 136.51 vs 136.42
- **Average units sold by weather**: Sunny: 138.03, Cloudy: 136.76, Snowy: 135.91, Rainy: 135.16

## 8. Charts Saved in `reports/figures/`

1. `01_category_revenue.png` — Category-wise net revenue
2. `02_category_units_sold.png` — Category-wise total units sold
3. `03_top10_products_sales.png` — Top 10 products by units sold
4. `04_store_performance.png` — Store-level revenue and unit volume
5. `05_monthly_revenue_trend.png` — Monthly net revenue trend (full months)
6. `06_inventory_distribution.png` — Daily inventory histogram & category boxplot
7. `07_demand_vs_inventory.png` — Cleaned demand forecast vs inventory level
8. `08_discount_impact.png` — Discount association with units sold & net revenue
9. `09_region_sales.png` — Region-wise net revenue (transaction-level)
10. `10_seasonal_sales.png` — Seasonal net revenue and average demand vs sales

## 9. Key Limitations to Keep in Mind

- **Synthetic uniform distribution**: Sales, revenue, categories, stores, regions, seasons, discounts, and promotions are remarkably evenly distributed — real-world retail data typically shows sharper seasonal spikes, Pareto product concentration, and stronger price elasticity.
- **Dynamic Category & Region labels**: Same `Product ID` spans multiple categories and same `Store ID` spans multiple regions across dates.
- **Non-causal discount view**: Observed averages across discount levels show association only, not causal elasticity.
- **Partial final month**: `2024-01` has only 1 day (`2024-01-01`).
