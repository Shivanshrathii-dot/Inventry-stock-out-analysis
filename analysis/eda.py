"""
Phase 2: Advanced Exploratory Data Analysis (EDA)
-------------------------------------------------
Project: Inventory and Stock-Out Analysis

Generates 10 publication-ready charts saved in `reports/figures/` and
a written findings report saved in `reports/analysis_summary.md`.

Uses the cleaned dataset (`dataset/cleaned_inventory.csv`), which includes:
- `Demand Forecast Cleaned` (non-negative forecast, original column preserved)
- `Effective Price`         (Price * (1 - Discount / 100))
- `Revenue`                 (Units Sold * Effective Price)
"""

from pathlib import Path
import matplotlib

# Use non-interactive backend so charts save reliably without blocking on windows
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns


# Paths (relative to project root)
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "dataset" / "cleaned_inventory.csv"
FIGURES_DIR = BASE_DIR / "reports" / "figures"
SUMMARY_PATH = BASE_DIR / "reports" / "analysis_summary.md"

# Consistent visual theme
PRIMARY_COLOR = "#1F4E79"
SECONDARY_COLOR = "#2E86AB"
ACCENT_COLOR = "#E07A5F"
HIGHLIGHT_COLOR = "#F2CC8F"
SAFE_COLOR = "#3D9970"
MUTED_COLOR = "#6C757D"
PALETTE = ["#1F4E79", "#2E86AB", "#4EA8DE", "#E07A5F", "#3D9970"]


def apply_style() -> None:
    """Apply clean, consistent styling across all EDA charts."""
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#CBD5E1",
            "axes.titlesize": 14,
            "axes.titleweight": "bold",
            "axes.labelsize": 11,
            "axes.labelcolor": "#1E293B",
            "xtick.color": "#334155",
            "ytick.color": "#334155",
            "grid.color": "#E2E8F0",
            "grid.linewidth": 0.8,
            "savefig.dpi": 180,
            "font.family": "DejaVu Sans",
        }
    )


