"""
Phase 5: SQLite Database Setup, Import & Query Verification
-----------------------------------------------------------
Project: Inventory and Stock-Out Analysis

Creates `sql/inventory.db` safely (idempotent — safe to rerun without duplicates),
imports all verified Phase 1–4 CSV outputs with foreign keys, constraints, and
indexes, runs all queries from `sql/analysis_queries.sql`, cross-checks SQL
totals against pandas CSV totals, and writes `reports/sql_verification_report.md`.

Important schema note:
- `stores` and `products` hold ONLY static IDs because `category` and `region`
  change across dates in this synthetic dataset. Transaction-level `category`
  and `region` are stored on `inventory_records`.
"""

from pathlib import Path
import sqlite3
import pandas as pd


# Paths relative to project root
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "sql" / "inventory.db"
QUERIES_PATH = BASE_DIR / "sql" / "analysis_queries.sql"
REPORT_PATH = BASE_DIR / "reports" / "sql_verification_report.md"

RISK_RESULTS_CSV = BASE_DIR / "dataset" / "stockout_risk_results.csv"
RISK_SUMMARY_CSV = BASE_DIR / "dataset" / "stockout_high_risk_summary.csv"
REORDER_CSV = BASE_DIR / "dataset" / "reorder_recommendations.csv"
ML_METRICS_CSV = BASE_DIR / "models" / "model_metrics.csv"
ML_PREDS_CSV = BASE_DIR / "models" / "test_predictions.csv"


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS ml_test_predictions;
DROP TABLE IF EXISTS ml_model_metrics;
DROP TABLE IF EXISTS reorder_recommendations;
DROP TABLE IF EXISTS stockout_risk_summary;
DROP TABLE IF EXISTS inventory_records;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS stores;

-- Static dimension tables (NO category/region here because they vary over time)
CREATE TABLE stores (
    store_id TEXT PRIMARY KEY
);

CREATE TABLE products (
    product_id TEXT PRIMARY KEY
);

