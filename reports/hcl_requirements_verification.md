# HCL Requirements Integration — Verification Report

## 1. Summary Status Table

| HCL Requirement | Status | Actual Execution / Artifact |
| :--- | :--- | :--- |
| **1. Python Reorder-Point Calculation** | **Implemented & Verified** | Existing Phase 3B (`analysis/reorder_recommendation.py`) preserved unchanged; `dataset/reorder_recommendations.csv` (100 unique pairs) |
| **2. Oracle PL/SQL Stock-Alert Procedure** | **Implemented & Logic-Simulated** *(Oracle DB execution pending)* | `oracle_plsql/schema.sql`, `oracle_plsql/stock_alert_procedure.sql`, `oracle_plsql/sample_test.sql`, `oracle_plsql/README.md` |
| **3. Power BI Inventory KPIs (`.pbix`)** | **Assets Ready / `.pbix` Pending** | 8 verified CSVs (`dataset/powerbi/`), `powerbi/dax_measures.dax`, `powerbi/powerbi_theme.json`, `powerbi/README.md` *(NO fake `.pbix` created)* |

---

## 2. Files Created / Updated

- **Created (`oracle_plsql/`)**:
  - `oracle_plsql/schema.sql`
  - `oracle_plsql/stock_alert_procedure.sql`
  - `oracle_plsql/sample_test.sql`
  - `oracle_plsql/README.md`
- **Created (`powerbi/`)**:
  - `powerbi/dax_measures.dax`
  - `powerbi/powerbi_theme.json`
  - `powerbi/README.md`
- **Updated**:
  - `README.md` (added Section 16: `HCL Technology Requirements Mapping`)
- **Created (this report)**:
  - `reports/hcl_requirements_verification.md`
- **Preserved untouched**: All Phase 1–7 Python scripts, backups (`backups/`), raw/cleaned/risk/reorder CSVs, ML models & metrics, SQLite database (`sql/inventory.db`), Streamlit app (`dashboard/app.py`), `reports/project_report.pdf`, and `dataset/powerbi/*.csv`.

---

## 3. Oracle PL/SQL Implementation & Verification

### Environment Check
- `sqlplus`: **NOT FOUND**
- `tnsping`: **NOT FOUND**
- `sql` (SQLcl): **NOT FOUND**
- `oracle`: **NOT FOUND**

> **Honest Execution Status**: Because Oracle Database is **not installed** on this machine, `schema.sql`, `stock_alert_procedure.sql`, and `sample_test.sql` were **NOT executed inside an Oracle Database instance**. Actual Oracle compilation/execution must be run in Oracle SQL Developer, SQL*Plus, Oracle Free/XE, or Oracle Live SQL.

### Design Verification
- **Target table**: `INVENTORY_STOCK_ALERTS` with exact required columns: `STORE_ID`, `PRODUCT_ID`, `INVENTORY_LEVEL`, `REORDER_POINT`, `REORDER_QUANTITY`, `ALERT_STATUS`, `ALERT_MESSAGE`, `ALERT_TIMESTAMP`.
- **Upsert / duplicate prevention**: Composite `PRIMARY KEY (STORE_ID, PRODUCT_ID)` + Oracle **`MERGE INTO`** statement in `GENERATE_STOCK_ALERTS`.
- **Constraints & logging**: `CHECK` constraints for status & non-negative quantities, index `IDX_STOCK_ALERTS_STATUS`, `DBMS_OUTPUT.PUT_LINE` summary, explicit `COMMIT`, and `EXCEPTION` rollback handling (`VALUE_ERROR` and `WHEN OTHERS`).
- **Syntax**: Pure Oracle SQL/PL/SQL syntax (`VARCHAR2`, `NUMBER`, `TIMESTAMP`, `SYSTIMESTAMP`, `PLS_INTEGER`, `GREATEST`, `MERGE INTO`, `/` terminator) — NOT SQLite.

### Local Python Logic Simulation Results *(NOT Oracle Execution)*

**Simulated `sample_test.sql` — Run 1 (Initial Insert)**

| Store | Product | Inventory | Reorder Pt | Reorder Qty | Alert Status | Test Case |
| :--- | :--- | ---: | ---: | ---: | :--- | :--- |
| S002 | P0007 | 53.00 | 1,806.24 | 1,753.24 | `CRITICAL` | Real CSV row (`<= 50% ROP`) |
| S001 | P0010 | 500.00 | 1,000.00 | 500.00 | `CRITICAL` | Exact 50% boundary |
| S003 | P0005 | 750.00 | 1,000.00 | 250.00 | `LOW STOCK` | Mid-range (`75% ROP`) |
| S004 | P0012 | 1,000.00 | 1,000.00 | 0.00 | `LOW STOCK` | Exact 100% ROP boundary |
| S005 | P0001 | 1,250.00 | 1,000.00 | 0.00 | `NORMAL` | Above ROP |

