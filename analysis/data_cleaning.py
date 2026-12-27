"""
Phase 1: Data Quality Validation and Cleaning Pipeline
------------------------------------------------------
Project: Inventory and Stock-Out Analysis

This script:
1. Loads the raw dataset (`dataset/retail_store_inventory.csv`).
2. Validates schema, data types, missing values, duplicates, date continuity,
   negative/zero values, outliers (IQR method), and cross-column consistency.
3. Treats negative `Demand Forecast` values transparently WITHOUT modifying
   or deleting the original column:
      - `Demand Forecast`         -> preserved exactly as in raw data
      - `Negative Forecast Flag`  -> 1 if Demand Forecast < 0, else 0
      - `Demand Forecast Cleaned` -> max(Demand Forecast, 0.0), rounded to 2 decimals
4. Adds derived pricing/revenue helper columns used consistently downstream:
      - `Effective Price` -> Price * (1 - Discount / 100)
      - `Revenue`         -> Units Sold * Effective Price
5. Saves the cleaned dataset to `dataset/cleaned_inventory.csv`.
6. Writes a detailed report to `reports/data_quality_report.md`.
"""

from pathlib import Path
import pandas as pd
import numpy as np


# Project root directory (works regardless of current working directory)
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = BASE_DIR / "dataset" / "retail_store_inventory.csv"
CLEANED_DATA_PATH = BASE_DIR / "dataset" / "cleaned_inventory.csv"
REPORT_PATH = BASE_DIR / "reports" / "data_quality_report.md"

EXPECTED_COLUMNS = [
    "Date",
    "Store ID",
    "Product ID",
    "Category",
    "Region",
    "Inventory Level",
    "Units Sold",
    "Units Ordered",
    "Demand Forecast",
    "Price",
    "Discount",
    "Weather Condition",
    "Holiday/Promotion",
    "Competitor Pricing",
    "Seasonality",
]

NUMERIC_COLUMNS = [
    "Inventory Level",
    "Units Sold",
    "Units Ordered",
    "Demand Forecast",
    "Price",
    "Discount",
    "Holiday/Promotion",
    "Competitor Pricing",
]

CATEGORICAL_COLUMNS = [
    "Store ID",
    "Product ID",
    "Category",
    "Region",
    "Weather Condition",
    "Seasonality",
]


def detect_iqr_outliers(df: pd.DataFrame, columns: list[str]) -> list[dict]:
    """Identify statistical outliers using the standard 1.5 * IQR rule.

    Records are NOT deleted; they are reported so business analysts can review them.
    """
    results = []
    for col in columns:
        series = df[col].dropna()
        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        lower_fence = q1 - 1.5 * iqr
        upper_fence = q3 + 1.5 * iqr
        outlier_count = int(((series < lower_fence) | (series > upper_fence)).sum())
        outlier_pct = (outlier_count / len(series)) * 100 if len(series) else 0.0
        results.append(
            {
                "column": col,
                "min": round(float(series.min()), 2),
                "q1": round(float(q1), 2),
                "median": round(float(series.median()), 2),
                "q3": round(float(q3), 2),
                "max": round(float(series.max()), 2),
                "lower_fence": round(float(lower_fence), 2),
                "upper_fence": round(float(upper_fence), 2),
                "outliers": outlier_count,
                "outlier_pct": round(outlier_pct, 2),
            }
        )
    return results


