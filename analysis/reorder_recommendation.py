"""
Phase 3B: Intelligent Reorder Recommendation Engine
---------------------------------------------------
Project: Inventory and Stock-Out Analysis

Generates reorder recommendations for ALL 100 unique `Store ID + Product ID` pairs
at the latest snapshot date (`2024-01-01`).

CONFIGURABLE PROJECT ASSUMPTIONS (NOT ACTUAL SUPPLIER DATA):
- LEAD_TIME_DAYS = 7        (Assumed supplier replenishment lead time in days)
- SERVICE_LEVEL_Z = 1.65    (Assumed ~95% one-sided cycle service level z-score)
- HISTORY_WINDOW_DAYS = 30  (30 calendar days strictly BEFORE the latest snapshot date)

Formulas (all output quantities rounded to 2 decimal places):
- Avg Daily Demand = 30-day historical mean of `Units Sold` per (Store ID, Product ID)
- Daily Sales Std  = 30-day historical sample std (ddof=1) of `Units Sold` per (Store ID, Product ID)
- Safety Stock     = SERVICE_LEVEL_Z * Daily Sales Std * sqrt(LEAD_TIME_DAYS)
- Reorder Point    = (Avg Daily Demand * LEAD_TIME_DAYS) + Safety Stock
- Reorder Quantity = max(Reorder Point - Current Inventory, 0.0)
- Inventory Coverage Days = Current Inventory / Avg Daily Demand (NaN if Avg Daily Demand == 0)

Important:
- `Stock-Out Risk` (historical risk frequency) is kept SEPARATE from
  `Reorder Priority` (current inventory vs calculated Reorder Point).
- Zero-reorder pairs are KEPT so business teams see the full 100-SKU portfolio.
"""

from pathlib import Path
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# ======================================================================
# CONFIGURABLE ASSUMPTIONS (NOT ACTUAL SUPPLIER DATA — DISCLOSE CLEARLY)
# ======================================================================
LEAD_TIME_DAYS = 7
SERVICE_LEVEL_Z = 1.65  # ~95% cycle service level (standard normal z-value)
HISTORY_WINDOW_DAYS = 30

# Paths relative to project root
BASE_DIR = Path(__file__).resolve().parent.parent
CLEANED_DATA_PATH = BASE_DIR / "dataset" / "cleaned_inventory.csv"
RISK_SUMMARY_PATH = BASE_DIR / "dataset" / "stockout_high_risk_summary.csv"
OUTPUT_CSV_PATH = BASE_DIR / "dataset" / "reorder_recommendations.csv"
REPORT_PATH = BASE_DIR / "reports" / "reorder_report.md"
FIGURES_DIR = BASE_DIR / "reports" / "figures"

PRIORITY_ORDER = ["Critical", "Urgent", "Moderate", "Normal"]
PRIORITY_COLORS = {
    "Critical": "#B91C1C",
    "Urgent": "#E07A5F",
    "Moderate": "#F0AD4E",
    "Normal": "#3D9970",
}


def apply_style() -> None:
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.titlesize": 13.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 11,
            "savefig.dpi": 180,
            "font.family": "DejaVu Sans",
        }
    )


def assign_priority_and_status(row: pd.Series) -> tuple[str, str]:
    """Classify Reorder Priority strictly relative to Safety Stock & Reorder Point."""
    inv = row["Current Inventory"]
    ss = row["Safety Stock"]
    rop = row["Reorder Point"]

    if inv <= ss:
        return "Critical", "Below Safety Stock"
    elif inv <= rop:
        return "Urgent", "Below Reorder Point"
    elif inv <= 1.25 * rop:
        return "Moderate", "Near Reorder Point"
    else:
        return "Normal", "Sufficient Stock"