Run 1 summary: `CRITICAL = 2`, `LOW STOCK = 2`, `NORMAL = 1` (`5` total rows, `0` duplicates).

**Simulated `sample_test.sql` — Run 2 (Restock `S002-P0007` to `1,900.00` + Re-Run)**
- `S002-P0007` updated in place: `CRITICAL` → **`NORMAL`**, `REORDER_QUANTITY = 0.00`.
- Run 2 summary: `CRITICAL = 1`, `LOW STOCK = 2`, `NORMAL = 2` (`5` total rows, **`0` duplicates**).

**Simulated on all 100 real CSV rows (`dataset/reorder_recommendations.csv`)**
- Under assumed `LEAD_TIME_DAYS = 7` and `SERVICE_LEVEL_Z = 1.65`: **`CRITICAL = 100`**, `LOW STOCK = 0`, `NORMAL = 0` (`Max Current Inventory = 497`, `Min 50% of ROP = 499.18`).

---

## 4. Power BI Dashboard Status & Verification

### Environment Check
- `C:\Program Files\Microsoft Power BI Desktop\bin\PBIDesktop.exe`: **NOT FOUND**
- `C:\Program Files (x86)\Microsoft Power BI Desktop\bin\PBIDesktop.exe`: **NOT FOUND**
- `AppData\Local\Microsoft\WindowsApps\PBIDesktopStore.exe`: **NOT FOUND**
- `Get-AppxPackage -Name "*PowerBI*"`: **Access denied** in sandbox environment.

> **Honest Generation Status**: **No `.pbix` file was generated** because Power BI Desktop is not available at standard paths and there is no headless `.pbix` compiler. No fake `.pbix` file was created. All DAX measures (`powerbi/dax_measures.dax`), light theme (`powerbi/powerbi_theme.json`), verified CSVs (`dataset/powerbi/`), and 4-page build guide (`powerbi/README.md`) are complete and verified.

### KPI Parity Check: `dataset/powerbi/*.csv` vs `sql/inventory.db`

| KPI / DAX Measure | Power BI CSV | SQLite DB | Status |
| :--- | ---: | ---: | :---: |
| Total Units Sold | `9,975,582` | `9,975,582` | **MATCH** |
| Total Net Revenue (`₹` display) | `494,971,502.82` | `494,971,502.82` | **MATCH** |
| Total Inventory Sum (all rows) | `20,063,748` | `20,063,748` | **MATCH** |
| Latest Snapshot Inventory (`2024-01-01`) | `26,476` | *(latest-day filter)* | **Verified** |
| High-Risk Records | `2,588` | `2,588` | **MATCH** |
| Total Reorder Quantity | `114,195.63` | `114,195.63` | **MATCH** |
| Total Safety Stock | `45,757.65` | `45,757.65` | **MATCH** |
| Total Reorder Point | `140,671.63` | `140,671.63` | **MATCH** |
| Avg Inventory | `274.47` | — | **Verified** |
| Avg Cleaned Demand Forecast | `141.53` | — | **Verified** |
| Selected ML (`Linear Regression`) Test MAE / RMSE / R² | `88.54 / 108.13 / -0.0001` | *(matches `ml_model_metrics`)* | **MATCH** |

*(Relationship validation: 8/8 CSVs verified in Phase 6 with `0` PK duplicates and `0` orphan keys.)*

### Note on Discrepancy Between Two Different Inventory Definitions
- `Total Inventory` = `SUM(fact_inventory[Inventory Level])` across all `73,100` rows (`20,063,748`), matching historical cumulative visuals.
- `Latest Snapshot Inventory` = `26,476` on `2024-01-01` (actual on-hand stock across the 100 SKU-locations). Both DAX measures are provided so Power BI users never confuse cumulative daily snapshots with point-in-time stock.

---

## 5. Remaining Manual Steps

1. **Execute Oracle PL/SQL scripts**: Run `schema.sql`, `stock_alert_procedure.sql`, and `sample_test.sql` in **Oracle SQL Developer**, **SQL*Plus**, or **Oracle Live SQL** (https://livesql.oracle.com/), then optionally import `dataset/reorder_recommendations.csv` into `REORDER_RECOMMENDATIONS_STG` and run `EXEC GENERATE_STOCK_ALERTS;`.
2. **Build Power BI `.pbix` file**: Open **Power BI Desktop**, import the 8 CSVs in `dataset/powerbi/`, apply `powerbi/powerbi_theme.json`, paste `powerbi/dax_measures.dax`, create relationships, and assemble Pages 1–4 following `powerbi/README.md`.