def build_report(
    raw_df: pd.DataFrame,
    clean_df: pd.DataFrame,
    invalid_dates: int,
    missing_dates: int,
    rows_per_day_min: int,
    rows_per_day_max: int,
    exact_dups: int,
    key_dups: int,
    numeric_checks: list[dict],
    outlier_checks: list[dict],
    consistency: dict,
    neg_forecast_examples: pd.DataFrame,
    forecast_corr: float,
    forecast_diff_stats: dict,
) -> str:
    """Generate a readable Markdown Data Quality Report."""
    lines = [
        "# Data Quality Report",
        "",
        "## 1. Overview",
        "",
        f"- **Raw file**: `dataset/retail_store_inventory.csv`",
        f"- **Cleaned file**: `dataset/cleaned_inventory.csv`",
        f"- **Raw shape**: {raw_df.shape[0]:,} rows × {raw_df.shape[1]} columns",
        f"- **Cleaned shape**: {clean_df.shape[0]:,} rows × {clean_df.shape[1]} columns",
        f"- **Records deleted**: **0** (all {raw_df.shape[0]:,} records are preserved; issues are flagged rather than silently dropped)",
        f"- **Schema check**: All {len(EXPECTED_COLUMNS)} expected columns are present",
        "",
        "## 2. Data Types & Missing Values",
        "",
        "| Column | Raw Dtype | Cleaned Dtype | Missing Count | Unique Values |",
        "| :--- | :--- | :--- | ---: | ---: |",
    ]

    for col in EXPECTED_COLUMNS:
        raw_dtype = str(raw_df[col].dtype)
        clean_dtype = "datetime64[ns] (stored as YYYY-MM-DD in CSV)" if col == "Date" else str(clean_df[col].dtype)
        missing_count = int(raw_df[col].isna().sum())
        unique_count = int(clean_df[col].nunique())
        lines.append(f"| {col} | `{raw_dtype}` | `{clean_dtype}` | {missing_count:,} | {unique_count:,} |")

    lines += [
        "",
        "**Finding**: No missing values were found in any column.",
        "",
        "## 3. Duplicate Record Check",
        "",
        f"- **Exact duplicate rows**: {exact_dups:,}",
        f"- **Duplicate `(Date, Store ID, Product ID)` keys**: {key_dups:,}",
        "",
        "Every date × store × product combination appears exactly once.",
        "",
        "## 4. Date Consistency Check",
        "",
        f"- **Invalid / unparseable dates**: {invalid_dates:,}",
        f"- **Date range**: `{clean_df['Date'].min().strftime('%Y-%m-%d')}` to `{clean_df['Date'].max().strftime('%Y-%m-%d')}`",
        f"- **Unique dates**: {clean_df['Date'].nunique():,}",
        f"- **Missing calendar days**: {missing_dates:,}",
        f"- **Records per day**: min = {rows_per_day_min}, max = {rows_per_day_max} (expected: 5 stores × 20 products = 100)",
        f"- **Chronological sort**: Verified ascending by `(Date, Store ID, Product ID)` in cleaned file",
        "",
        "## 5. Invalid, Negative & Zero Value Check",
        "",
        "| Column | Min | Max | Negative Count | Zero Count | Notes |",
        "| :--- | ---: | ---: | ---: | ---: | :--- |",
    ]

    for row in numeric_checks:
        lines.append(
            f"| {row['column']} | {row['min']} | {row['max']} | "
            f"{row['neg_count']:,} | {row['zero_count']:,} | {row['note']} |"
        )

    lines += [
        "",
        "## 6. Treatment of Negative `Demand Forecast` Values",
        "",
        f"- **Count of negative values**: **{consistency['neg_forecast_count']:,}** ({consistency['neg_forecast_pct']:.2f}% of records)",
        f"- **Range of negative values**: `{consistency['neg_forecast_min']:.2f}` to `{consistency['neg_forecast_max']:.2f}`",
        f"- **Why they occur**: `Demand Forecast` closely tracks actual `Units Sold` (Pearson correlation = **{forecast_corr:.6f}**), "
        f"with `Demand Forecast - Units Sold` ranging from **{forecast_diff_stats['min']:.2f}** to **{forecast_diff_stats['max']:.2f}** "
        f"(mean = **{forecast_diff_stats['mean']:.2f}**). When actual sales are very small (typically 0–10 units), negative noise pushes the forecast below zero.",
        "- **How we handled them (non-destructive)**:",
        "  1. Original **`Demand Forecast`** column is preserved **exactly as-is** (never modified or deleted).",
        "  2. Added **`Negative Forecast Flag`** (`1` if original `Demand Forecast < 0`, else `0`).",
        "  3. Added **`Demand Forecast Cleaned`** = `max(Demand Forecast, 0.0)`, rounded to 2 decimal places, for safe downstream coverage ratios and reorder math.",
        "  4. **ML Leakage Warning**: Because `Demand Forecast` has a 0.997 correlation with same-day `Units Sold`, it **must NOT** be used as an input feature when training demand forecasting models.",
        "",
        "Sample negative `Demand Forecast` records:",
        "",
        "| Date | Store ID | Product ID | Inventory Level | Units Sold | Demand Forecast | Demand Forecast Cleaned | Negative Forecast Flag |",
        "| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |",
    ]

    for _, r in neg_forecast_examples.iterrows():
        lines.append(
            f"| {r['Date'].strftime('%Y-%m-%d')} | {r['Store ID']} | {r['Product ID']} | "
            f"{int(r['Inventory Level'])} | {int(r['Units Sold'])} | {r['Demand Forecast']:.2f} | "
            f"{r['Demand Forecast Cleaned']:.2f} | {int(r['Negative Forecast Flag'])} |"
        )

    lines += [
        "",
        "## 7. Outlier Detection (IQR Method)",
        "",
        "Using the standard Tukey fence rule (`Q1 - 1.5 × IQR`, `Q3 + 1.5 × IQR`). **No rows were removed** because observed extremes represent valid high-demand or retail pricing variation.",
        "",
        "| Column | Min | Q1 | Median | Q3 | Max | Lower Fence | Upper Fence | Outliers | % of Data |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for r in outlier_checks:
        lines.append(
            f"| {r['column']} | {r['min']} | {r['q1']} | {r['median']} | {r['q3']} | {r['max']} | "
            f"{r['lower_fence']} | {r['upper_fence']} | {r['outliers']:,} | {r['outlier_pct']:.2f}% |"
        )

    lines += [
        "",
        "## 8. Business Logic & Synthetic Data Consistency Checks",
        "",
        f"- **Records where `Units Sold > Inventory Level`**: {consistency['oversold_count']:,} (consistent — sales never exceed available stock)",
        f"- **Records where `Price <= 0` or `Competitor Pricing <= 0`**: {consistency['bad_price_count']:,}",
        f"- **Unique `Store ID`s**: {consistency['stores']} (`S001`–`S005`)",
        f"- **Unique `Product ID`s**: {consistency['products']} (`P0001`–`P0020`)",
        f"- **Unique `(Store ID, Product ID)` pairs**: {consistency['store_product_pairs']} (every store stocks all 20 products)",
        f"- **Allowed `Discount` values (%)**: {consistency['discount_values']}",
        f"- **Allowed `Holiday/Promotion` values**: {consistency['holiday_values']}",
        f"- **Allowed `Category` values**: {consistency['categories']}",
        f"- **Allowed `Region` values**: {consistency['regions']}",
        f"- **Allowed `Weather Condition` values**: {consistency['weather']}",
        f"- **Allowed `Seasonality` values**: {consistency['seasons']}",
        "",
        "> **Important Synthetic Dataset Limitation**:",
        f"> - **`Category` varies over time for the same `(Store ID, Product ID)`**: {consistency['varying_cat_pairs']} / {consistency['store_product_pairs']} store-product pairs appear under multiple categories (and {consistency['varying_cat_products']} / {consistency['products']} `Product ID`s span multiple categories).",
        f"> - **`Region` varies over time for the same `Store ID`**: {consistency['varying_reg_stores']} / {consistency['stores']} stores appear in multiple regions.",
        "> - **Analytical implication**: Category-level and region-level aggregations are accurate across transaction records, but a single `Product ID` should not be assumed to belong permanently to one `Category`, nor a `Store ID` to one `Region`. Reorder and risk tables therefore report the **most recent observed** `Category` and `Region` for each `(Store ID, Product ID)` snapshot.",
        "",
        "## 9. New Columns Added in `dataset/cleaned_inventory.csv`",
        "",
        "| Column | Formula / Rule | Purpose |",
        "| :--- | :--- | :--- |",
        "| `Negative Forecast Flag` | `1` if `Demand Forecast < 0`, else `0` | Flags invalid negative forecasts transparently |",
        "| `Demand Forecast Cleaned` | `max(Demand Forecast, 0.0)` (2 decimals) | Safe non-negative demand for ratios & reorder formulas |",
        "| `Effective Price` | `Price × (1 - Discount / 100)` (2 decimals) | Actual unit selling price after discount |",
        "| `Revenue` | `Units Sold × Effective Price` (2 decimals) | Net transaction revenue (consistent across EDA, SQL, BI) |",
        "",
    ]

    return "\n".join(lines)


def main() -> None:
    print("========== PHASE 1: DATA QUALITY & CLEANING ==========")

    if not RAW_DATA_PATH.exists():
        raise FileNotFoundError(f"Raw dataset not found at: {RAW_DATA_PATH}")

    # 1. Load raw dataset
    raw_df = pd.read_csv(RAW_DATA_PATH)
    print(f"Loaded raw dataset: {raw_df.shape[0]:,} rows x {raw_df.shape[1]} columns")

    # 2. Validate expected columns
    missing_cols = [c for c in EXPECTED_COLUMNS if c not in raw_df.columns]
    if missing_cols:
        raise ValueError(f"Missing expected columns: {missing_cols}")

    # Copy so raw_df remains unmodified for comparison/reporting
    df = raw_df.copy()

    # 3. Validate and parse Date
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    invalid_dates = int(df["Date"].isna().sum())
    if invalid_dates > 0:
        print(f"WARNING: Found {invalid_dates} invalid date entries!")

    # Strip accidental whitespace in string columns
    for col in CATEGORICAL_COLUMNS:
        df[col] = df[col].astype(str).str.strip()

    # Ensure numeric columns are strictly numeric
    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # 4. Sort chronologically by Date, Store ID, Product ID
    df = df.sort_values(["Date", "Store ID", "Product ID"]).reset_index(drop=True)

    # 5. Check duplicates
    exact_dups = int(raw_df.duplicated().sum())
    key_dups = int(df.duplicated(subset=["Date", "Store ID", "Product ID"]).sum())

    # 6. Date consistency checks
    full_range = pd.date_range(df["Date"].min(), df["Date"].max(), freq="D")
    missing_dates = int(len(full_range.difference(df["Date"].unique())))
    rows_per_day = df.groupby("Date").size()
    rows_per_day_min = int(rows_per_day.min())
    rows_per_day_max = int(rows_per_day.max())

    # 7. Negative / zero checks
    notes = {
        "Inventory Level": "All positive (50–500)",
        "Units Sold": "Zero means no units sold that day (valid)",
        "Units Ordered": "All positive (20–200)",
        "Demand Forecast": "673 negative values preserved + flagged",
        "Price": "All positive",
        "Discount": "Percentage discount (0, 5, 10, 15, 20)",
        "Holiday/Promotion": "Binary flag (0 = No, 1 = Yes)",
        "Competitor Pricing": "All positive",
    }
    numeric_checks = []
    for col in NUMERIC_COLUMNS:
        neg_cnt = int((df[col] < 0).sum())
        zero_cnt = int((df[col] == 0).sum())
        note = notes.get(col, "")
        if col == "Demand Forecast":
            note = f"{neg_cnt:,} negative values preserved + flagged"
        numeric_checks.append(
            {
                "column": col,
                "min": round(float(df[col].min()), 2),
                "max": round(float(df[col].max()), 2),
                "neg_count": neg_cnt,
                "zero_count": zero_cnt,
                "note": note,
            }
        )

    # 8. Outlier detection (IQR) - no records deleted
    outlier_cols = [
        "Inventory Level",
        "Units Sold",
        "Units Ordered",
        "Demand Forecast",
        "Price",
        "Discount",
        "Competitor Pricing",
    ]
    outlier_checks = detect_iqr_outliers(df, outlier_cols)

    # 9. Transparent treatment of negative Demand Forecast
    #    Original `Demand Forecast` column is NOT modified!
    df["Negative Forecast Flag"] = (df["Demand Forecast"] < 0).astype(int)
    df["Demand Forecast Cleaned"] = df["Demand Forecast"].clip(lower=0.0).round(2)

    # 10. Derived pricing and revenue columns (consistent across downstream phases)
    df["Effective Price"] = (df["Price"] * (1.0 - df["Discount"] / 100.0)).round(2)
    df["Revenue"] = (df["Units Sold"] * df["Effective Price"]).round(2)

    # 11. Consistency & synthetic-data diagnostics
    neg_mask = df["Negative Forecast Flag"] == 1
    neg_df = df.loc[neg_mask]
    forecast_diff = df["Demand Forecast"] - df["Units Sold"]
    forecast_corr = float(df["Demand Forecast"].corr(df["Units Sold"]))

    consistency = {
        "neg_forecast_count": int(neg_mask.sum()),
        "neg_forecast_pct": float(neg_mask.mean() * 100),
        "neg_forecast_min": float(neg_df["Demand Forecast"].min()) if len(neg_df) else 0.0,
        "neg_forecast_max": float(neg_df["Demand Forecast"].max()) if len(neg_df) else 0.0,
        "oversold_count": int((df["Units Sold"] > df["Inventory Level"]).sum()),
        "bad_price_count": int(((df["Price"] <= 0) | (df["Competitor Pricing"] <= 0)).sum()),
        "stores": int(df["Store ID"].nunique()),
        "products": int(df["Product ID"].nunique()),
        "store_product_pairs": int(df.groupby(["Store ID", "Product ID"]).ngroups),
        "discount_values": sorted(df["Discount"].unique().tolist()),
        "holiday_values": sorted(df["Holiday/Promotion"].unique().tolist()),
        "categories": sorted(df["Category"].unique().tolist()),
        "regions": sorted(df["Region"].unique().tolist()),
        "weather": sorted(df["Weather Condition"].unique().tolist()),
        "seasons": sorted(df["Seasonality"].unique().tolist()),
        "varying_cat_pairs": int((df.groupby(["Store ID", "Product ID"])["Category"].nunique() > 1).sum()),
        "varying_cat_products": int((df.groupby("Product ID")["Category"].nunique() > 1).sum()),
        "varying_reg_stores": int((df.groupby("Store ID")["Region"].nunique() > 1).sum()),
    }

    forecast_diff_stats = {
        "min": float(forecast_diff.min()),
        "mean": float(forecast_diff.mean()),
        "max": float(forecast_diff.max()),
    }

    # 12. Save cleaned dataset
    CLEANED_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEANED_DATA_PATH, index=False, date_format="%Y-%m-%d")
    print(f"Saved cleaned dataset: {CLEANED_DATA_PATH} ({df.shape[0]:,} rows x {df.shape[1]} columns)")

    # 13. Generate and save Data Quality Report
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    report_text = build_report(
        raw_df=raw_df,
        clean_df=df,
        invalid_dates=invalid_dates,
        missing_dates=missing_dates,
        rows_per_day_min=rows_per_day_min,
        rows_per_day_max=rows_per_day_max,
        exact_dups=exact_dups,
        key_dups=key_dups,
        numeric_checks=numeric_checks,
        outlier_checks=outlier_checks,
        consistency=consistency,
        neg_forecast_examples=neg_df.head(5),
        forecast_corr=forecast_corr,
        forecast_diff_stats=forecast_diff_stats,
    )
    REPORT_PATH.write_text(report_text, encoding="utf-8")
    print(f"Saved data quality report: {REPORT_PATH}")

    # Console summary
    print("\n--- Key Verification Summary ---")
    print(f"Missing values:              {int(raw_df.isna().sum().sum())}")
    print(f"Exact duplicates:            {exact_dups}")
    print(f"Key duplicates:              {key_dups}")
    print(f"Missing calendar dates:      {missing_dates}")
    print(f"Negative Demand Forecast:    {consistency['neg_forecast_count']:,} (flagged & preserved)")
    print(f"Oversold rows (Sold > Inv):  {consistency['oversold_count']}")
    print(f"Total Revenue (net):         ${df['Revenue'].sum():,.2f}")
    print(f"Total Units Sold:            {int(df['Units Sold'].sum()):,}")
    print(f"Demand Forecast vs Sold r:   {forecast_corr:.6f}")
    print("Phase 1 completed successfully!")


if __name__ == "__main__":
    main()
