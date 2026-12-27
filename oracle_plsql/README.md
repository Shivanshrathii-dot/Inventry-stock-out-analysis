# Oracle PL/SQL Stock-Alert Module

This folder adds an **Oracle-compatible PL/SQL stored procedure** for generating idempotent inventory stock-out alerts as an extension for the HCL requirements. It does **not** replace the project's SQLite database (`sql/inventory.db`) or alter the existing Python reorder calculation.

> **Execution Status Disclosure**: Oracle Database (`sqlplus` / `Oracle XE` / `Oracle Free`) is **not installed** on this machine. Therefore, these SQL/PL/SQL scripts were **not executed inside an Oracle Database instance**. Static syntax checks and a separate Python logic simulation (on both the 5 test rows and the 100 real CSV rows) are documented in `reports/hcl_requirements_verification.md`.

---

## Files in This Folder

| File | Purpose |
| :--- | :--- |
| `schema.sql` | Creates `REORDER_RECOMMENDATIONS_STG` and `INVENTORY_STOCK_ALERTS` with PK, `CHECK` constraints, index, and comments |
| `stock_alert_procedure.sql` | Creates `GENERATE_STOCK_ALERTS` using Oracle `MERGE INTO`, summary logging (`DBMS_OUTPUT`), `COMMIT`, and `EXCEPTION` rollback handling |
| `sample_test.sql` | Seeds 5 test rows covering `CRITICAL`, `LOW STOCK`, `NORMAL`, and exact boundaries, runs the procedure twice, and proves zero duplicates |
| `README.md` | Setup and execution guide for Oracle SQL Developer, SQL*Plus, and Oracle Live SQL |

---

## Alert Rules

| Status | Condition | Meaning |
| :--- | :--- | :--- |
| `CRITICAL` | `INVENTORY_LEVEL <= 0.50 * REORDER_POINT` | Immediate replenishment required |
| `LOW STOCK` | `0.50 * REORDER_POINT < INVENTORY_LEVEL <= REORDER_POINT` | Reorder soon before stock-out |
| `NORMAL` | `INVENTORY_LEVEL > REORDER_POINT` | Healthy stock above reorder point |

> **Comparison with Python Reorder Priority**: In Phase 3B, Python classifies `Reorder Priority` using `Safety Stock` and `1.25 * ROP` (`Critical`, `Urgent`, `Moderate`, `Normal`). The Oracle procedure intentionally implements the exact 3-tier HCL rule (`50% ROP`, `100% ROP`, `> ROP`) without modifying Phase 3B.

---

## How to Execute in Oracle SQL Developer

1. Open **Oracle SQL Developer** and connect to your Oracle schema (19c / 21c / 23ai / Oracle Free / Autonomous DB).
2. Open and run **`schema.sql`** (`F5` — Run Script).
3. Open and run **`stock_alert_procedure.sql`** (`F5` — confirm *"Procedure GENERATE_STOCK_ALERTS compiled"* with zero errors).
4. Open and run **`sample_test.sql`** (`F5`) — turn on DBMS Output (`View -> Dbms Output`) to inspect the execution summary.
5. Verify there are **0 duplicate pairs** after both test runs.

## How to Execute in SQL*Plus

```bash
sqlplus username/password@//localhost:1521/FREEPDB1
```

Then run:

```sql
@oracle_plsql/schema.sql
@oracle_plsql/stock_alert_procedure.sql
@oracle_plsql/sample_test.sql
```

*(Alternatively, paste all three scripts in order into the free browser-based **Oracle Live SQL** at https://livesql.oracle.com/.)*

## Loading Real Project Data (100 Store-Product Pairs)

In **Oracle SQL Developer**, right-click `REORDER_RECOMMENDATIONS_STG` → **Import Data...** → select `dataset/reorder_recommendations.csv`, and map these 6 columns:
- `Snapshot Date` → `SNAPSHOT_DATE` (format `YYYY-MM-DD`)
- `Store ID` → `STORE_ID`
- `Product ID` → `PRODUCT_ID`
- `Current Inventory` → `CURRENT_INVENTORY`
- `Reorder Point` → `REORDER_POINT`
- `Recommended Reorder Quantity` → `RECOMMENDED_REORDER_QTY`

Then execute:

```sql
SET SERVEROUTPUT ON;
EXEC GENERATE_STOCK_ALERTS;
```

Based on our local Python simulation of the exact same rules on `dataset/reorder_recommendations.csv` (100 rows under assumed `LEAD_TIME_DAYS = 7`, `SERVICE_LEVEL_Z = 1.65`), all **100** rows fall into `CRITICAL` (`Max Current Inventory = 497`, while `Min 50% of ROP = 499.18`).
