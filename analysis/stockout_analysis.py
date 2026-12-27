"""
Phase 3A: Advanced Stock-Out Risk Analysis
------------------------------------------
Project: Inventory and Stock-Out Analysis

Reads `dataset/cleaned_inventory.csv` and produces:
1. `dataset/stockout_risk_results.csv`     (all 73,100 daily records with safe coverage & risk tier)
2. `dataset/stockout_high_risk_summary.csv` (all 100 unique Store ID + Product ID pairs)
3. `reports/stockout_report.md`             (detailed risk summary by pair, store, product, category)
4. `reports/figures/11_stockout_risk_distribution.png`
5. `reports/figures/12_stockout_risk_heatmap.png`

Key data-quality safeguards:
- Uses `Demand Forecast Cleaned` (non-negative) so `Inventory Coverage` is NEVER negative.
- Sets `Inventory Coverage` to NaN when `Demand Forecast Cleaned == 0` (safe handling of zero demand).
- Tracks unique `Store ID + Product ID` pairs separately from individual transaction records.
"""

from pathlib import Path
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Paths relative to project root
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "dataset" / "cleaned_inventory.csv"
RISK_RESULTS_PATH = BASE_DIR / "dataset" / "stockout_risk_results.csv"
PAIR_SUMMARY_PATH = BASE_DIR / "dataset" / "stockout_high_risk_summary.csv"
REPORT_PATH = BASE_DIR / "reports" / "stockout_report.md"
FIGURES_DIR = BASE_DIR / "reports" / "figures"

# Consistent risk color scheme
RISK_COLORS = {
    "High Risk": "#D9534F",
    "Medium Risk": "#F0AD4E",
    "Low Risk": "#3D9970",
}
RISK_ORDER = ["High Risk", "Medium Risk", "Low Risk"]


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


