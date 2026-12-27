# Power BI Dashboard Build Package (HCL Requirements)

> **Status Disclosure**: Power BI Desktop (`PBIDesktop.exe`) was **not found** in the standard installation paths on this machine (`C:\Program Files\...`, `C:\Program Files (x86)\...`, or `WindowsApps\PBIDesktopStore.exe`), and the Windows Store package listing (`Get-AppxPackage`) was restricted by permissions. Because no supported `.pbix` compiler exists without Power BI Desktop, **no `.pbix` file has been generated automatically** (and no fake file was created).

Everything needed to assemble the exact 4-page light-themed `.pbix` workbook in ~15 minutes is ready below:
- **8 verified source CSVs**: `dataset/powerbi/` (0 PK duplicates, 0 orphan keys)
- **Light theme file**: `powerbi/powerbi_theme.json`
- **Complete DAX library**: `powerbi/dax_measures.dax`

---

## 1. Setup Steps in Power BI Desktop

1. **Import Data**: **Home → Get Data → Text/CSV** → load all 8 files from `dataset/powerbi/`.
2. **Apply Light Theme**: **View → Themes → Browse for themes** → select `powerbi/powerbi_theme.json`.
3. **Mark Date Table**: Select `dim_date` → **Table tools → Mark as date table** → `Date`.
4. **Create Relationships** (Model View, `1:*`, single direction):
   - `dim_date[Date]` → `fact_inventory[Date]` and `ml_test_predictions[Date]`
   - `dim_store[Store ID]` → `fact_inventory`, `stockout_risk_summary`, `reorder_recommendations`, `ml_test_predictions`
   - `dim_product[Product ID]` → `fact_inventory`, `stockout_risk_summary`, `reorder_recommendations`, `ml_test_predictions`
   - Optional `1:1`: `stockout_risk_summary[StoreProductKey]` ↔ `reorder_recommendations[StoreProductKey]`
5. **Add DAX Measures**: **Home → Enter Data** → name table `_Measures` → paste measures from `powerbi/dax_measures.dax` (format INR measures as `₹#,##0.00`).
6. **Add Slicers** (top bar or left panel on Pages 1–3): `dim_date[Date]`, `dim_store[Store ID]`, `dim_product[Product ID]`.

---

## 2. Exact 4-Page Visual Specification & Verification Totals

### Page 1: Executive Overview
- **KPI Cards**: `[Total Units Sold]` (`9,975,582`), `[Total Revenue]` (`₹494,971,502.82`), `[Total Inventory]` (`20,063,748` cumulative / or `[Latest Snapshot Inventory]` = `26,476`), `[High-Risk Records]` (`2,588`)
- **Donut / Bar Chart**: Stock-Out Risk Distribution (`fact_inventory[Stock-Out Risk]` vs `[Total Records]`)
- **Line Chart**: Monthly Revenue Trend (`dim_date[YearMonth]` vs `[Total Revenue]`, **filter `dim_date[IsFullMonth] = 1`** to exclude 1-day `2024-01`)
- **Clustered Column Chart**: Store Performance (`dim_store[Store ID]` vs `[Total Revenue]` and `[Total Units Sold]`)

### Page 2: Inventory Monitoring
- **Bar Chart**: Inventory by Store (`dim_store[Store ID]` vs `[Avg Inventory]`)
- **Bar Chart**: Inventory by Product (`dim_product[Product ID]` vs `[Avg Inventory]`, sorted descending)
- **Scatter Chart**: Inventory vs Demand (`fact_inventory[Demand Forecast Cleaned]` vs `fact_inventory[Inventory Level]`, legend `Stock-Out Risk`, disable summarization or plot sample/SKU aggregate)
- **Card / Bar Chart**: Inventory Coverage (`[Avg Inventory Coverage]`; zero-forecast rows stay blank safely)
- **Table**: Low Inventory Products (`Date = 2024-01-01` filter; `Store ID`, `Product ID`, `Category`, `Inventory Level`, `Demand Forecast Cleaned`, `Inventory Coverage`, `Stock-Out Risk`, sorted ascending by `Inventory Level`)

### Page 3: Reorder Management
- **Disclosure Box**: *"Assumptions (NOT actual supplier data): LEAD_TIME_DAYS = 7, SERVICE_LEVEL_Z = 1.65 (~95% cycle service level)."*
- **KPI Cards**: `[Total Reorder Quantity]` (`114,195.63`), `[Total Safety Stock]` (`45,757.65`), `[Total Reorder Point]` (`140,671.63`), `[Critical Priority Pairs]` (`92`), `[Urgent Priority Pairs]` (`8`)
- **Bar Chart**: Store-wise Reorder Quantity (`dim_store[Store ID]` vs `[Total Reorder Quantity]`)
- **Horizontal Bar Chart**: Product-wise Reorder Recommendations (`reorder_recommendations[StoreProductKey]` vs `Recommended Reorder Quantity`, Top 15)
- **Column Chart**: Priority Distribution (`reorder_recommendations[Reorder Priority]` vs Count of `StoreProductKey`)
- **Detail Table**: All 100 pairs (`Store ID`, `Product ID`, `Current Inventory`, `Safety Stock`, `Reorder Point`, `Recommended Reorder Quantity`, `Reorder Priority`, `Hist High Risk Days`)

### Page 4: Demand Forecasting
- **Disclosure Box**: *"Honest Result: Leak-free next-day Linear Regression achieves Test R² = -0.0001 (near naive mean baseline). Baseline V2's ~0.325 R² came from including day-t Inventory Level."*
- **KPI Cards**: `[Selected Model Name]` (`Linear Regression`), `[Selected Model MAE]` (`88.54`), `[Selected Model RMSE]` (`108.13`), `[Selected Model R2]` (`-0.0001`)
- **Line Chart**: Actual vs Predicted Demand (`ml_test_predictions[Date]` vs `[Total Actual Units (Test)]` and `[Total Predicted Units (Test)]`)
- **Clustered Bar Chart**: Model Comparison (`ml_model_metrics[Model]` vs `Test_MAE`, `Test_RMSE`)
- **Summary Table**: All 5 rows of `ml_model_metrics` (`Model`, `Train_MAE`, `Train_RMSE`, `Train_R2`, `Test_MAE`, `Test_RMSE`, `Test_R2`, `Selected`)