-- Main fact table: 73,100 daily records with cleaning & stock-out risk columns
CREATE TABLE inventory_records (
    date                    TEXT    NOT NULL,
    store_id                TEXT    NOT NULL,
    product_id              TEXT    NOT NULL,
    category                TEXT    NOT NULL,
    region                  TEXT    NOT NULL,
    inventory_level         INTEGER NOT NULL CHECK (inventory_level >= 0),
    units_sold              INTEGER NOT NULL CHECK (units_sold >= 0),
    units_ordered           INTEGER NOT NULL CHECK (units_ordered >= 0),
    demand_forecast         REAL    NOT NULL,
    demand_forecast_cleaned REAL    NOT NULL CHECK (demand_forecast_cleaned >= 0),
    negative_forecast_flag  INTEGER NOT NULL CHECK (negative_forecast_flag IN (0, 1)),
    price                   REAL    NOT NULL CHECK (price > 0),
    discount                INTEGER NOT NULL CHECK (discount >= 0),
    effective_price         REAL    NOT NULL CHECK (effective_price >= 0),
    revenue                 REAL    NOT NULL CHECK (revenue >= 0),
    weather_condition       TEXT    NOT NULL,
    holiday_promotion       INTEGER NOT NULL CHECK (holiday_promotion IN (0, 1)),
    competitor_pricing      REAL    NOT NULL CHECK (competitor_pricing > 0),
    seasonality             TEXT    NOT NULL,
    inventory_coverage      REAL,
    stock_gap               REAL    NOT NULL,
    stockout_risk           TEXT    NOT NULL CHECK (stockout_risk IN ('High Risk', 'Medium Risk', 'Low Risk')),
    PRIMARY KEY (date, store_id, product_id),
    FOREIGN KEY (store_id) REFERENCES stores(store_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

-- Historical risk summary per unique (store_id, product_id) pair
CREATE TABLE stockout_risk_summary (
    store_id                TEXT    NOT NULL,
    product_id              TEXT    NOT NULL,
    latest_category         TEXT    NOT NULL,
    latest_region           TEXT    NOT NULL,
    total_records           INTEGER NOT NULL,
    high_risk_days          INTEGER NOT NULL,
    medium_risk_days        INTEGER NOT NULL,
    low_risk_days           INTEGER NOT NULL,
    high_risk_pct           REAL    NOT NULL,
    medium_risk_pct         REAL    NOT NULL,
    low_risk_pct            REAL    NOT NULL,
    avg_inventory           REAL    NOT NULL,
    avg_cleaned_forecast    REAL    NOT NULL,
    avg_units_sold          REAL    NOT NULL,
    avg_coverage_ratio      REAL,
    max_stock_gap           REAL    NOT NULL,
    latest_date             TEXT    NOT NULL,
    latest_inventory        INTEGER NOT NULL,
    latest_cleaned_forecast REAL    NOT NULL,
    latest_coverage_ratio   REAL,
    latest_risk_tier        TEXT    NOT NULL,
    PRIMARY KEY (store_id, product_id),
    FOREIGN KEY (store_id) REFERENCES stores(store_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

-- Latest snapshot reorder recommendations (all 100 pairs retained)
CREATE TABLE reorder_recommendations (
    snapshot_date            TEXT    NOT NULL,
    store_id                 TEXT    NOT NULL,
    product_id               TEXT    NOT NULL,
    latest_category          TEXT    NOT NULL,
    latest_region            TEXT    NOT NULL,
    current_inventory        INTEGER NOT NULL CHECK (current_inventory >= 0),
    latest_demand_forecast   REAL    NOT NULL,
    latest_day_units_sold    INTEGER NOT NULL,
    velocity_window_days     INTEGER NOT NULL,
    avg_daily_demand_30d     REAL    NOT NULL CHECK (avg_daily_demand_30d >= 0),
    daily_sales_std_30d      REAL    NOT NULL CHECK (daily_sales_std_30d >= 0),
    inventory_coverage_days  REAL,
    safety_stock             REAL    NOT NULL CHECK (safety_stock >= 0),
    reorder_point            REAL    NOT NULL CHECK (reorder_point >= 0),
    recommended_reorder_qty  REAL    NOT NULL CHECK (recommended_reorder_qty >= 0),
    reorder_priority         TEXT    NOT NULL,
    inventory_status         TEXT    NOT NULL,
    hist_high_risk_days      INTEGER NOT NULL,
    hist_high_risk_pct       REAL    NOT NULL,
    historical_risk_tier     TEXT    NOT NULL,
    assumed_lead_time_days   INTEGER NOT NULL,
    assumed_service_level_z  REAL    NOT NULL,
    PRIMARY KEY (store_id, product_id),
    FOREIGN KEY (store_id) REFERENCES stores(store_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

-- ML model evaluation metrics
CREATE TABLE ml_model_metrics (
    model_name  TEXT PRIMARY KEY,
    train_mae   REAL    NOT NULL,
    train_rmse  REAL    NOT NULL,
    train_r2    REAL    NOT NULL,
    test_mae    REAL    NOT NULL,
    test_rmse   REAL    NOT NULL,
    test_r2     REAL    NOT NULL,
    selected    INTEGER NOT NULL CHECK (selected IN (0, 1))
);

-- ML test-set predictions (selected leak-free model)
CREATE TABLE ml_test_predictions (
    date                  TEXT    NOT NULL,
    store_id              TEXT    NOT NULL,
    product_id            TEXT    NOT NULL,
    actual_units_sold     INTEGER NOT NULL,
    predicted_units_sold  REAL    NOT NULL,
    baseline_mean_pred    REAL    NOT NULL,
    error_actual_minus_pred REAL  NOT NULL,
    absolute_error        REAL    NOT NULL,
    selected_model        TEXT    NOT NULL,
    PRIMARY KEY (date, store_id, product_id),
    FOREIGN KEY (store_id) REFERENCES stores(store_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

-- Performance indexes on frequently queried columns
CREATE INDEX idx_inv_date          ON inventory_records(date);
CREATE INDEX idx_inv_store_product ON inventory_records(store_id, product_id);
CREATE INDEX idx_inv_category      ON inventory_records(category);
CREATE INDEX idx_inv_risk          ON inventory_records(stockout_risk);
CREATE INDEX idx_reorder_priority  ON reorder_recommendations(reorder_priority);
CREATE INDEX idx_pred_store_prod   ON ml_test_predictions(store_id, product_id);
"""


def df_to_records(df: pd.DataFrame) -> list[tuple]:
    """Convert DataFrame rows to tuples with Python None for NaN values."""
    cleaned = df.astype(object).where(pd.notna(df), None)
    return [tuple(row) for row in cleaned.itertuples(index=False, name=None)]


def parse_queries(sql_text: str) -> list[tuple[str, str]]:
    """Split analysis_queries.sql into named (title, sql) pairs."""
    queries = []
    current_title = None
    buffer = []

    for line in sql_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("-- QUERY "):
            if current_title and buffer:
                stmt = "\n".join(buffer).strip()
                if stmt:
                    queries.append((current_title, stmt))
            current_title = stripped.lstrip("- ").strip()
            buffer = []
        elif stripped.startswith("--") or not stripped:
            continue
        else:
            buffer.append(line)

    if current_title and buffer:
        stmt = "\n".join(buffer).strip()
        if stmt:
            queries.append((current_title, stmt))

    return queries


def md_table(df: pd.DataFrame) -> str:
    """Format a small pandas DataFrame cleanly as a Markdown table."""
    cols = list(df.columns)
    header = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join("---" for _ in cols) + " |"
    rows = []
    for _, r in df.iterrows():
        vals = []
        for v in r:
            if pd.isna(v):
                vals.append("N/A")
            elif isinstance(v, float):
                vals.append(f"{v:,.2f}" if abs(v) >= 1 or v == 0 else f"{v:.4f}")
            elif isinstance(v, int):
                vals.append(f"{v:,}")
            else:
                vals.append(str(v))
        rows.append("| " + " | ".join(vals) + " |")
    return "\n".join([header, sep] + rows)


def main() -> None:
    print("========== PHASE 5: SQLITE DATABASE & QUERIES ==========")

    # 1. Load all verified CSVs
    for path in [RISK_RESULTS_CSV, RISK_SUMMARY_CSV, REORDER_CSV, ML_METRICS_CSV, ML_PREDS_CSV]:
        if not path.exists():
            raise FileNotFoundError(f"Required input missing: {path}")

    inv_df = pd.read_csv(RISK_RESULTS_CSV)
    risk_sum_df = pd.read_csv(RISK_SUMMARY_CSV)
    reorder_df = pd.read_csv(REORDER_CSV)
    metrics_df = pd.read_csv(ML_METRICS_CSV)
    preds_df = pd.read_csv(ML_PREDS_CSV)

    # 2. Rebuild SQLite database inside explicit transaction (idempotent!)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.executescript(SCHEMA_SQL)

        with conn:
            conn.execute("PRAGMA foreign_keys = ON;")

            # Static dimension IDs
            stores = [(s,) for s in sorted(inv_df["Store ID"].unique())]
            products = [(p,) for p in sorted(inv_df["Product ID"].unique())]
            conn.executemany("INSERT INTO stores (store_id) VALUES (?)", stores)
            conn.executemany("INSERT INTO products (product_id) VALUES (?)", products)

            # inventory_records (73,100 rows)
            inv_cols = [
                "Date", "Store ID", "Product ID", "Category", "Region",
                "Inventory Level", "Units Sold", "Units Ordered",
                "Demand Forecast", "Demand Forecast Cleaned", "Negative Forecast Flag",
                "Price", "Discount", "Effective Price", "Revenue",
                "Weather Condition", "Holiday/Promotion", "Competitor Pricing",
                "Seasonality", "Inventory Coverage", "Stock Gap", "Stock-Out Risk",
            ]
            conn.executemany(
                f"INSERT INTO inventory_records VALUES ({','.join(['?'] * len(inv_cols))})",
                df_to_records(inv_df[inv_cols]),
            )

            # stockout_risk_summary (100 rows)
            rs_cols = [
                "Store ID", "Product ID", "Latest Category", "Latest Region",
                "Total Records", "High Risk Days", "Medium Risk Days", "Low Risk Days",
                "High Risk %", "Medium Risk %", "Low Risk %",
                "Avg Inventory", "Avg Cleaned Forecast", "Avg Units Sold",
                "Avg Coverage Ratio", "Max Stock Gap", "Latest Date",
                "Latest Inventory", "Latest Cleaned Forecast", "Latest Coverage Ratio",
                "Latest Risk Tier",
            ]
            conn.executemany(
                f"INSERT INTO stockout_risk_summary VALUES ({','.join(['?'] * len(rs_cols))})",
                df_to_records(risk_sum_df[rs_cols]),
            )

            # reorder_recommendations (100 rows)
            ro_cols = [
                "Snapshot Date", "Store ID", "Product ID", "Latest Category", "Latest Region",
                "Current Inventory", "Latest Demand Forecast", "Latest Day Units Sold",
                "Velocity Window Days", "Avg Daily Demand (30d)", "Daily Sales Std (30d)",
                "Inventory Coverage (Days)", "Safety Stock", "Reorder Point",
                "Recommended Reorder Quantity", "Reorder Priority", "Inventory Status",
                "Hist High Risk Days", "Hist High Risk %", "Historical Risk Tier",
                "Assumed Lead Time (Days)", "Assumed Service Level Z",
            ]
            conn.executemany(
                f"INSERT INTO reorder_recommendations VALUES ({','.join(['?'] * len(ro_cols))})",
                df_to_records(reorder_df[ro_cols]),
            )

            # ml_model_metrics (5 rows)
            metrics_insert = metrics_df.copy()
            metrics_insert["Selected"] = metrics_insert["Selected"].astype(int)
            mm_cols = ["Model", "Train_MAE", "Train_RMSE", "Train_R2", "Test_MAE", "Test_RMSE", "Test_R2", "Selected"]
            conn.executemany(
                f"INSERT INTO ml_model_metrics VALUES ({','.join(['?'] * len(mm_cols))})",
                df_to_records(metrics_insert[mm_cols]),
            )

            # ml_test_predictions (14,100 rows)
            mp_cols = [
                "Date", "Store ID", "Product ID", "Actual Units Sold",
                "Predicted Units Sold", "Baseline Mean Pred",
                "Error (Actual - Pred)", "Absolute Error", "Selected Model",
            ]
            conn.executemany(
                f"INSERT INTO ml_test_predictions VALUES ({','.join(['?'] * len(mp_cols))})",
                df_to_records(preds_df[mp_cols]),
            )

        # 3. Verify row counts & FK integrity
        fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
        assert len(fk_issues) == 0, f"Foreign key violations: {fk_issues}"

        table_checks = {}
        for tbl, expected in [
            ("stores", 5),
            ("products", 20),
            ("inventory_records", len(inv_df)),
            ("stockout_risk_summary", len(risk_sum_df)),
            ("reorder_recommendations", len(reorder_df)),
            ("ml_model_metrics", len(metrics_df)),
            ("ml_test_predictions", len(preds_df)),
        ]:
            cnt = int(conn.execute(f"SELECT COUNT(*) FROM {tbl};").fetchone()[0])
            assert cnt == expected, f"Row count mismatch in {tbl}: {cnt} != {expected}"
            table_checks[tbl] = cnt

        # 4. Parity check: SQL aggregates vs pandas CSV totals
        sql_units, sql_rev = conn.execute(
            "SELECT SUM(units_sold), ROUND(SUM(revenue), 2) FROM inventory_records;"
        ).fetchone()
        py_units = int(inv_df["Units Sold"].sum())
        py_rev = round(float(inv_df["Revenue"].sum()), 2)

        sql_reorder = float(conn.execute(
            "SELECT ROUND(SUM(recommended_reorder_qty), 2) FROM reorder_recommendations;"
        ).fetchone()[0])
        py_reorder = round(float(reorder_df["Recommended Reorder Quantity"].sum()), 2)

        assert int(sql_units) == py_units, f"Units mismatch: {sql_units} vs {py_units}"
        assert abs(float(sql_rev) - py_rev) < 0.01, f"Revenue mismatch: {sql_rev} vs {py_rev}"
        assert abs(sql_reorder - py_reorder) < 0.01, f"Reorder mismatch: {sql_reorder} vs {py_reorder}"

        # 5. Execute all queries in sql/analysis_queries.sql
        queries = parse_queries(QUERIES_PATH.read_text(encoding="utf-8"))
        query_outputs = []
        print(f"\nExecuting {len(queries)} queries from {QUERIES_PATH.name}...")
        for title, stmt in queries:
            qdf = pd.read_sql_query(stmt, conn)
            query_outputs.append((title, qdf))
            print(f"  [OK] {title} ({len(qdf)} rows)")

        # Index verification
        indexes = [
            r[0] for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%' ORDER BY name;"
            ).fetchall()
        ]
    finally:
        conn.close()

    # 6. Write SQL Verification Report
    db_size_mb = DB_PATH.stat().st_size / (1024 * 1024)
    lines = [
        "# SQLite Database & Query Verification Report",
        "",
        "## 1. Database Summary",
        "",
        f"- **Database file**: `sql/inventory.db` (**{db_size_mb:.2f} MB**)",
        "- **Query file**: `sql/analysis_queries.sql`",
        "- **Foreign-key integrity (`PRAGMA foreign_key_check`)**: **0 violations (PASS)**",
        "- **Idempotent rebuild**: Safe to rerun `sql/setup_database.py` repeatedly without duplicate records.",
        "- **Schema design note**: `category` and `region` are stored on transaction/snapshot tables (NOT on `stores` or `products`) because those values change across dates in this synthetic dataset.",
        "",
        "### Table Row Counts",
        "",
        "| Table | Rows Imported | Primary Key |",
        "| :--- | ---: | :--- |",
        f"| `stores` | {table_checks['stores']:,} | `(store_id)` |",
        f"| `products` | {table_checks['products']:,} | `(product_id)` |",
        f"| `inventory_records` | {table_checks['inventory_records']:,} | `(date, store_id, product_id)` |",
        f"| `stockout_risk_summary` | {table_checks['stockout_risk_summary']:,} | `(store_id, product_id)` |",
        f"| `reorder_recommendations` | {table_checks['reorder_recommendations']:,} | `(store_id, product_id)` |",
        f"| `ml_model_metrics` | {table_checks['ml_model_metrics']:,} | `(model_name)` |",
        f"| `ml_test_predictions` | {table_checks['ml_test_predictions']:,} | `(date, store_id, product_id)` |",
        "",
        "### Indexes Created",
        "",
        ", ".join(f"`{idx}`" for idx in indexes),
        "",
        "## 2. Python vs SQL Parity Check",
        "",
        "| Metric | Pandas CSV | SQLite SQL | Status |",
        "| :--- | ---: | ---: | :---: |",
        f"| Total Units Sold | {py_units:,} | {int(sql_units):,} | **PASS** |",
        f"| Total Net Revenue (USD) | ${py_rev:,.2f} | ${float(sql_rev):,.2f} | **PASS** |",
        f"| Total Recommended Reorder Qty | {py_reorder:,.2f} | {sql_reorder:,.2f} | **PASS** |",
        "",
        "## 3. Executed Business Query Outputs",
        "",
    ]

    for title, qdf in query_outputs:
        lines += [f"### {title}", "", md_table(qdf), ""]

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")

    print("\n--- Verification Summary ---")
    print(f"  Database: {DB_PATH} ({db_size_mb:.2f} MB)")
    print(f"  Tables verified: {len(table_checks)} | Indexes: {len(indexes)} | FK violations: 0")
    print(f"  Parity: Units={py_units:,}, Revenue=${py_rev:,.2f}, Reorder={py_reorder:,.2f} [EXACT MATCH]")
    print(f"  Saved report: {REPORT_PATH}")
    print("Phase 5 completed successfully!")


if __name__ == "__main__":
    main()