def save_fig(fig: plt.Figure, filename: str) -> Path:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    out = FIGURES_DIR / filename
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def main() -> None:
    print("========== PHASE 3A: STOCK-OUT RISK ANALYSIS ==========")
    apply_style()

    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Cleaned dataset not found: {DATA_PATH}. Run Phase 1 first.")

    df = pd.read_csv(DATA_PATH)
    df["Date"] = pd.to_datetime(df["Date"])
    print(f"Loaded cleaned dataset: {df.shape[0]:,} rows x {df.shape[1]} columns")

    # 1. Safe Inventory Coverage calculation (uses Demand Forecast Cleaned >= 0)
    #    Zero cleaned forecast -> NaN (never negative, never infinity)
    forecast_clean = df["Demand Forecast Cleaned"]
    coverage = np.where(
        forecast_clean > 0,
        df["Inventory Level"] / forecast_clean.replace(0, np.nan),
        np.nan,
    )
    df["Inventory Coverage"] = np.round(coverage, 2)

    # Stock Gap: positive means Demand Forecast exceeds Inventory Level
    df["Stock Gap"] = (forecast_clean - df["Inventory Level"]).round(2)

    # 2. Rule-based Stock-Out Risk classification (record-level)
    conditions = [
        df["Inventory Level"] <= forecast_clean,
        df["Inventory Level"] <= 1.5 * forecast_clean,
    ]
    choices = ["High Risk", "Medium Risk"]
    df["Stock-Out Risk"] = np.select(conditions, choices, default="Low Risk")

    # Validation checks
    neg_cov = int((df["Inventory Coverage"].dropna() < 0).sum())
    inf_cov = int(np.isinf(df["Inventory Coverage"].dropna()).sum())
    zero_fc_cnt = int((forecast_clean == 0).sum())
    nan_cov_cnt = int(df["Inventory Coverage"].isna().sum())
    if neg_cov > 0 or inf_cov > 0:
        raise ValueError(f"Invalid Inventory Coverage detected: neg={neg_cov}, inf={inf_cov}")

    # Save full record-level risk dataset
    RISK_RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(RISK_RESULTS_PATH, index=False, date_format="%Y-%m-%d")
    print(f"Saved record-level risk results: {RISK_RESULTS_PATH} ({len(df):,} rows)")

    # 3. Overall Risk Summary
    overall_counts = df["Stock-Out Risk"].value_counts().reindex(RISK_ORDER, fill_value=0)
    overall_pct = (overall_counts / len(df) * 100).round(2)

    # 4. Unique (Store ID, Product ID) pair summary (100 unique pairs)
    df_sorted = df.sort_values(["Date", "Store ID", "Product ID"])
    latest_rows = (
        df_sorted.groupby(["Store ID", "Product ID"], as_index=False)
        .tail(1)[["Store ID", "Product ID", "Date", "Category", "Region", "Inventory Level", "Demand Forecast Cleaned", "Inventory Coverage", "Stock-Out Risk"]]
        .rename(
            columns={
                "Date": "Latest Date",
                "Category": "Latest Category",
                "Region": "Latest Region",
                "Inventory Level": "Latest Inventory",
                "Demand Forecast Cleaned": "Latest Cleaned Forecast",
                "Inventory Coverage": "Latest Coverage Ratio",
                "Stock-Out Risk": "Latest Risk Tier",
            }
        )
    )

    pair_agg = (
        df.groupby(["Store ID", "Product ID"], as_index=False)
        .agg(
            Total_Records=("Date", "count"),
            High_Risk_Days=("Stock-Out Risk", lambda s: int((s == "High Risk").sum())),
            Medium_Risk_Days=("Stock-Out Risk", lambda s: int((s == "Medium Risk").sum())),
            Low_Risk_Days=("Stock-Out Risk", lambda s: int((s == "Low Risk").sum())),
            Avg_Inventory=("Inventory Level", "mean"),
            Avg_Cleaned_Forecast=("Demand Forecast Cleaned", "mean"),
            Avg_Units_Sold=("Units Sold", "mean"),
            Avg_Coverage_Ratio=("Inventory Coverage", "mean"),
            Max_Stock_Gap=("Stock Gap", "max"),
        )
    )
    pair_agg["High Risk %"] = (pair_agg["High_Risk_Days"] / pair_agg["Total_Records"] * 100).round(2)
    pair_agg["Medium Risk %"] = (pair_agg["Medium_Risk_Days"] / pair_agg["Total_Records"] * 100).round(2)
    pair_agg["Low Risk %"] = (pair_agg["Low_Risk_Days"] / pair_agg["Total_Records"] * 100).round(2)

    pair_summary = pair_agg.merge(latest_rows, on=["Store ID", "Product ID"], how="left")
    pair_summary = pair_summary.rename(
        columns={
            "Total_Records": "Total Records",
            "High_Risk_Days": "High Risk Days",
            "Medium_Risk_Days": "Medium Risk Days",
            "Low_Risk_Days": "Low Risk Days",
            "Avg_Inventory": "Avg Inventory",
            "Avg_Cleaned_Forecast": "Avg Cleaned Forecast",
            "Avg_Units_Sold": "Avg Units Sold",
            "Avg_Coverage_Ratio": "Avg Coverage Ratio",
            "Max_Stock_Gap": "Max Stock Gap",
        }
    )
    for col in ["Avg Inventory", "Avg Cleaned Forecast", "Avg Units Sold", "Avg Coverage Ratio", "Max Stock Gap"]:
        pair_summary[col] = pair_summary[col].round(2)

    pair_summary = pair_summary.sort_values(
        ["High Risk Days", "Medium Risk Days", "Store ID", "Product ID"],
        ascending=[False, False, True, True],
    ).reset_index(drop=True)

    # Pair summary column ordering
    pair_cols = [
        "Store ID",
        "Product ID",
        "Latest Category",
        "Latest Region",
        "Total Records",
        "High Risk Days",
        "Medium Risk Days",
        "Low Risk Days",
        "High Risk %",
        "Medium Risk %",
        "Low Risk %",
        "Avg Inventory",
        "Avg Cleaned Forecast",
        "Avg Units Sold",
        "Avg Coverage Ratio",
        "Max Stock Gap",
        "Latest Date",
        "Latest Inventory",
        "Latest Cleaned Forecast",
        "Latest Coverage Ratio",
        "Latest Risk Tier",
    ]
    pair_summary = pair_summary[pair_cols]
    pair_summary.to_csv(PAIR_SUMMARY_PATH, index=False, date_format="%Y-%m-%d")
    print(f"Saved store-product pair summary: {PAIR_SUMMARY_PATH} ({len(pair_summary)} unique pairs)")

    # 5. Breakdown by Store, Category, and Product ID
    def risk_breakdown(group_col: str) -> pd.DataFrame:
        ct = pd.crosstab(df[group_col], df["Stock-Out Risk"]).reindex(columns=RISK_ORDER, fill_value=0)
        ct["Total Records"] = ct.sum(axis=1)
        ct["High Risk %"] = (ct["High Risk"] / ct["Total Records"] * 100).round(2)
        ct["Medium Risk %"] = (ct["Medium Risk"] / ct["Total Records"] * 100).round(2)
        ct["Low Risk %"] = (ct["Low Risk"] / ct["Total Records"] * 100).round(2)
        return ct.sort_values("High Risk %", ascending=False)

    store_risk = risk_breakdown("Store ID")
    cat_risk = risk_breakdown("Category")
    prod_risk = risk_breakdown("Product ID")

    # ------------------------------------------------------------------
    # Chart 11: Stock-Out Risk Distribution (Overall + Store + Category)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.2))
    fig.suptitle("Stock-Out Risk Analysis (Using Cleaned Demand Forecast)", fontsize=15, fontweight="bold", y=1.02)

    # Panel A: Overall record counts
    bars = axes[0].bar(
        overall_counts.index,
        overall_counts.values,
        color=[RISK_COLORS[k] for k in overall_counts.index],
        width=0.6,
    )
    axes[0].set_title("Overall Record-Level Distribution")
    axes[0].set_ylabel("Number of Store-Product-Day Records")
    axes[0].set_ylim(0, overall_counts.max() * 1.18)
    for bar, cnt, pct in zip(bars, overall_counts.values, overall_pct.values):
        axes[0].text(
            bar.get_x() + bar.get_width() / 2,
            cnt + overall_counts.max() * 0.02,
            f"{cnt:,}\n({pct:.1f}%)",
            ha="center",
            fontsize=8.8,
            fontweight="bold",
        )

    # Panel B: High Risk % by Store
    s_sorted = store_risk.sort_index()
    b_store = axes[1].bar(s_sorted.index, s_sorted["High Risk %"], color=RISK_COLORS["High Risk"], width=0.6)
    axes[1].set_title("High-Risk Rate (%) by Store ID")
    axes[1].set_ylabel("High-Risk Records (%)")
    axes[1].set_ylim(0, max(s_sorted["High Risk %"].max() * 1.25, 5.0))
    for bar, pct in zip(b_store, s_sorted["High Risk %"]):
        axes[1].text(bar.get_x() + bar.get_width() / 2, pct + 0.12, f"{pct:.2f}%", ha="center", fontsize=8.8, fontweight="bold")

    # Panel C: High Risk % by Category
    c_sorted = cat_risk.sort_values("High Risk %", ascending=False)
    b_cat = axes[2].bar(c_sorted.index, c_sorted["High Risk %"], color="#C0392B", width=0.6)
    axes[2].set_title("High-Risk Rate (%) by Category")
    axes[2].set_ylabel("High-Risk Records (%)")
    axes[2].tick_params(axis="x", rotation=20)
    axes[2].set_ylim(0, max(c_sorted["High Risk %"].max() * 1.25, 5.0))
    for bar, pct in zip(b_cat, c_sorted["High Risk %"]):
        axes[2].text(bar.get_x() + bar.get_width() / 2, pct + 0.12, f"{pct:.2f}%", ha="center", fontsize=8.8, fontweight="bold")

    for ax in axes:
        sns.despine(ax=ax)
    save_fig(fig, "11_stockout_risk_distribution.png")

    # ------------------------------------------------------------------
    # Chart 12: Store × Product High-Risk Days Heatmap (100 unique pairs)
    # ------------------------------------------------------------------
    heat_data = (
        pair_summary.pivot(index="Store ID", columns="Product ID", values="High Risk Days")
        .sort_index()
    )
    fig, ax = plt.subplots(figsize=(14, 4.8))
    sns.heatmap(
        heat_data,
        annot=True,
        fmt="d",
        cmap="YlOrRd",
        linewidths=0.6,
        linecolor="white",
        cbar_kws={"label": "High-Risk Days (out of 731)"},
        ax=ax,
    )
    ax.set_title("Historical High Stock-Out Risk Days per Store × Product Pair (2022–2024)", pad=14)
    ax.set_xlabel("Product ID")
    ax.set_ylabel("Store ID")
    save_fig(fig, "12_stockout_risk_heatmap.png")

    # ------------------------------------------------------------------
    # Markdown Report
    # ------------------------------------------------------------------
    top15 = pair_summary.head(15)
    latest_date_str = pair_summary["Latest Date"].max().strftime("%Y-%m-%d")
    latest_high = int((pair_summary["Latest Risk Tier"] == "High Risk").sum())
    latest_med = int((pair_summary["Latest Risk Tier"] == "Medium Risk").sum())
    latest_low = int((pair_summary["Latest Risk Tier"] == "Low Risk").sum())

    report_lines = [
        "# Stock-Out Risk Analysis Report",
        "",
        "## 1. Methodology & Safeguards",
        "",
        "- **Input**: `dataset/cleaned_inventory.csv` (**73,100** daily records across **100** unique `Store ID + Product ID` pairs)",
        "- **Forecast column used**: `Demand Forecast Cleaned` (non-negative, original column preserved untouched)",
        "- **Inventory Coverage formula**: `Inventory Level / Demand Forecast Cleaned` (rounded to 2 decimals; set to **`NaN`** when cleaned forecast = `0` — **never negative**)",
        "- **Risk classification rules** (historical record-level):",
        "  - **High Risk**: `Inventory Level <= Demand Forecast Cleaned`",
        "  - **Medium Risk**: `Demand Forecast Cleaned < Inventory Level <= 1.5 × Demand Forecast Cleaned`",
        "  - **Low Risk**: `Inventory Level > 1.5 × Demand Forecast Cleaned`",
        "- **Verification checks**:",
        f"  - Negative `Inventory Coverage` values: **{neg_cov}** (fixed from 673 in the old script)",
        f"  - Infinite `Inventory Coverage` values: **{inf_cov}**",
        f"  - Zero cleaned forecast records safely mapped to `NaN`: **{zero_fc_cnt:,}** (total `NaN` coverage rows: **{nan_cov_cnt:,}**)",
        f"  - Valid coverage ratio range: **`{df['Inventory Coverage'].min():.2f}`** to **`{df['Inventory Coverage'].max():.2f}`**",
        "",
        "> **Important Distinction**: `Stock-Out Risk` measures **historical risk frequency** across the 731-day dataset. "
        "It is intentionally kept separate from `Reorder Priority` (in Phase 3B), which evaluates the **latest snapshot inventory** relative to the calculated Reorder Point.",
        "",
        "## 2. Overall Record-Level Risk Summary (73,100 records)",
        "",
        "| Risk Tier | Record Count | Share (%) |",
        "| :--- | ---: | ---: |",
    ]
    for tier in RISK_ORDER:
        report_lines.append(f"| {tier} | {int(overall_counts[tier]):,} | {overall_pct[tier]:.2f}% |")

    report_lines += [
        "",
        f"### Latest Snapshot ({latest_date_str}) — 100 Unique Store-Product Pairs",
        "",
        f"- **High Risk**: **{latest_high}** pairs | **Medium Risk**: **{latest_med}** pairs | **Low Risk**: **{latest_low}** pairs",
        "",
        "## 3. Risk Breakdown by Store ID",
        "",
        "| Store ID | High Risk | Medium Risk | Low Risk | Total Records | High Risk % |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for st, row in store_risk.iterrows():
        report_lines.append(
            f"| {st} | {int(row['High Risk']):,} | {int(row['Medium Risk']):,} | "
            f"{int(row['Low Risk']):,} | {int(row['Total Records']):,} | {row['High Risk %']:.2f}% |"
        )

    report_lines += [
        "",
        "## 4. Risk Breakdown by Category (Transaction-Level)",
        "",
        "| Category | High Risk | Medium Risk | Low Risk | Total Records | High Risk % |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for cat, row in cat_risk.iterrows():
        report_lines.append(
            f"| {cat} | {int(row['High Risk']):,} | {int(row['Medium Risk']):,} | "
            f"{int(row['Low Risk']):,} | {int(row['Total Records']):,} | {row['High Risk %']:.2f}% |"
        )

    report_lines += [
        "",
        "> **Note**: `Category` and `Region` change across dates in this synthetic dataset. Product-level risk below aggregates across all 5 stores; the store-product table is the true SKU-location level.",
        "",
        "## 5. Top 15 Highest-Risk `Store ID + Product ID` Pairs (Historical Frequency)",
        "",
        "| Store ID | Product ID | High Risk Days | High Risk % | Medium Risk Days | Avg Inventory | Avg Forecast | Latest Tier |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |",
    ]
    for _, r in top15.iterrows():
        report_lines.append(
            f"| {r['Store ID']} | {r['Product ID']} | {int(r['High Risk Days'])} | {r['High Risk %']:.2f}% | "
            f"{int(r['Medium Risk Days'])} | {r['Avg Inventory']:.2f} | {r['Avg Cleaned Forecast']:.2f} | {r['Latest Risk Tier']} |"
        )

    report_lines += [
        "",
        "## 6. Top 10 Products by High-Risk Records (Aggregated Across All 5 Stores)",
        "",
        "| Product ID | High Risk Records | Total Records (5 Stores) | High Risk % |",
        "| :--- | ---: | ---: | ---: |",
    ]
    for pid, row in prod_risk.head(10).iterrows():
        report_lines.append(
            f"| {pid} | {int(row['High Risk']):,} | {int(row['Total Records']):,} | {row['High Risk %']:.2f}% |"
        )

    report_lines += [
        "",
        "## 7. Outputs Generated",
        "",
        "- `dataset/stockout_risk_results.csv` (73,100 rows)",
        "- `dataset/stockout_high_risk_summary.csv` (100 unique `Store ID + Product ID` pairs)",
        "- `reports/figures/11_stockout_risk_distribution.png`",
        "- `reports/figures/12_stockout_risk_heatmap.png`",
        "",
    ]

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(report_lines), encoding="utf-8")

    print("\n--- Verification Summary ---")
    for tier in RISK_ORDER:
        print(f"  {tier:12s}: {int(overall_counts[tier]):6,} ({overall_pct[tier]:5.2f}%)")
    print(f"  Negative coverage: {neg_cov} | NaN coverage (zero forecast): {nan_cov_cnt}")
    print(f"  Coverage range:    {df['Inventory Coverage'].min():.2f} to {df['Inventory Coverage'].max():.2f}")
    print(f"  Saved report:      {REPORT_PATH}")
    print("Phase 3A completed successfully!")


if __name__ == "__main__":
    main()