def save_fig(fig: plt.Figure, filename: str) -> Path:
    """Save figure with consistent tight layout and high resolution."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    out_path = FIGURES_DIR / filename
    fig.savefig(out_path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out_path


def money_millions(x, _pos) -> str:
    return f"${x / 1e6:.1f}M"


def units_millions(x, _pos) -> str:
    return f"{x / 1e6:.2f}M"


def verify_revenue(df: pd.DataFrame) -> float:
    """Verify Revenue == round(Units Sold * round(Price * (1 - Discount/100), 2), 2)."""
    recalc_eff = (df["Price"] * (1.0 - df["Discount"] / 100.0)).round(2)
    recalc_rev = (df["Units Sold"] * recalc_eff).round(2)
    max_diff = float((df["Revenue"] - recalc_rev).abs().max())
    if max_diff > 0.01:
        raise ValueError(f"Revenue verification failed! Max discrepancy: {max_diff}")
    return max_diff


def main() -> None:
    print("========== PHASE 2: ADVANCED EDA ==========")
    apply_style()

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Cleaned dataset not found at {DATA_PATH}. Run Phase 1 (`analysis/data_cleaning.py`) first."
        )

    df = pd.read_csv(DATA_PATH)
    df["Date"] = pd.to_datetime(df["Date"])
    print(f"Loaded cleaned dataset: {df.shape[0]:,} rows x {df.shape[1]} columns")

    # Verify Revenue calculation
    max_rev_diff = verify_revenue(df)
    print(f"Revenue verification passed (max discrepancy: ${max_rev_diff:.4f})")

    df["Gross Revenue"] = (df["Units Sold"] * df["Price"]).round(2)
    total_revenue = float(df["Revenue"].sum())
    total_gross = float(df["Gross Revenue"].sum())
    total_discount_value = total_gross - total_revenue
    total_units = int(df["Units Sold"].sum())
    avg_inventory = float(df["Inventory Level"].mean())
    avg_daily_demand = float(df["Demand Forecast Cleaned"].mean())

    # ------------------------------------------------------------------
    # 1. Category-wise Net Revenue
    # ------------------------------------------------------------------
    cat_rev = df.groupby("Category")["Revenue"].sum().sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(9, 5.2))
    bars = ax.bar(cat_rev.index, cat_rev.values, color=PALETTE, width=0.62, edgecolor="#0F172A", linewidth=0.4)
    ax.set_title("Category-Wise Net Revenue (2022–2024)", pad=14)
    ax.set_xlabel("Category")
    ax.set_ylabel("Total Net Revenue (USD)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(money_millions))
    ax.set_ylim(0, cat_rev.max() * 1.16)
    for bar, val in zip(bars, cat_rev.values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            val + cat_rev.max() * 0.02,
            f"${val / 1e6:.2f}M",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#1E293B",
        )
    sns.despine(ax=ax)
    save_fig(fig, "01_category_revenue.png")

    # ------------------------------------------------------------------
    # 2. Category-wise Units Sold
    # ------------------------------------------------------------------
    cat_units = df.groupby("Category")["Units Sold"].sum().sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(9, 5.2))
    bars = ax.bar(cat_units.index, cat_units.values, color=SECONDARY_COLOR, width=0.62, edgecolor="#0F172A", linewidth=0.4)
    ax.set_title("Category-Wise Total Units Sold (2022–2024)", pad=14)
    ax.set_xlabel("Category")
    ax.set_ylabel("Total Units Sold")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(units_millions))
    ax.set_ylim(0, cat_units.max() * 1.16)
    for bar, val in zip(bars, cat_units.values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            val + cat_units.max() * 0.02,
            f"{val:,.0f}",
            ha="center",
            va="bottom",
            fontsize=9.2,
            fontweight="bold",
            color="#1E293B",
        )
    sns.despine(ax=ax)
    save_fig(fig, "02_category_units_sold.png")

    # ------------------------------------------------------------------
    # 3. Top 10 Products by Units Sold (note: Category varies over time)
    # ------------------------------------------------------------------
    top10_products = (
        df.groupby("Product ID")
        .agg(Total_Units=("Units Sold", "sum"), Total_Revenue=("Revenue", "sum"))
        .sort_values("Total_Units", ascending=False)
        .head(10)
        .sort_values("Total_Units", ascending=True)
    )
    fig, ax = plt.subplots(figsize=(10, 5.8))
    bars = ax.barh(
        top10_products.index,
        top10_products["Total_Units"],
        color=PRIMARY_COLOR,
        height=0.65,
        edgecolor="#0F172A",
        linewidth=0.3,
    )
    ax.set_title("Top 10 Products by Total Units Sold", pad=14)
    ax.set_xlabel("Total Units Sold (All Stores, 2022–2024)")
    ax.set_ylabel("Product ID")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    ax.set_xlim(0, top10_products["Total_Units"].max() * 1.18)
    for bar, val in zip(bars, top10_products["Total_Units"]):
        ax.text(
            val + top10_products["Total_Units"].max() * 0.012,
            bar.get_y() + bar.get_height() / 2,
            f"{val:,.0f}",
            va="center",
            ha="left",
            fontsize=9,
            fontweight="bold",
            color="#1E293B",
        )
    fig.text(
        0.5,
        -0.06,
        "Note: In this synthetic dataset, each Product ID appears across multiple categories over time; totals aggregate all records for that Product ID.",
        ha="center",
        fontsize=8.5,
        style="italic",
        color=MUTED_COLOR,
    )
    sns.despine(ax=ax)
    save_fig(fig, "03_top10_products_sales.png")

    # ------------------------------------------------------------------
    # 4. Store Performance Analysis (Revenue & Units Sold)
    # ------------------------------------------------------------------
    store_perf = (
        df.groupby("Store ID")
        .agg(
            Revenue=("Revenue", "sum"),
            Units_Sold=("Units Sold", "sum"),
            Avg_Inventory=("Inventory Level", "mean"),
        )
        .sort_values("Revenue", ascending=False)
    )
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2))
    fig.suptitle("Store Performance Analysis (2022–2024)", fontsize=15, fontweight="bold", y=1.02)

    b1 = axes[0].bar(store_perf.index, store_perf["Revenue"], color=PRIMARY_COLOR, width=0.6)
    axes[0].set_title("Total Net Revenue by Store")
    axes[0].set_xlabel("Store ID")
    axes[0].set_ylabel("Net Revenue (USD)")
    axes[0].yaxis.set_major_formatter(mticker.FuncFormatter(money_millions))
    axes[0].set_ylim(0, store_perf["Revenue"].max() * 1.16)
    for bar, val in zip(b1, store_perf["Revenue"]):
        axes[0].text(
            bar.get_x() + bar.get_width() / 2,
            val + store_perf["Revenue"].max() * 0.02,
            f"${val / 1e6:.2f}M",
            ha="center",
            fontsize=9,
            fontweight="bold",
        )

    b2 = axes[1].bar(store_perf.index, store_perf["Units_Sold"], color=SAFE_COLOR, width=0.6)
    axes[1].set_title("Total Units Sold by Store")
    axes[1].set_xlabel("Store ID")
    axes[1].set_ylabel("Total Units Sold")
    axes[1].yaxis.set_major_formatter(mticker.FuncFormatter(units_millions))
    axes[1].set_ylim(0, store_perf["Units_Sold"].max() * 1.16)
    for bar, val in zip(b2, store_perf["Units_Sold"]):
        axes[1].text(
            bar.get_x() + bar.get_width() / 2,
            val + store_perf["Units_Sold"].max() * 0.02,
            f"{val:,.0f}",
            ha="center",
            fontsize=9,
            fontweight="bold",
        )
    fig.text(
        0.5,
        -0.05,
        "Note: Each Store ID appears across all 4 regions over time in this dataset; Region is not treated as a permanent store attribute.",
        ha="center",
        fontsize=8.5,
        style="italic",
        color=MUTED_COLOR,
    )
    for ax in axes:
        sns.despine(ax=ax)
    save_fig(fig, "04_store_performance.png")

    # ------------------------------------------------------------------
    # 5. Monthly Revenue Trend (Exclude partial 2024-01 day from trend line)
    # ------------------------------------------------------------------
    df["YearMonth"] = df["Date"].dt.to_period("M").astype(str)
    monthly_all = (
        df.groupby("YearMonth")
        .agg(Revenue=("Revenue", "sum"), Units_Sold=("Units Sold", "sum"), Days=("Date", "nunique"))
        .reset_index()
    )
    monthly_full = monthly_all[monthly_all["Days"] >= 28].copy()
    partial_months = monthly_all[monthly_all["Days"] < 28].copy()

    fig, ax = plt.subplots(figsize=(12.5, 5.4))
    ax.plot(
        monthly_full["YearMonth"],
        monthly_full["Revenue"],
        marker="o",
        linewidth=2.3,
        markersize=6,
        color=PRIMARY_COLOR,
        label="Monthly Net Revenue (Full Months)",
    )
    mean_monthly_rev = float(monthly_full["Revenue"].mean())
    ax.axhline(
        mean_monthly_rev,
        color=ACCENT_COLOR,
        linestyle="--",
        linewidth=1.6,
        label=f"Full-Month Average (${mean_monthly_rev / 1e6:.2f}M)",
    )
    ax.fill_between(monthly_full["YearMonth"], monthly_full["Revenue"], color=SECONDARY_COLOR, alpha=0.12)
    ax.set_title("Monthly Net Revenue Trend (Jan 2022 – Dec 2023)", pad=14)
    ax.set_xlabel("Month")
    ax.set_ylabel("Total Net Revenue (USD)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(money_millions))
    ax.set_ylim(monthly_full["Revenue"].min() * 0.90, monthly_full["Revenue"].max() * 1.08)
    plt.xticks(rotation=45, ha="right")
    ax.legend(frameon=True, facecolor="white")
    if len(partial_months) > 0:
        pm_note = ", ".join(
            f"{r['YearMonth']} ({int(r['Days'])} day, ${r['Revenue']:,.0f})" for _, r in partial_months.iterrows()
        )
        fig.subplots_adjust(bottom=0.22)
        fig.text(
            0.5,
            0.02,
            f"Note: Partial month excluded from trend line to avoid misleading drop — {pm_note}. Dips in Feb 2022 & Feb 2023 reflect 28-day months.",
            ha="center",
            fontsize=8.5,
            style="italic",
            color=MUTED_COLOR,
        )
    sns.despine(ax=ax)
    save_fig(fig, "05_monthly_revenue_trend.png")

    # ------------------------------------------------------------------
    # 6. Inventory Distribution (Histogram + Category Boxplot)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
    fig.suptitle("Inventory Level Distribution", fontsize=15, fontweight="bold", y=1.02)

    axes[0].hist(df["Inventory Level"], bins=30, color=SECONDARY_COLOR, edgecolor="white", alpha=0.88)
    inv_mean = float(df["Inventory Level"].mean())
    inv_med = float(df["Inventory Level"].median())
    axes[0].axvline(inv_mean, color=ACCENT_COLOR, linestyle="--", linewidth=2, label=f"Mean: {inv_mean:.1f}")
    axes[0].axvline(inv_med, color=PRIMARY_COLOR, linestyle=":", linewidth=2, label=f"Median: {inv_med:.1f}")
    axes[0].set_title("Overall Distribution of Daily Inventory")
    axes[0].set_xlabel("Inventory Level (Units)")
    axes[0].set_ylabel("Number of Store-Product-Day Records")
    axes[0].legend(frameon=True, facecolor="white")

    cat_order = sorted(df["Category"].unique())
    sns.boxplot(
        data=df,
        x="Category",
        y="Inventory Level",
        order=cat_order,
        hue="Category",
        palette=PALETTE,
        legend=False,
        ax=axes[1],
        width=0.58,
    )
    axes[1].set_title("Inventory Spread by Category")
    axes[1].set_xlabel("Category")
    axes[1].set_ylabel("Inventory Level (Units)")
    for ax in axes:
        sns.despine(ax=ax)
    save_fig(fig, "06_inventory_distribution.png")

    # ------------------------------------------------------------------
    # 7. Demand vs Inventory Comparison
    # ------------------------------------------------------------------
    sample_df = df.sample(n=4000, random_state=42)
    shortage_mask = sample_df["Inventory Level"] <= sample_df["Demand Forecast Cleaned"]
    all_shortage_count = int((df["Inventory Level"] <= df["Demand Forecast Cleaned"]).sum())
    all_shortage_pct = (all_shortage_count / len(df)) * 100

    fig, ax = plt.subplots(figsize=(9.5, 6.2))
    ax.scatter(
        sample_df.loc[~shortage_mask, "Demand Forecast Cleaned"],
        sample_df.loc[~shortage_mask, "Inventory Level"],
        alpha=0.35,
        s=16,
        color=SECONDARY_COLOR,
        label="Sufficient Stock (Inventory > Forecast)",
    )
    ax.scatter(
        sample_df.loc[shortage_mask, "Demand Forecast Cleaned"],
        sample_df.loc[shortage_mask, "Inventory Level"],
        alpha=0.75,
        s=22,
        color=ACCENT_COLOR,
        label="Stock-Out Risk (Inventory ≤ Forecast)",
    )
    max_val = max(float(sample_df["Demand Forecast Cleaned"].max()), float(sample_df["Inventory Level"].max()))
    ax.plot([0, max_val], [0, max_val], color="#0F172A", linestyle="--", linewidth=1.6, label="1:1 Threshold (Inv = Demand)")
    ax.set_title("Cleaned Demand Forecast vs Inventory Level", pad=14)
    ax.set_xlabel("Demand Forecast Cleaned (Units)")
    ax.set_ylabel("Inventory Level (Units)")
    ax.set_xlim(0, 530)
    ax.set_ylim(0, 530)
    ax.legend(frameon=True, facecolor="white", loc="upper left")
    ax.text(
        0.98,
        0.05,
        f"4,000-record random sample plotted for readability.\nFull dataset: {all_shortage_count:,} / {len(df):,} records ({all_shortage_pct:.2f}%) have Inventory ≤ Forecast.",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=8.5,
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#F8FAFC", edgecolor="#CBD5E1"),
    )
    sns.despine(ax=ax)
    save_fig(fig, "07_demand_vs_inventory.png")

    # ------------------------------------------------------------------
    # 8. Discount Level Association with Sales & Revenue (Non-Causal)
    # ------------------------------------------------------------------
    disc_stats = (
        df.groupby("Discount")
        .agg(
            Records=("Units Sold", "count"),
            Avg_Units=("Units Sold", "mean"),
            Avg_Revenue=("Revenue", "mean"),
            Total_Revenue=("Revenue", "sum"),
        )
        .reset_index()
    )
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2))
    fig.suptitle("Observed Discount Association with Sales & Revenue (Non-Causal)", fontsize=14.5, fontweight="bold", y=1.02)

    disc_labels = [f"{int(d)}%" for d in disc_stats["Discount"]]
    b1 = axes[0].bar(disc_labels, disc_stats["Avg_Units"], color=SECONDARY_COLOR, width=0.6)
    axes[0].set_title("Average Units Sold per Record")
    axes[0].set_xlabel("Discount Level")
    axes[0].set_ylabel("Average Units Sold")
    axes[0].set_ylim(0, disc_stats["Avg_Units"].max() * 1.18)
    for bar, val in zip(b1, disc_stats["Avg_Units"]):
        axes[0].text(bar.get_x() + bar.get_width() / 2, val + 2.5, f"{val:.1f}", ha="center", fontsize=9.5, fontweight="bold")

    b2 = axes[1].bar(disc_labels, disc_stats["Avg_Revenue"], color=ACCENT_COLOR, width=0.6)
    axes[1].set_title("Average Net Revenue per Record")
    axes[1].set_xlabel("Discount Level")
    axes[1].set_ylabel("Average Net Revenue (USD)")
    axes[1].set_ylim(0, disc_stats["Avg_Revenue"].max() * 1.18)
    for bar, val in zip(b2, disc_stats["Avg_Revenue"]):
        axes[1].text(bar.get_x() + bar.get_width() / 2, val + 140, f"${val:,.0f}", ha="center", fontsize=9, fontweight="bold")

    fig.text(
        0.5,
        -0.06,
        "Note: Observational comparison only — shows statistical association, NOT proof that discounts caused unit sales to change.",
        ha="center",
        fontsize=8.5,
        style="italic",
        color=MUTED_COLOR,
    )
    for ax in axes:
        sns.despine(ax=ax)
    save_fig(fig, "08_discount_impact.png")

    # ------------------------------------------------------------------
    # 9. Region-wise Sales & Revenue (Transaction-Level)
    # ------------------------------------------------------------------
    reg_stats = (
        df.groupby("Region")
        .agg(Units_Sold=("Units Sold", "sum"), Revenue=("Revenue", "sum"))
        .sort_values("Revenue", ascending=False)
    )
    fig, ax = plt.subplots(figsize=(9, 5.2))
    bars = ax.bar(reg_stats.index, reg_stats["Revenue"], color=[PRIMARY_COLOR, SECONDARY_COLOR, "#4EA8DE", SAFE_COLOR], width=0.58)
    ax.set_title("Region-Wise Net Revenue (Transaction-Level)", pad=14)
    ax.set_xlabel("Region (Recorded per Transaction)")
    ax.set_ylabel("Total Net Revenue (USD)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(money_millions))
    ax.set_ylim(0, reg_stats["Revenue"].max() * 1.16)
    for bar, rev, units in zip(bars, reg_stats["Revenue"], reg_stats["Units_Sold"]):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            rev + reg_stats["Revenue"].max() * 0.02,
            f"${rev / 1e6:.2f}M\n({units / 1e6:.2f}M units)",
            ha="center",
            va="bottom",
            fontsize=8.8,
            fontweight="bold",
            color="#1E293B",
        )
    fig.text(
        0.5,
        -0.06,
        "Note: In this synthetic dataset, Store IDs appear in different regions across dates; values reflect transaction-level Region labels.",
        ha="center",
        fontsize=8.5,
        style="italic",
        color=MUTED_COLOR,
    )
    sns.despine(ax=ax)
    save_fig(fig, "09_region_sales.png")

    # ------------------------------------------------------------------
    # 10. Seasonal Sales Analysis
    # ------------------------------------------------------------------
    season_order = ["Spring", "Summer", "Autumn", "Winter"]
    season_stats = (
        df.groupby("Seasonality")
        .agg(
            Total_Units=("Units Sold", "sum"),
            Total_Revenue=("Revenue", "sum"),
            Avg_Units=("Units Sold", "mean"),
            Avg_Demand=("Demand Forecast Cleaned", "mean"),
        )
        .reindex(season_order)
    )
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2))
    fig.suptitle("Seasonal Sales & Demand Analysis", fontsize=15, fontweight="bold", y=1.02)

    season_colors = [SAFE_COLOR, "#E9C46A", ACCENT_COLOR, SECONDARY_COLOR]
    b1 = axes[0].bar(season_stats.index, season_stats["Total_Revenue"], color=season_colors, width=0.6)
    axes[0].set_title("Total Net Revenue by Season")
    axes[0].set_xlabel("Seasonality")
    axes[0].set_ylabel("Total Net Revenue (USD)")
    axes[0].yaxis.set_major_formatter(mticker.FuncFormatter(money_millions))
    axes[0].set_ylim(0, season_stats["Total_Revenue"].max() * 1.16)
    for bar, val in zip(b1, season_stats["Total_Revenue"]):
        axes[0].text(bar.get_x() + bar.get_width() / 2, val + season_stats["Total_Revenue"].max() * 0.02, f"${val / 1e6:.2f}M", ha="center", fontsize=9.2, fontweight="bold")

    x = np.arange(len(season_order))
    w = 0.36
    axes[1].bar(x - w / 2, season_stats["Avg_Units"], width=w, color=PRIMARY_COLOR, label="Avg Units Sold")
    axes[1].bar(x + w / 2, season_stats["Avg_Demand"], width=w, color=ACCENT_COLOR, label="Avg Cleaned Forecast")
    axes[1].set_title("Average Daily Sales vs Forecast by Season")
    axes[1].set_xlabel("Seasonality")
    axes[1].set_ylabel("Units per Record")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(season_order)
    axes[1].set_ylim(0, max(season_stats["Avg_Demand"].max(), season_stats["Avg_Units"].max()) * 1.25)
    axes[1].legend(frameon=True, facecolor="white")
    for idx, (u, d) in enumerate(zip(season_stats["Avg_Units"], season_stats["Avg_Demand"])):
        axes[1].text(idx - w / 2, u + 2.5, f"{u:.1f}", ha="center", fontsize=8.3, fontweight="bold")
        axes[1].text(idx + w / 2, d + 2.5, f"{d:.1f}", ha="center", fontsize=8.3, fontweight="bold")
    for ax in axes:
        sns.despine(ax=ax)
    save_fig(fig, "10_seasonal_sales.png")

    # Holiday & Weather quick stats for report
    hol_stats = df.groupby("Holiday/Promotion")["Units Sold"].mean()
    weather_stats = df.groupby("Weather Condition")["Units Sold"].mean().sort_values(ascending=False)
    disc_corr = float(df["Discount"].corr(df["Units Sold"]))
    rev_corr = float(df["Discount"].corr(df["Revenue"]))

    # ------------------------------------------------------------------
    # Write EDA Summary Report (Markdown)
    # ------------------------------------------------------------------
    top_cat_rev = cat_rev.index[0]
    top_cat_units = cat_units.index[0]
    top_store = store_perf.index[0]
    low_store = store_perf.index[-1]
    top_prod = top10_products.index[-1]
    best_month_row = monthly_full.loc[monthly_full["Revenue"].idxmax()]
    worst_month_row = monthly_full.loc[monthly_full["Revenue"].idxmin()]
    top_region = reg_stats.index[0]
    top_season = season_stats["Total_Revenue"].idxmax()

    summary_lines = [
        "# Exploratory Data Analysis (EDA) Summary",
        "",
        "## 1. Executive Snapshot",
        "",
        f"- **Dataset analyzed**: `dataset/cleaned_inventory.csv` (**{len(df):,} records**, `{df['Date'].min().strftime('%Y-%m-%d')}` to `{df['Date'].max().strftime('%Y-%m-%d')}`)",
        f"- **Revenue verification**: Confirmed `Revenue = round(Units Sold × round(Price × (1 - Discount/100), 2), 2)` (max rounding diff: `${max_rev_diff:.4f}`)",
        f"- **Total Net Revenue (after discounts)**: **${total_revenue:,.2f}**",
        f"- **Total Gross Revenue (before discounts)**: **${total_gross:,.2f}** (discount value given: **${total_discount_value:,.2f}**)",
        f"- **Total Units Sold**: **{total_units:,}**",
        f"- **Average Daily Inventory Level**: **{avg_inventory:.2f} units/record**",
        f"- **Average Cleaned Demand Forecast**: **{avg_daily_demand:.2f} units/record**",
        f"- **High-Risk Records (Inventory ≤ Cleaned Forecast)**: **{all_shortage_count:,}** (**{all_shortage_pct:.2f}%** of all records)",
        "",
        "## 2. Category Performance",
        "",
        "| Category | Net Revenue (USD) | Units Sold | Revenue Share |",
        "| :--- | ---: | ---: | ---: |",
    ]
    for cat in cat_rev.index:
        rev_val = float(cat_rev[cat])
        unit_val = int(cat_units[cat])
        summary_lines.append(f"| {cat} | ${rev_val:,.2f} | {unit_val:,} | {(rev_val / total_revenue) * 100:.2f}% |")

    cat_rev_spread_pct = ((cat_rev.max() - cat_rev.min()) / cat_rev.mean()) * 100
    summary_lines += [
        "",
        f"**Observation**: **{top_cat_rev}** leads in net revenue (**${cat_rev[top_cat_rev]:,.2f}**) and **{top_cat_units}** leads in units sold (**{int(cat_units[top_cat_units]):,}**). However, all five categories are remarkably balanced — the total spread between highest and lowest category revenue is only **{cat_rev_spread_pct:.2f}%** of the average.",
        "",
        "## 3. Store & Region Performance",
        "",
        "| Store ID | Net Revenue (USD) | Units Sold | Avg Inventory |",
        "| :--- | ---: | ---: | ---: |",
    ]
    for st, row in store_perf.iterrows():
        summary_lines.append(f"| {st} | ${row['Revenue']:,.2f} | {int(row['Units_Sold']):,} | {row['Avg_Inventory']:.2f} |")

    summary_lines += [
        "",
        f"- **Highest-revenue store**: **{top_store}** (**${store_perf.loc[top_store, 'Revenue']:,.2f}**)",
        f"- **Lowest-revenue store**: **{low_store}** (**${store_perf.loc[low_store, 'Revenue']:,.2f}**)",
        f"- **Highest-revenue region (transaction-level)**: **{top_region}** (**${reg_stats.loc[top_region, 'Revenue']:,.2f}**)",
        "",
        "| Region | Net Revenue (USD) | Units Sold |",
        "| :--- | ---: | ---: |",
    ]
    for reg, row in reg_stats.iterrows():
        summary_lines.append(f"| {reg} | ${row['Revenue']:,.2f} | {int(row['Units_Sold']):,} |")

    summary_lines += [
        "",
        "> **Limitation**: In this synthetic dataset, every `Store ID` appears in multiple `Region` values across dates. Region totals represent transaction-level labels, not fixed geographic store performance.",
        "",
        "## 4. Top 10 Products by Units Sold",
        "",
        "| Product ID | Total Units Sold | Total Net Revenue (USD) |",
        "| :--- | ---: | ---: |",
    ]
    for pid, row in top10_products.sort_values("Total_Units", ascending=False).iterrows():
        summary_lines.append(f"| {pid} | {int(row['Total_Units']):,} | ${row['Total_Revenue']:,.2f} |")

    summary_lines += [
        "",
        f"**Observation**: **{top_prod}** has the highest total unit volume (**{int(top10_products.loc[top_prod, 'Total_Units']):,}** units). Because each `Product ID` spans multiple categories over time in this dataset, products are aggregated solely by `Product ID` without assuming a single static category.",
        "",
        "## 5. Monthly Revenue Trend",
        "",
        f"- **Full months analyzed**: {len(monthly_full)} (`2022-01` to `2023-12`)",
        f"- **Average full-month net revenue**: **${mean_monthly_rev:,.2f}**",
        f"- **Peak full month**: **{best_month_row['YearMonth']}** (**${best_month_row['Revenue']:,.2f}**)",
        f"- **Lowest full month**: **{worst_month_row['YearMonth']}** (**${worst_month_row['Revenue']:,.2f}**) — note that February has only 28 days (vs. 30–31 days in other months), explaining the recurring Feb 2022 & Feb 2023 dips.",
    ]
    if len(partial_months) > 0:
        for _, pm in partial_months.iterrows():
            summary_lines.append(
                f"- **Partial month excluded from trend line**: `{pm['YearMonth']}` contains only **{int(pm['Days'])} day** of data (**${pm['Revenue']:,.2f}**). Keeping it on the line chart would create an artificial drop."
            )

    summary_lines += [
        "",
        "## 6. Discount Association Analysis (Non-Causal)",
        "",
        "| Discount | Records | Avg Units Sold | Avg Net Revenue (USD) | Total Net Revenue (USD) |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ]
    for _, row in disc_stats.iterrows():
        summary_lines.append(
            f"| {int(row['Discount'])}% | {int(row['Records']):,} | {row['Avg_Units']:.2f} | ${row['Avg_Revenue']:,.2f} | ${row['Total_Revenue']:,.2f} |"
        )

    summary_lines += [
        "",
        f"- Linear correlation between `Discount` and `Units Sold`: **{disc_corr:.4f}** (near zero)",
        f"- Linear correlation between `Discount` and `Revenue`: **{rev_corr:.4f}** (weakly negative, as expected when price is reduced without higher unit volume)",
        "- **Important business interpretation**: Average units sold stays nearly flat (~135–138 units) across all discount levels from 0% to 20%. This **observational association** does *not* prove causality, but it strongly signals that in this dataset, higher discounts lower per-record revenue without visibly lifting unit volume.",
        "",
        "## 7. Seasonal, Promotion & Weather Snapshot",
        "",
        "| Season | Total Net Revenue (USD) | Total Units Sold | Avg Units Sold | Avg Cleaned Forecast |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ]
    for s, row in season_stats.iterrows():
        summary_lines.append(
            f"| {s} | ${row['Total_Revenue']:,.2f} | {int(row['Total_Units']):,} | {row['Avg_Units']:.2f} | {row['Avg_Demand']:.2f} |"
        )

    summary_lines += [
        "",
        f"- **Highest-revenue season**: **{top_season}** (**${season_stats.loc[top_season, 'Total_Revenue']:,.2f}**)",
        f"- **Holiday/Promotion = 0 vs 1 avg units sold**: {hol_stats[0]:.2f} vs {hol_stats[1]:.2f}",
        "- **Average units sold by weather**: "
        + ", ".join(f"{k}: {v:.2f}" for k, v in weather_stats.items()),
        "",
        "## 8. Charts Saved in `reports/figures/`",
        "",
        "1. `01_category_revenue.png` — Category-wise net revenue",
        "2. `02_category_units_sold.png` — Category-wise total units sold",
        "3. `03_top10_products_sales.png` — Top 10 products by units sold",
        "4. `04_store_performance.png` — Store-level revenue and unit volume",
        "5. `05_monthly_revenue_trend.png` — Monthly net revenue trend (full months)",
        "6. `06_inventory_distribution.png` — Daily inventory histogram & category boxplot",
        "7. `07_demand_vs_inventory.png` — Cleaned demand forecast vs inventory level",
        "8. `08_discount_impact.png` — Discount association with units sold & net revenue",
        "9. `09_region_sales.png` — Region-wise net revenue (transaction-level)",
        "10. `10_seasonal_sales.png` — Seasonal net revenue and average demand vs sales",
        "",
        "## 9. Key Limitations to Keep in Mind",
        "",
        "- **Synthetic uniform distribution**: Sales, revenue, categories, stores, regions, seasons, discounts, and promotions are remarkably evenly distributed — real-world retail data typically shows sharper seasonal spikes, Pareto product concentration, and stronger price elasticity.",
        "- **Dynamic Category & Region labels**: Same `Product ID` spans multiple categories and same `Store ID` spans multiple regions across dates.",
        "- **Non-causal discount view**: Observed averages across discount levels show association only, not causal elasticity.",
        "- **Partial final month**: `2024-01` has only 1 day (`2024-01-01`).",
        "",
    ]

    SUMMARY_PATH.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_PATH.write_text("\n".join(summary_lines), encoding="utf-8")

    # Verify generated PNG files
    expected_files = [
        "01_category_revenue.png",
        "02_category_units_sold.png",
        "03_top10_products_sales.png",
        "04_store_performance.png",
        "05_monthly_revenue_trend.png",
        "06_inventory_distribution.png",
        "07_demand_vs_inventory.png",
        "08_discount_impact.png",
        "09_region_sales.png",
        "10_seasonal_sales.png",
    ]
    print("\n--- Generated Charts ---")
    for fname in expected_files:
        fpath = FIGURES_DIR / fname
        size_kb = fpath.stat().st_size / 1024 if fpath.exists() else 0.0
        print(f"  {fname:32s} | {size_kb:7.1f} KB")
    print(f"\nSaved EDA summary report: {SUMMARY_PATH}")
    print("Phase 2 completed successfully!")


if __name__ == "__main__":
    main()
