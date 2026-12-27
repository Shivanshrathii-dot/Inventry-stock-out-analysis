# Power BI Implementation Guide

> **Transparency Note**: This project prepares clean, star-schema-ready CSV exports inside `dataset/powerbi/` along with exact relationships, DAX measures, and page layouts. **No `.pbix` file has been created automatically** because Power BI Desktop is a Windows GUI application. Follow the beginner-friendly steps below to build the `.pbix` dashboard in ~15–20 minutes.

---

## 1. Files Prepared in `dataset/powerbi/`

| File | Rows | Primary Key | Purpose |
| :--- | ---: | :--- | :--- |
| `fact_inventory.csv` | 73,100 | `(Date, Store ID, Product ID)` | Core daily transactions, cleaned forecast, revenue, risk tier |
| `dim_date.csv` | 731 | `Date` | Calendar hierarchy (`Year`, `Quarter`, `Month`, `YearMonth`, `IsFullMonth`) |
| `dim_store.csv` | 5 | `Store ID` | Static store dimension (NO permanent Region — varies over time) |
| `dim_product.csv` | 20 | `Product ID` | Static product dimension (NO permanent Category — varies over time) |
| `stockout_risk_summary.csv` | 100 | `StoreProductKey` | Historical stock-out risk frequency per store-product pair |
| `reorder_recommendations.csv` | 100 | `StoreProductKey` | Latest-snapshot reorder quantities, safety stock, reorder point |
| `ml_model_metrics.csv` | 5 | `Model` | Leak-free next-day ML model comparison |
| `ml_test_predictions.csv` | 14,100 | `(Date, Store ID, Product ID)` | Selected model test predictions vs actual sales |

> **Missing values note**: The only `NULL`/blank values across all 8 exports are in `fact_inventory.csv` (`Inventory Coverage`: `673` rows where `Demand Forecast Cleaned = 0`) and `stockout_risk_summary.csv` (`Latest Coverage Ratio`: `2` rows where `2024-01-01` forecast was `0`). They are kept blank intentionally so coverage ratios are never negative or infinite.

---

## 2. Step-by-Step Data Import Instructions

1. Open **Power BI Desktop**.
2. Click **Get Data → Text/CSV**.
3. Navigate to `dataset/powerbi/` inside your project folder.
4. Import each of the **8 CSV files** one by one (`Load` — or `Transform Data` to verify data types):
   - Set `Date` columns to **Date** type.
   - Set `Inventory Level`, `Units Sold`, `Units Ordered`, `Discount`, `Holiday/Promotion`, `Negative Forecast Flag`, `High Risk Days` to **Whole Number**.
   - Set `Price`, `Effective Price`, `Revenue`, `Demand Forecast`, `Demand Forecast Cleaned`, `Inventory Coverage`, `Safety Stock`, `Reorder Point`, `Recommended Reorder Quantity`, `Test_MAE`, `Test_RMSE`, `Test_R2` to **Decimal Number**.
5. On `dim_date`, click **Table tools → Mark as date table** and pick `Date`.

---

## 3. Data Model Relationships (Model View)

Create these **One-to-Many (`1:*`)** relationships (single cross-filter direction):

| From (One Side) | To (Many Side) | Join Key |
| :--- | :--- | :--- |
| `dim_date[Date]` | `fact_inventory[Date]` | `Date` |
| `dim_date[Date]` | `ml_test_predictions[Date]` | `Date` |
| `dim_store[Store ID]` | `fact_inventory[Store ID]` | `Store ID` |
| `dim_product[Product ID]` | `fact_inventory[Product ID]` | `Product ID` |
| `dim_store[Store ID]` | `reorder_recommendations[Store ID]` | `Store ID` |
| `dim_product[Product ID]` | `reorder_recommendations[Product ID]` | `Product ID` |
| `dim_store[Store ID]` | `stockout_risk_summary[Store ID]` | `Store ID` |
| `dim_product[Product ID]` | `stockout_risk_summary[Product ID]` | `Product ID` |
| `dim_store[Store ID]` | `ml_test_predictions[Store ID]` | `Store ID` |
| `dim_product[Product ID]` | `ml_test_predictions[Product ID]` | `Product ID` |

*(Optional: link `stockout_risk_summary[StoreProductKey]` 1:1 with `reorder_recommendations[StoreProductKey]` for combined SKU-level tooltips.)*

---

## 4. Recommended DAX Measures

Create a blank table called `_Measures` (**Home → Enter Data**) and add:

