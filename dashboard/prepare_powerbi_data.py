"""
Phase 6A: Power BI Data Preparation & Verification
--------------------------------------------------
Project: Inventory and Stock-Out Analysis

Generates 8 clean, star-schema-ready CSV exports inside `dataset/powerbi/`:
1. `fact_inventory.csv`           (73,100 daily records with cleaning & risk columns)
2. `dim_date.csv`                 (731 unique dates with calendar hierarchy)
3. `dim_store.csv`                (5 static Store IDs — NO permanent Region!)
4. `dim_product.csv`              (20 static Product IDs — NO permanent Category!)
5. `stockout_risk_summary.csv`    (100 unique Store ID + Product ID pairs)
6. `reorder_recommendations.csv`  (100 unique Store ID + Product ID pairs)
7. `ml_model_metrics.csv`         (5 model evaluation rows)
8. `ml_test_predictions.csv`      (14,100 test-set prediction rows)

NOTE: This script prepares Power BI import files ONLY. It does NOT create a `.pbix` file.
"""

from pathlib import Path
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
POWERBI_DIR = BASE_DIR / "dataset" / "powerbi"

RISK_RESULTS_CSV = BASE_DIR / "dataset" / "stockout_risk_results.csv"
RISK_SUMMARY_CSV = BASE_DIR / "dataset" / "stockout_high_risk_summary.csv"
REORDER_CSV = BASE_DIR / "dataset" / "reorder_recommendations.csv"
ML_METRICS_CSV = BASE_DIR / "models" / "model_metrics.csv"
ML_PREDS_CSV = BASE_DIR / "models" / "test_predictions.csv"