def main() -> None:
    print("========== PHASE 3B: REORDER RECOMMENDATION ENGINE ==========")
    print(f"ASSUMPTIONS: LEAD_TIME_DAYS={LEAD_TIME_DAYS}, SERVICE_LEVEL_Z={SERVICE_LEVEL_Z}, HISTORY_WINDOW_DAYS={HISTORY_WINDOW_DAYS}")
    print("(These are configurable project assumptions, NOT actual supplier data.)\n")

    apply_style()

    if not CLEANED_DATA_PATH.exists():
        raise FileNotFoundError(f"Cleaned dataset not found: {CLEANED_DATA_PATH}. Run Phase 1 first.")
    if not RISK_SUMMARY_PATH.exists():
        raise FileNotFoundError(f"Stock-out summary not found: {RISK_SUMMARY_PATH}. Run Phase 3A first.")

    df = pd.read_csv(CLEANED_DATA_PATH)
    df["Date"] = pd.to_datetime(df["Date"])
    risk_summary = pd.read_csv(RISK_SUMMARY_PATH)

    # 1. Identify latest snapshot date (2024-01-01)
    latest_date = df["Date"].max()
    latest_df = df[df["Date"] == latest_date].copy()
    print(f"Latest snapshot date: {latest_date.strftime('%Y-%m-%d')} ({len(latest_df)} rows)")

    # Verify exactly 100 unique pairs, no duplicates
    dup_pairs = int(latest_df.duplicated(subset=["Store ID", "Product ID"]).sum())
    if dup_pairs > 0:
        raise ValueError(f"Found {dup_pairs} duplicate Store ID + Product ID pairs on {latest_date}!")

    # 2. Strictly historical 30-day window BEFORE latest_date (NO future/snapshot leakage)
    window_end = latest_date - pd.Timedelta(days=1)
    window_start = latest_date - pd.Timedelta(days=HISTORY_WINDOW_DAYS)
    hist_df = df[(df["Date"] >= window_start) & (df["Date"] <= window_end)].copy()
    print(f"30-day history window: {window_start.strftime('%Y-%m-%d')} to {window_end.strftime('%Y-%m-%d')} ({len(hist_df):,} rows)")

    # Check per-pair observation counts
    pair_day_counts = hist_df.groupby(["Store ID", "Product ID"])["Date"].nunique()
    min_days = int(pair_day_counts.min())
    max_days = int(pair_day_counts.max())
    print(f"Days per (Store ID, Product ID) in history window: min={min_days}, max={max_days}")

    velocity = (
        hist_df.groupby(["Store ID", "Product ID"], as_index=False)
        .agg(
            History_Days=("Date", "nunique"),
            Avg_Daily_Sales_30d=("Units Sold", "mean"),
            Std_Daily_Sales_30d=("Units Sold", lambda s: s.std(ddof=1)),
        )
    )
    velocity["Std_Daily_Sales_30d"] = velocity["Std_Daily_Sales_30d"].fillna(0.0)

    # 3. Merge latest snapshot with historical velocity & separate historical Stock-Out Risk
    merged = latest_df[
        [
            "Date",
            "Store ID",
            "Product ID",
            "Category",
            "Region",
            "Inventory Level",
            "Units Sold",
            "Demand Forecast Cleaned",
        ]
    ].rename(
        columns={
            "Date": "Snapshot Date",
            "Category": "Latest Category",
            "Region": "Latest Region",
            "Inventory Level": "Current Inventory",
            "Units Sold": "Latest Day Units Sold",
            "Demand Forecast Cleaned": "Latest Demand Forecast",
        }
    )
    merged = merged.merge(velocity, on=["Store ID", "Product ID"], how="left")
    merged = merged.merge(
        risk_summary[["Store ID", "Product ID", "High Risk Days", "High Risk %", "Latest Risk Tier"]].rename(
            columns={
                "High Risk Days": "Hist High Risk Days",
                "High Risk %": "Hist High Risk %",
                "Latest Risk Tier": "Historical Risk Tier",
            }
        ),
        on=["Store ID", "Product ID"],
        how="left",
    )

    # 4. Calculate Safety Stock, Reorder Point, Reorder Quantity (all rounded to 2 decimals)
    #    Note: Store rounded velocity metrics; calculate Safety Stock & Reorder Point
    #    using rounded components so every row in the CSV can be verified by hand.
    merged["Avg Daily Demand (30d)"] = merged["Avg_Daily_Sales_30d"].round(2)
    merged["Daily Sales Std (30d)"] = merged["Std_Daily_Sales_30d"].round(2)

    merged["Safety Stock"] = (
        SERVICE_LEVEL_Z * merged["Daily Sales Std (30d)"] * np.sqrt(LEAD_TIME_DAYS)
    ).round(2)

    merged["Reorder Point"] = (
        (merged["Avg Daily Demand (30d)"] * LEAD_TIME_DAYS) + merged["Safety Stock"]
    ).round(2)

    merged["Recommended Reorder Quantity"] = (
        (merged["Reorder Point"] - merged["Current Inventory"]).clip(lower=0.0).round(2)
    )

    # Coverage in days based on 30-day average daily demand (NaN if demand == 0)
    merged["Inventory Coverage (Days)"] = np.where(
        merged["Avg Daily Demand (30d)"] > 0,
        (merged["Current Inventory"] / merged["Avg Daily Demand (30d)"]).round(2),
        np.nan,
    )

    # 5. Reorder Priority & Inventory Status (strictly relative to Reorder Point & Safety Stock)
    priorities_statuses = merged.apply(assign_priority_and_status, axis=1)
    merged["Reorder Priority"] = [p for p, _ in priorities_statuses]
    merged["Inventory Status"] = [s for _, s in priorities_statuses]

    # Record explicit assumption columns for downstream SQL/BI/auditability
    merged["Assumed Lead Time (Days)"] = LEAD_TIME_DAYS
    merged["Assumed Service Level Z"] = SERVICE_LEVEL_Z

    # Keep clean, logical column order — ALL 100 pairs retained (including 0 reorder!)
    output_cols = [
        "Snapshot Date",
        "Store ID",
        "Product ID",
        "Latest Category",
        "Latest Region",
        "Current Inventory",
        "Latest Demand Forecast",
        "Latest Day Units Sold",
        "History_Days",
        "Avg Daily Demand (30d)",
        "Daily Sales Std (30d)",
        "Inventory Coverage (Days)",
        "Safety Stock",
        "Reorder Point",
        "Recommended Reorder Quantity",
        "Reorder Priority",
        "Inventory Status",
        "Hist High Risk Days",
        "Hist High Risk %",
        "Historical Risk Tier",
        "Assumed Lead Time (Days)",
        "Assumed Service Level Z",
    ]
    result = merged[output_cols].rename(columns={"History_Days": "Velocity Window Days"})

    # Sort by priority urgency, then largest reorder quantity
    priority_rank = {p: i for i, p in enumerate(PRIORITY_ORDER)}
    result["_rank"] = result["Reorder Priority"].map(priority_rank)
    result = (
        result.sort_values(["_rank", "Recommended Reorder Quantity", "Store ID", "Product ID"], ascending=[True, False, True, True])
        .drop(columns=["_rank"])
        .reset_index(drop=True)
    )

    # 6. Strict verification assertions
    assert len(result) == 100, f"Expected 100 store-product pairs, got {len(result)}"
    assert result.duplicated(subset=["Store ID", "Product ID"]).sum() == 0, "Duplicate pairs detected!"
    assert (result["Recommended Reorder Quantity"] < 0).sum() == 0, "Negative reorder quantity detected!"
    assert (result["Safety Stock"] < 0).sum() == 0, "Negative safety stock detected!"
    assert (result["Reorder Point"] < 0).sum() == 0, "Negative reorder point detected!"
    assert (result["Inventory Coverage (Days)"].dropna() < 0).sum() == 0, "Negative coverage days detected!"

    # Save CSV
    OUTPUT_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUTPUT_CSV_PATH, index=False, date_format="%Y-%m-%d")
    print(f"Saved reorder recommendations: {OUTPUT_CSV_PATH} ({len(result)} unique pairs)")

    # ------------------------------------------------------------------
    # Chart 13: Reorder Priority Summary + Top 15 Reorder Quantities
    # ------------------------------------------------------------------
    priority_counts = result["Reorder Priority"].value_counts().reindex(PRIORITY_ORDER, fill_value=0)
    top15 = result.head(15).copy()
    top15["SKU"] = top15["Store ID"] + " - " + top15["Product ID"]
    top15_plot = top15.sort_values("Recommended Reorder Quantity", ascending=True)

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.8), gridspec_kw={"width_ratios": [1, 1.55]})
    fig.suptitle("Reorder Recommendation Overview (Latest Snapshot: 2024-01-01)", fontsize=14.5, fontweight="bold", y=1.02)

    bars = axes[0].bar(
        priority_counts.index,
        priority_counts.values,
        color=[PRIORITY_COLORS[k] for k in priority_counts.index],
        width=0.6,
    )
    axes[0].set_title("Store-Product Pairs by Reorder Priority")
    axes[0].set_ylabel("Number of Store-Product Pairs (Total = 100)")
    axes[0].set_ylim(0, priority_counts.max() * 1.18)
    for bar, cnt in zip(bars, priority_counts.values):
        axes[0].text(bar.get_x() + bar.get_width() / 2, cnt + priority_counts.max() * 0.02, f"{cnt}", ha="center", fontsize=10, fontweight="bold")

    bar_colors = [PRIORITY_COLORS[p] for p in top15_plot["Reorder Priority"]]
    hbars = axes[1].barh(top15_plot["SKU"], top15_plot["Recommended Reorder Quantity"], color=bar_colors, height=0.68)
    axes[1].set_title("Top 15 Pairs by Recommended Reorder Quantity")
    axes[1].set_xlabel("Recommended Reorder Quantity (Units)")
    axes[1].set_xlim(0, top15_plot["Recommended Reorder Quantity"].max() * 1.18)
    for bar, val in zip(hbars, top15_plot["Recommended Reorder Quantity"]):
        axes[1].text(val + top15_plot["Recommended Reorder Quantity"].max() * 0.015, bar.get_y() + bar.get_height() / 2, f"{val:,.0f}", va="center", fontsize=8.5, fontweight="bold")

    fig.text(
        0.5,
        -0.04,
        f"Assumptions (NOT actual supplier data): Lead Time = {LEAD_TIME_DAYS} days | Service Level Z = {SERVICE_LEVEL_Z} (~95%) | Velocity Window = 30 prior days ({window_start.strftime('%Y-%m-%d')} to {window_end.strftime('%Y-%m-%d')}).",
        ha="center",
        fontsize=8.3,
        style="italic",
        color="#64748B",
    )
    for ax in axes:
        sns.despine(ax=ax)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    chart_path = FIGURES_DIR / "13_reorder_recommendations.png"
    fig.savefig(chart_path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # ------------------------------------------------------------------
    # Markdown Report
    # ------------------------------------------------------------------
    total_reorder_units = float(result["Recommended Reorder Quantity"].sum())
    pairs_needing_reorder = int((result["Recommended Reorder Quantity"] > 0).sum())
    zero_reorder_pairs = int((result["Recommended Reorder Quantity"] == 0).sum())

    store_reorder = (
        result.groupby("Store ID")
        .agg(
            Pairs=("Product ID", "count"),
            Reorder_Required=("Recommended Reorder Quantity", lambda s: int((s > 0).sum())),
            Total_Reorder_Qty=("Recommended Reorder Quantity", "sum"),
            Avg_Coverage_Days=("Inventory Coverage (Days)", "mean"),
        )
        .reset_index()
    )

    lines = [
        "# Reorder Recommendation Report",
        "",
        "> **Assumption Disclosure (Important)**: Supplier lead times and service-level SLAs are **NOT** present in the raw dataset. "
        f"This engine uses configurable project assumptions: **`LEAD_TIME_DAYS = {LEAD_TIME_DAYS}`** and **`SERVICE_LEVEL_Z = {SERVICE_LEVEL_Z}`** (~95% cycle service level). "
        "Do **not** interpret these as actual supplier contracts or lead times.",
        "",
        "## 1. Calculation Methodology",
        "",
        f"- **Snapshot date**: `{latest_date.strftime('%Y-%m-%d')}` (all **100** unique `Store ID + Product ID` pairs included, including zero-reorder pairs)",
        f"- **Historical velocity window**: `{window_start.strftime('%Y-%m-%d')}` to `{window_end.strftime('%Y-%m-%d')}` (**{HISTORY_WINDOW_DAYS} calendar days strictly before snapshot date** — zero future leakage)",
        "- **Formulas** (all quantities rounded to 2 decimal places):",
        "  - `Safety Stock = 1.65 × Daily Sales Std (30d) × sqrt(7)`",
        "  - `Reorder Point = (Avg Daily Demand (30d) × 7) + Safety Stock`",
        "  - `Recommended Reorder Quantity = max(Reorder Point - Current Inventory, 0)`",
        "  - `Inventory Coverage (Days) = Current Inventory / Avg Daily Demand (30d)` (`NaN` if avg demand = 0)",
        "- **Why `Stock-Out Risk` and `Reorder Priority` are kept separate**:",
        "  - **`Historical Risk Tier` / `Hist High Risk Days`**: Past frequency of daily shortages over 2022–2024.",
        "  - **`Reorder Priority`**: Current action urgency comparing `Current Inventory` against `Safety Stock` and `Reorder Point`.",
        "",
        "## 2. Portfolio Summary (100 Store-Product Pairs)",
        "",
        f"- **Total pairs evaluated**: **{len(result)}** (0 duplicates)",
        f"- **Pairs requiring reorder (`Qty > 0`)**: **{pairs_needing_reorder}**",
        f"- **Pairs with zero reorder needed (`Qty = 0`)**: **{zero_reorder_pairs}** (retained in CSV)",
        f"- **Total recommended reorder units**: **{total_reorder_units:,.2f}**",
        f"- **Average safety stock**: **{result['Safety Stock'].mean():,.2f} units**",
        f"- **Average reorder point**: **{result['Reorder Point'].mean():,.2f} units**",
        "",
        "| Reorder Priority | Rule | Pairs | Total Reorder Units |",
        "| :--- | :--- | ---: | ---: |",
    ]
    rules = {
        "Critical": "Inventory ≤ Safety Stock",
        "Urgent": "Safety Stock < Inventory ≤ Reorder Point",
        "Moderate": "Reorder Point < Inventory ≤ 1.25 × Reorder Point",
        "Normal": "Inventory > 1.25 × Reorder Point",
    }
    for p in PRIORITY_ORDER:
        sub = result[result["Reorder Priority"] == p]
        lines.append(f"| {p} | {rules[p]} | {len(sub)} | {sub['Recommended Reorder Quantity'].sum():,.2f} |")

    lines += [
        "",
        "## 3. Store-Level Reorder Summary",
        "",
        "| Store ID | Total Pairs | Pairs Needing Reorder | Total Reorder Qty | Avg Coverage (Days) |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ]
    for _, r in store_reorder.iterrows():
        lines.append(
            f"| {r['Store ID']} | {int(r['Pairs'])} | {int(r['Reorder_Required'])} | "
            f"{r['Total_Reorder_Qty']:,.2f} | {r['Avg_Coverage_Days']:.2f} |"
        )

    lines += [
        "",
        "## 4. Top 15 Highest-Priority Reorder Recommendations",
        "",
        "| Store ID | Product ID | Inv | Avg 30d | Std 30d | Safety Stock | Reorder Pt | Reorder Qty | Priority | Coverage (d) |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- | ---: |",
    ]
    for _, r in top15.iterrows():
        cov_str = f"{r['Inventory Coverage (Days)']:.2f}" if pd.notna(r["Inventory Coverage (Days)"]) else "N/A"
        lines.append(
            f"| {r['Store ID']} | {r['Product ID']} | {int(r['Current Inventory'])} | "
            f"{r['Avg Daily Demand (30d)']:.2f} | {r['Daily Sales Std (30d)']:.2f} | "
            f"{r['Safety Stock']:.2f} | {r['Reorder Point']:.2f} | "
            f"{r['Recommended Reorder Quantity']:.2f} | {r['Reorder Priority']} | {cov_str} |"
        )

    lines += [
        "",
        "## 5. Outputs Generated",
        "",
        "- `dataset/reorder_recommendations.csv` (all 100 unique `Store ID + Product ID` pairs)",
        "- `reports/figures/13_reorder_recommendations.png`",
        "",
        "> **Business Note**: With a 7-day assumed lead time and 95% service level, average Reorder Points are much higher than a single day's forecast (mean **> 1,000 units** vs daily inventory capped at **500 units** in this synthetic dataset). In a real retail operation, you would either source faster local replenishment (shorter lead time) or raise maximum shelf/warehouse capacity to avoid recurring stock-outs.",
        "",
    ]

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")

    # Console verification summary
    print("\n--- Verification Summary ---")
    print(f"  Unique pairs:             {len(result)} (duplicates: 0)")
    print(f"  Pairs needing reorder:    {pairs_needing_reorder}")
    print(f"  Zero-reorder pairs kept:  {zero_reorder_pairs}")
    print(f"  Total reorder units:      {total_reorder_units:,.2f}")
    print(f"  Priority breakdown:       {priority_counts.to_dict()}")
    print(f"  Min Safety Stock / ROP:   {result['Safety Stock'].min():.2f} / {result['Reorder Point'].min():.2f}")
    print(f"  Min Reorder Quantity:     {result['Recommended Reorder Quantity'].min():.2f}")
    print(f"  Saved chart:              {chart_path}")
    print(f"  Saved report:             {REPORT_PATH}")
    print("Phase 3B completed successfully!")


if __name__ == "__main__":
    main()