```dax
Total Revenue = SUM(fact_inventory[Revenue])

Total Units Sold = SUM(fact_inventory[Units Sold])

Avg Inventory = AVERAGE(fact_inventory[Inventory Level])

Total Unique Products = DISTINCTCOUNT(dim_product[Product ID])

High Risk Records =
CALCULATE(
    COUNTROWS(fact_inventory),
    fact_inventory[Stock-Out Risk] = "High Risk"
)

High Risk Rate % =
DIVIDE([High Risk Records], COUNTROWS(fact_inventory), 0)

Total Reorder Units = SUM(reorder_recommendations[Recommended Reorder Quantity])

Critical Reorder Pairs =
CALCULATE(
    COUNTROWS(reorder_recommendations),
    reorder_recommendations[Reorder Priority] = "Critical"
)

Urgent Reorder Pairs =
CALCULATE(
    COUNTROWS(reorder_recommendations),
    reorder_recommendations[Reorder Priority] = "Urgent"
)

Model MAE = AVERAGE(ml_test_predictions[Absolute Error])
```

Format currency measures as `₹#,##0.00` (note: raw CSV has no explicit currency column; displayed in `₹` for Indian retail portfolio presentation), percentages as `0.00%`, and unit counts as `#,##0`.

---

## 5. Slicers (Place on Left Panel or Top Bar of Pages 1–3)

- `dim_date[Date]` (Between slider)
- `dim_store[Store ID]` (Dropdown / Tile)
- `dim_product[Product ID]` (Dropdown)
- `fact_inventory[Category]` (Dropdown — *note: transaction-level*)
- `fact_inventory[Region]` (Dropdown — *note: transaction-level*)

---

## 6. Four Dashboard Pages

### Page 1: Executive Overview
- **KPI Cards**: `[Total Revenue]`, `[Total Units Sold]`, `[Total Unique Products]`, `[Avg Inventory]`, `[High Risk Records]`
- **Visuals**:
  - Line chart: `dim_date[YearMonth]` vs `[Total Revenue]` *(filter `dim_date[IsFullMonth] = 1` to exclude 1-day `2024-01`)*
  - Clustered bar chart: `fact_inventory[Category]` vs `[Total Revenue]`
  - Clustered bar chart: `fact_inventory[Region]` vs `[Total Revenue]` *(add subtitle: transaction-level region)*
  - Column chart: `dim_store[Store ID]` vs `[Total Revenue]` & `[Total Units Sold]`

### Page 2: Inventory Monitoring
- **Visuals**:
  - Bar chart: `fact_inventory[Category]` vs `[Avg Inventory]`
  - Bar chart: `dim_store[Store ID]` vs `[Avg Inventory]`
  - Scatter plot: `Demand Forecast Cleaned` (X) vs `Inventory Level` (Y), legend `Stock-Out Risk`
  - Donut / Bar chart: `fact_inventory[Stock-Out Risk]` record counts
  - Matrix / Table: Top high-risk `Store ID + Product ID` pairs from `stockout_risk_summary`

### Page 3: Reorder Management
- **Disclosure text box**: *"Assumptions (NOT actual supplier data): Lead Time = 7 days, Service Level Z = 1.65 (~95%)."*
- **KPI Cards**: `[Total Reorder Units]`, `[Critical Reorder Pairs]`, `[Urgent Reorder Pairs]`
- **Visuals**:
  - Bar chart: `dim_store[Store ID]` vs `[Total Reorder Units]`
  - Bar chart: `StoreProductKey` vs `Recommended Reorder Quantity` (Top 15)
  - Conditional-formatted table: `Store ID`, `Product ID`, `Current Inventory`, `Safety Stock`, `Reorder Point`, `Recommended Reorder Quantity`, `Reorder Priority`, `Hist High Risk Days`

### Page 4: Demand Forecasting
- **Disclosure text box**: *"Honest Result: Leak-free next-day Linear Regression achieves Test R² ≈ -0.0001 (near naive mean). Adding same-day Inventory Level explains why baseline V2 got R² ≈ 0.325."*
- **Visuals**:
  - Line chart: `ml_test_predictions[Date]` vs Sum of `Actual Units Sold` & Sum of `Predicted Units Sold`
  - Clustered bar chart: `ml_model_metrics[Model]` vs `Test_MAE` & `Test_RMSE`
  - Table: All rows of `ml_model_metrics` showing `Train/Test MAE, RMSE, R², Selected`
  - Line chart with `StoreProductKey` slicer: Single SKU-location actual vs predicted trend