def main() -> None:
    print("========== PHASE 6A: POWER BI DATA PREPARATION ==========")
    POWERBI_DIR.mkdir(parents=True, exist_ok=True)

    # Load verified upstream outputs
    inv = pd.read_csv(RISK_RESULTS_CSV)
    inv["Date"] = pd.to_datetime(inv["Date"])
    risk_sum = pd.read_csv(RISK_SUMMARY_CSV)
    reorder = pd.read_csv(REORDER_CSV)
    ml_metrics = pd.read_csv(ML_METRICS_CSV)
    ml_preds = pd.read_csv(ML_PREDS_CSV)

    # 1. fact_inventory.csv (clean fact table with SKU key helper)
    fact_inv = inv.copy()
    fact_inv.insert(3, "StoreProductKey", fact_inv["Store ID"] + "-" + fact_inv["Product ID"])
    fact_inv["Date"] = fact_inv["Date"].dt.strftime("%Y-%m-%d")

    # 2. dim_date.csv (complete calendar dimension)
    unique_dates = pd.Series(sorted(inv["Date"].unique()))
    dim_date = pd.DataFrame(
        {
            "Date": unique_dates.dt.strftime("%Y-%m-%d"),
            "Year": unique_dates.dt.year,
            "Quarter": "Q" + unique_dates.dt.quarter.astype(str),
            "MonthNumber": unique_dates.dt.month,
            "MonthName": unique_dates.dt.strftime("%B"),
            "MonthShort": unique_dates.dt.strftime("%b"),
            "YearMonth": unique_dates.dt.strftime("%Y-%m"),
            "DayOfMonth": unique_dates.dt.day,
            "DayOfWeekNum": unique_dates.dt.day_of_week,
            "DayName": unique_dates.dt.strftime("%A"),
            "IsWeekend": (unique_dates.dt.day_of_week >= 5).astype(int),
            "IsFullMonth": (unique_dates.dt.strftime("%Y-%m") != "2024-01").astype(int),
        }
    )

    # 3. dim_store.csv (STATIC Store ID only — Region changes over time!)
    dim_store = pd.DataFrame(
        {
            "Store ID": sorted(inv["Store ID"].unique()),
            "StoreLabel": [f"Store {s}" for s in sorted(inv["Store ID"].unique())],
        }
    )

    # 4. dim_product.csv (STATIC Product ID only — Category changes over time!)
    dim_product = pd.DataFrame(
        {
            "Product ID": sorted(inv["Product ID"].unique()),
            "ProductLabel": [f"Product {p}" for p in sorted(inv["Product ID"].unique())],
        }
    )

    # 5. stockout_risk_summary.csv (add StoreProductKey for Power BI relationships)
    pb_risk_sum = risk_sum.copy()
    pb_risk_sum.insert(0, "StoreProductKey", pb_risk_sum["Store ID"] + "-" + pb_risk_sum["Product ID"])

    # 6. reorder_recommendations.csv (add StoreProductKey)
    pb_reorder = reorder.copy()
    pb_reorder.insert(0, "StoreProductKey", pb_reorder["Store ID"] + "-" + pb_reorder["Product ID"])

    # 7. ml_model_metrics.csv
    pb_metrics = ml_metrics.copy()

    # 8. ml_test_predictions.csv (add StoreProductKey)
    pb_preds = ml_preds.copy()
    pb_preds.insert(3, "StoreProductKey", pb_preds["Store ID"] + "-" + pb_preds["Product ID"])

    exports = [
        ("fact_inventory.csv", fact_inv, ["Date", "Store ID", "Product ID"]),
        ("dim_date.csv", dim_date, ["Date"]),
        ("dim_store.csv", dim_store, ["Store ID"]),
        ("dim_product.csv", dim_product, ["Product ID"]),
        ("stockout_risk_summary.csv", pb_risk_sum, ["StoreProductKey"]),
        ("reorder_recommendations.csv", pb_reorder, ["StoreProductKey"]),
        ("ml_model_metrics.csv", pb_metrics, ["Model"]),
        ("ml_test_predictions.csv", pb_preds, ["Date", "Store ID", "Product ID"]),
    ]

    print("\n--- Power BI CSV Export Verification ---")
    for fname, frame, pk_cols in exports:
        out_path = POWERBI_DIR / fname
        frame.to_csv(out_path, index=False)

        # Reload check: row count, duplicates on PK, null count
        check_df = pd.read_csv(out_path)
        dup_pk = int(check_df.duplicated(subset=pk_cols).sum())
        if dup_pk > 0:
            raise ValueError(f"Duplicate primary key in {fname}: {dup_pk}")
        total_nulls = int(check_df.isna().sum().sum())
        null_cols = check_df.isna().sum()
        null_detail = {c: int(v) for c, v in null_cols.items() if v > 0}
        size_kb = out_path.stat().st_size / 1024
        print(
            f"  {fname:30s} | {len(check_df):6,} rows x {check_df.shape[1]:2d} cols | "
            f"{size_kb:8.1f} KB | PK dups={dup_pk} | nulls={total_nulls} {null_detail if null_detail else ''}"
        )

    # Relationship key integrity check
    store_keys = set(dim_store["Store ID"])
    prod_keys = set(dim_product["Product ID"])
    date_keys = set(dim_date["Date"])
    sku_keys = set(pb_risk_sum["StoreProductKey"])

    assert set(fact_inv["Store ID"]).issubset(store_keys), "fact_inventory Store ID orphan!"
    assert set(fact_inv["Product ID"]).issubset(prod_keys), "fact_inventory Product ID orphan!"
    assert set(fact_inv["Date"]).issubset(date_keys), "fact_inventory Date orphan!"
    assert set(pb_reorder["StoreProductKey"]) == sku_keys, "SKU key mismatch between risk & reorder!"
    assert set(ml_preds["Date"]).issubset(date_keys), "ml_test_predictions Date orphan!"

    print("\nAll Power BI relationship keys verified with 0 orphan records!")
    print("Note: No .pbix file is created automatically (see reports/powerbi_guide.md).")
    print("Phase 6A completed successfully!")


if __name__ == "__main__":
    main()
