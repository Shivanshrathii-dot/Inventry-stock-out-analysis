"""
Phase 6B: Interactive Retail Inventory & Stock-Out Analysis Dashboard
---------------------------------------------------------------------
Built with Streamlit + Plotly (Light Theme)

Launch command:
  "C:\\Users\\Shiavnsh Rathi\\AppData\\Local\\Programs\\Python\\Python314\\python.exe" -m streamlit run dashboard/app.py

Pages:
1. Project Overview
2. Sales Analytics
3. Inventory Monitoring
4. Stock-Out Risk Analysis
5. Reorder Recommendations
6. Demand Forecasting
7. Model Performance

Important Disclosures:
- Reorder engine defaults use configurable assumptions: LEAD_TIME_DAYS = 7, SERVICE_LEVEL_Z = 1.65.
  These are NOT actual supplier data.
- In this synthetic dataset, `Category` and `Region` change across dates for the same Product/Store ID.
- The raw CSV contains no explicit currency column; monetary values are formatted in ₹ (INR)
  for portfolio presentation without FX conversion.
- Strict leak-free next-day ML models achieve Test R² ≈ 0.00 (near naive mean). Performance is NOT exaggerated.
"""

from pathlib import Path
import json
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# ======================================================================
# Page Configuration & Styling (Light Theme)
# ======================================================================
st.set_page_config(
    page_title="Inventory & Stock-Out Analysis",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent.parent
RISK_RESULTS_CSV = BASE_DIR / "dataset" / "stockout_risk_results.csv"
RISK_SUMMARY_CSV = BASE_DIR / "dataset" / "stockout_high_risk_summary.csv"
REORDER_CSV = BASE_DIR / "dataset" / "reorder_recommendations.csv"
ML_METRICS_CSV = BASE_DIR / "models" / "model_metrics.csv"
ML_SENS_CSV = BASE_DIR / "models" / "sensitivity_metrics.csv"
ML_PREDS_CSV = BASE_DIR / "models" / "test_predictions.csv"
ML_META_JSON = BASE_DIR / "models" / "model_metadata.json"

PRIMARY = "#1F4E79"
SECONDARY = "#2E86AB"
ACCENT = "#E07A5F"
SAFE = "#3D9970"
WARNING = "#F0AD4E"
CRITICAL = "#B91C1C"
SLATE = "#64748B"

RISK_COLORS = {
    "High Risk": "#D9534F",
    "Medium Risk": WARNING,
    "Low Risk": SAFE,
}
PRIORITY_COLORS = {
    "Critical": CRITICAL,
    "Urgent": ACCENT,
    "Moderate": WARNING,
    "Normal": SAFE,
}

CUSTOM_CSS = """
<style>
    .block-container { padding-top: 1.5rem; padding-bottom: 2.5rem; }
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 16px 18px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        margin-bottom: 8px;
    }
    .kpi-label {
        font-size: 0.78rem;
        font-weight: 600;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 4px;
    }
    .kpi-value {
        font-size: 1.55rem;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.2;
    }
    .kpi-sub {
        font-size: 0.78rem;
        color: #475569;
        margin-top: 4px;
    }
    .info-banner {
        background: #EFF6FF;
        border-left: 4px solid #1F4E79;
        border-radius: 6px;
        padding: 12px 16px;
        color: #1E3A5F;
        font-size: 0.88rem;
        margin-bottom: 14px;
    }
    .warn-banner {
        background: #FFF7ED;
        border-left: 4px solid #E07A5F;
        border-radius: 6px;
        padding: 12px 16px;
        color: #7C2D12;
        font-size: 0.88rem;
        margin-bottom: 14px;
    }
    .section-title {
        font-size: 1.08rem;
        font-weight: 700;
        color: #1E293B;
        margin-top: 12px;
        margin-bottom: 6px;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ======================================================================
# Helper Functions
# ======================================================================
def fmt_inr(value: float, compact: bool = False) -> str:
    """Format numeric value as ₹ (Indian Rupee symbol)."""
    if pd.isna(value):
        return "N/A"
    if compact:
        abs_v = abs(value)
        if abs_v >= 1e7:
            return f"₹{value / 1e7:,.2f} Cr"
        if abs_v >= 1e5:
            return f"₹{value / 1e5:,.2f} L"
        return f"₹{value:,.0f}"
    return f"₹{value:,.2f}"


def kpi_card(label: str, value: str, sub: str = "") -> None:
    sub_html = f'<div class="kpi-sub">{sub}</div>' if sub else ""
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def style_plotly(fig: go.Figure, height: int = 380) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=32, r=24, t=48, b=36),
        font=dict(family="Segoe UI, Arial, sans-serif", color="#1E293B", size=12),
        title_font=dict(size=15, color="#0F172A"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


# ======================================================================
# Cached Data Loaders (Load Each CSV Once)
# ======================================================================
@st.cache_data(show_spinner="Loading inventory & risk dataset...")
def load_inventory_data() -> pd.DataFrame:
    df = pd.read_csv(RISK_RESULTS_CSV)
    df["Date"] = pd.to_datetime(df["Date"])
    df["YearMonth"] = df["Date"].dt.to_period("M").astype(str)
    return df


@st.cache_data(show_spinner=False)
def load_risk_summary() -> pd.DataFrame:
    return pd.read_csv(RISK_SUMMARY_CSV)


@st.cache_data(show_spinner=False)
def load_reorder_data() -> pd.DataFrame:
    return pd.read_csv(REORDER_CSV)


@st.cache_data(show_spinner=False)
def load_ml_artifacts() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    metrics = pd.read_csv(ML_METRICS_CSV)
    sens = pd.read_csv(ML_SENS_CSV)
    preds = pd.read_csv(ML_PREDS_CSV)
    preds["Date"] = pd.to_datetime(preds["Date"])
    meta = json.loads(ML_META_JSON.read_text(encoding="utf-8"))
    return metrics, sens, preds, meta


# Load once into memory via cache
inv_df = load_inventory_data()
risk_summary_df = load_risk_summary()
reorder_df = load_reorder_data()
ml_metrics_df, ml_sens_df, ml_preds_df, ml_meta = load_ml_artifacts()


# ======================================================================
# Sidebar Navigation & Global Filters
# ======================================================================
st.sidebar.markdown("## 📦 Inventory Analytics")
st.sidebar.caption("Retail Inventory & Stock-Out Analysis System")

PAGES = [
    "Project Overview",
    "Sales Analytics",
    "Inventory Monitoring",
    "Stock-Out Risk Analysis",
    "Reorder Recommendations",
    "Demand Forecasting",
    "Model Performance",
]
page = st.sidebar.radio("Navigate", PAGES, index=0)

st.sidebar.divider()
st.sidebar.markdown("### Filters")
min_date = inv_df["Date"].min().date()
max_date = inv_df["Date"].max().date()
date_range = st.sidebar.date_input(
    "Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)
if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date

all_stores = sorted(inv_df["Store ID"].unique())
selected_stores = st.sidebar.multiselect("Store ID", all_stores, default=all_stores)

all_categories = sorted(inv_df["Category"].unique())
selected_categories = st.sidebar.multiselect("Category (transaction-level)", all_categories, default=all_categories)

# Apply global filters safely
if not selected_stores:
    selected_stores = all_stores
if not selected_categories:
    selected_categories = all_categories

filtered_df = inv_df[
    (inv_df["Date"].dt.date >= start_date)
    & (inv_df["Date"].dt.date <= end_date)
    & (inv_df["Store ID"].isin(selected_stores))
    & (inv_df["Category"].isin(selected_categories))
].copy()

st.sidebar.divider()
st.sidebar.caption(
    f"Showing **{len(filtered_df):,}** of **{len(inv_df):,}** records.\n\n"
    "ℹ️ *Assumptions:* Lead Time = **7 days**, Z = **1.65** (not actual supplier data). "
    "Raw prices have no currency tag; shown in **₹** for portfolio display."
)

if filtered_df.empty:
    st.warning("No records match the current filter selection. Please widen your Date, Store, or Category filters.")
    st.stop()


# ======================================================================
# PAGE 1: PROJECT OVERVIEW
# ======================================================================
if page == "Project Overview":
    st.title("Retail Inventory & Stock-Out Analysis")
    st.caption("End-to-end analytics dashboard covering data quality, sales, inventory risk, reorder planning, and leak-free ML forecasting.")

    st.markdown(
        '<div class="info-banner">'
        '<strong>Important Disclosures:</strong> '
        '(1) Reorder calculations use configurable assumptions (<strong>Lead Time = 7 days</strong>, <strong>Service Level Z = 1.65</strong> ≈ 95%) — NOT actual supplier contracts. '
        '(2) In this synthetic dataset, <strong>Category</strong> and <strong>Region</strong> vary over time for the same Product ID / Store ID. '
        '(3) The raw CSV has no currency symbol; revenue values are formatted in <strong>₹</strong> for portfolio display without FX conversion. '
        '(4) Strict leak-free next-day ML models achieve <strong>Test R² ≈ 0.00</strong> — reported honestly below.'
        '</div>',
        unsafe_allow_html=True,
    )

    total_rev = float(filtered_df["Revenue"].sum())
    total_units = int(filtered_df["Units Sold"].sum())
    avg_inv = float(filtered_df["Inventory Level"].mean())
    high_risk_cnt = int((filtered_df["Stock-Out Risk"] == "High Risk").sum())
    high_risk_pct = (high_risk_cnt / len(filtered_df)) * 100
    neg_flag_cnt = int(filtered_df["Negative Forecast Flag"].sum())

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        kpi_card("Total Net Revenue", fmt_inr(total_rev, compact=True), fmt_inr(total_rev))
    with c2:
        kpi_card("Total Units Sold", f"{total_units:,}", f"{filtered_df['Units Sold'].mean():.1f} avg/record")
    with c3:
        kpi_card("Avg Inventory", f"{avg_inv:,.1f}", "Units per record")
    with c4:
        kpi_card("High-Risk Records", f"{high_risk_cnt:,}", f"{high_risk_pct:.2f}% of filtered rows")
    with c5:
        kpi_card("Flagged Neg. Forecasts", f"{neg_flag_cnt:,}", "Preserved + cleaned ≥ 0")

    col_left, col_right = st.columns([1.3, 1])
    with col_left:
        monthly = (
            filtered_df.groupby("YearMonth", as_index=False)
            .agg(Revenue=("Revenue", "sum"), Days=("Date", "nunique"))
        )
        monthly_full = monthly[monthly["Days"] >= 28]
        fig = px.area(
            monthly_full,
            x="YearMonth",
            y="Revenue",
            title="Monthly Net Revenue Trend (Full Months)",
            labels={"YearMonth": "Month", "Revenue": "Net Revenue (₹)"},
            color_discrete_sequence=[PRIMARY],
        )
        fig.update_traces(mode="lines+markers", line=dict(width=2.4))
        fig.update_yaxes(tickprefix="₹")
        st.plotly_chart(style_plotly(fig, 350), width="stretch")
        st.caption("Partial month `2024-01` (1 day only) is excluded from this trend line to avoid a misleading drop.")

    with col_right:
        risk_counts = filtered_df["Stock-Out Risk"].value_counts().reindex(["High Risk", "Medium Risk", "Low Risk"], fill_value=0).reset_index()
        risk_counts.columns = ["Risk Tier", "Records"]
        fig = px.pie(
            risk_counts,
            names="Risk Tier",
            values="Records",
            hole=0.52,
            title="Stock-Out Risk Distribution",
            color="Risk Tier",
            color_discrete_map=RISK_COLORS,
        )
        st.plotly_chart(style_plotly(fig, 350), width="stretch")

    st.markdown('<div class="section-title">Project Pipeline Summary</div>', unsafe_allow_html=True)
    overview_tbl = pd.DataFrame(
        [
            {"Phase": "1. Data Quality", "Output": "cleaned_inventory.csv + report", "Key Finding": "73,100 rows preserved, 0 nulls/dups, 673 negative forecasts flagged"},
            {"Phase": "2. Advanced EDA", "Output": "10 PNG charts + summary", "Key Finding": "Balanced categories (2.87% spread); flat sales across 0–20% discounts"},
            {"Phase": "3. Risk & Reorder", "Output": "risk & reorder CSVs (100 SKUs)", "Key Finding": "0 negative coverage; 92 Critical & 8 Urgent pairs (7d / Z=1.65 assumption)"},
            {"Phase": "4. ML Forecasting", "Output": "Linear Regression pipeline", "Key Finding": f"Honest leak-free Test RMSE={ml_meta['selected_test_metrics']['RMSE']:.2f}, R²={ml_meta['selected_test_metrics']['R2']:.4f}"},
            {"Phase": "5. SQLite DB", "Output": "sql/inventory.db + 8 queries", "Key Finding": "7 tables, 6 indexes, 0 FK violations, exact Python-vs-SQL parity"},
            {"Phase": "6. BI & Web App", "Output": "Power BI CSVs + Streamlit app", "Key Finding": "8 star-schema CSVs ready (no .pbix created) + 7 interactive pages"},
        ]
    )
    st.dataframe(overview_tbl, width="stretch", hide_index=True)

    st.download_button(
        "Download Filtered Inventory Data (CSV)",
        data=to_csv_bytes(filtered_df.drop(columns=["YearMonth"])),
        file_name="filtered_inventory.csv",
        mime="text/csv",
    )


# ======================================================================
# PAGE 2: SALES ANALYTICS
# ======================================================================
elif page == "Sales Analytics":
    st.title("Sales Analytics")
    st.caption("Explore revenue, unit volume, store/region performance, seasonality, and observed discount associations.")

    total_rev = float(filtered_df["Revenue"].sum())
    gross_rev = float((filtered_df["Units Sold"] * filtered_df["Price"]).sum())
    disc_given = gross_rev - total_rev
    total_units = int(filtered_df["Units Sold"].sum())

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("Net Revenue", fmt_inr(total_rev, compact=True), fmt_inr(total_rev))
    with c2:
        kpi_card("Gross Revenue", fmt_inr(gross_rev, compact=True), "Before discounts")
    with c3:
        kpi_card("Discount Value", fmt_inr(disc_given, compact=True), f"{(disc_given / gross_rev * 100) if gross_rev else 0:.2f}% of gross")
    with c4:
        kpi_card("Total Units Sold", f"{total_units:,}", f"Avg effective price ₹{filtered_df['Effective Price'].mean():.2f}")

    # Monthly trend toggle
    exclude_partial = st.checkbox("Exclude partial month 2024-01 (1 day only) from monthly trend", value=True)
    monthly = filtered_df.groupby("YearMonth", as_index=False).agg(Revenue=("Revenue", "sum"), Units=("Units Sold", "sum"), Days=("Date", "nunique"))
    if exclude_partial:
        monthly = monthly[monthly["Days"] >= 28]
    fig_trend = px.line(
        monthly,
        x="YearMonth",
        y="Revenue",
        markers=True,
        title="Monthly Net Revenue Trend",
        labels={"YearMonth": "Month", "Revenue": "Net Revenue (₹)"},
        color_discrete_sequence=[PRIMARY],
    )
    fig_trend.update_yaxes(tickprefix="₹")
    st.plotly_chart(style_plotly(fig_trend, 360), width="stretch")

    c_left, c_right = st.columns(2)
    with c_left:
        cat_df = filtered_df.groupby("Category", as_index=False).agg(Revenue=("Revenue", "sum"), Units=("Units Sold", "sum")).sort_values("Revenue", ascending=False)
        fig_cat = px.bar(
            cat_df,
            x="Category",
            y="Revenue",
            text_auto=".3s",
            title="Category-Wise Net Revenue (Transaction-Level)",
            labels={"Revenue": "Net Revenue (₹)"},
            color="Category",
            color_discrete_sequence=[PRIMARY, SECONDARY, "#4EA8DE", ACCENT, SAFE],
        )
        fig_cat.update_yaxes(tickprefix="₹")
        fig_cat.update_layout(showlegend=False)
        st.plotly_chart(style_plotly(fig_cat, 360), width="stretch")

    with c_right:
        store_df = filtered_df.groupby("Store ID", as_index=False).agg(Revenue=("Revenue", "sum"), Units=("Units Sold", "sum")).sort_values("Revenue", ascending=False)
        fig_store = px.bar(
            store_df,
            x="Store ID",
            y="Revenue",
            text_auto=".3s",
            title="Store-Wise Net Revenue",
            labels={"Revenue": "Net Revenue (₹)"},
            color_discrete_sequence=[SECONDARY],
        )
        fig_store.update_yaxes(tickprefix="₹")
        st.plotly_chart(style_plotly(fig_store, 360), width="stretch")

    c_left2, c_right2 = st.columns(2)
    with c_left2:
        top10 = filtered_df.groupby("Product ID", as_index=False).agg(Units=("Units Sold", "sum"), Revenue=("Revenue", "sum")).sort_values("Units", ascending=False).head(10).sort_values("Units", ascending=True)
        fig_top = px.bar(
            top10,
            x="Units",
            y="Product ID",
            orientation="h",
            title="Top 10 Products by Units Sold",
            labels={"Units": "Total Units Sold"},
            color_discrete_sequence=[PRIMARY],
        )
        st.plotly_chart(style_plotly(fig_top, 370), width="stretch")
        st.caption("Note: Each Product ID spans multiple categories over time in this synthetic dataset.")

    with c_right2:
        reg_df = filtered_df.groupby("Region", as_index=False).agg(Revenue=("Revenue", "sum"), Units=("Units Sold", "sum")).sort_values("Revenue", ascending=False)
        fig_reg = px.bar(
            reg_df,
            x="Region",
            y="Revenue",
            text_auto=".3s",
            title="Region-Wise Net Revenue (Transaction-Level)",
            labels={"Revenue": "Net Revenue (₹)"},
            color="Region",
            color_discrete_sequence=[PRIMARY, SECONDARY, "#4EA8DE", SAFE],
        )
        fig_reg.update_yaxes(tickprefix="₹")
        fig_reg.update_layout(showlegend=False)
        st.plotly_chart(style_plotly(fig_reg, 370), width="stretch")
        st.caption("Note: Store IDs appear across all 4 regions over time; Region is NOT a fixed store attribute.")

    c_left3, c_right3 = st.columns(2)
    with c_left3:
        disc_df = filtered_df.groupby("Discount", as_index=False).agg(Avg_Units=("Units Sold", "mean"), Avg_Revenue=("Revenue", "mean"))
        disc_df["Discount Label"] = disc_df["Discount"].astype(int).astype(str) + "%"
        fig_disc = px.bar(
            disc_df,
            x="Discount Label",
            y="Avg_Revenue",
            title="Discount vs Avg Net Revenue per Record (Non-Causal)",
            labels={"Discount Label": "Discount Level", "Avg_Revenue": "Avg Net Revenue (₹)"},
            color_discrete_sequence=[ACCENT],
        )
        fig_disc.update_yaxes(tickprefix="₹")
        st.plotly_chart(style_plotly(fig_disc, 350), width="stretch")
        st.caption("Observational association only — does not prove discounts caused sales changes.")

    with c_right3:
        season_order = ["Spring", "Summer", "Autumn", "Winter"]
        s_df = filtered_df.groupby("Seasonality", as_index=False).agg(Revenue=("Revenue", "sum"), Avg_Units=("Units Sold", "mean"))
        s_df["Seasonality"] = pd.Categorical(s_df["Seasonality"], categories=season_order, ordered=True)
        s_df = s_df.sort_values("Seasonality")
        fig_s = px.bar(
            s_df,
            x="Seasonality",
            y="Revenue",
            title="Seasonal Net Revenue",
            labels={"Revenue": "Net Revenue (₹)"},
            color="Seasonality",
            color_discrete_sequence=[SAFE, "#E9C46A", ACCENT, SECONDARY],
        )
        fig_s.update_yaxes(tickprefix="₹")
        fig_s.update_layout(showlegend=False)
        st.plotly_chart(style_plotly(fig_s, 350), width="stretch")

    st.download_button(
        "Download Category Sales Summary (CSV)",
        data=to_csv_bytes(cat_df),
        file_name="category_sales_summary.csv",
        mime="text/csv",
    )


# ======================================================================
# PAGE 3: INVENTORY MONITORING
# ======================================================================
elif page == "Inventory Monitoring":
    st.title("Inventory Monitoring")
    st.caption("Track stock distributions, demand-versus-inventory gaps, and the lowest-stock store-product pairs.")

    latest_date = filtered_df["Date"].max()
    latest_snap = filtered_df[filtered_df["Date"] == latest_date].copy()
    valid_cov = filtered_df["Inventory Coverage"].dropna()

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("Avg Inventory", f"{filtered_df['Inventory Level'].mean():,.1f}", "Units per record")
    with c2:
        kpi_card("Avg Cleaned Forecast", f"{filtered_df['Demand Forecast Cleaned'].mean():,.1f}", "Non-negative demand")
    with c3:
        kpi_card("Median Coverage Ratio", f"{valid_cov.median():,.2f}×" if len(valid_cov) else "N/A", "Inventory ÷ Forecast")
    with c4:
        kpi_card("Latest Snapshot Date", latest_date.strftime("%Y-%m-%d"), f"{len(latest_snap)} records")

    c_left, c_right = st.columns(2)
    with c_left:
        fig_hist = px.histogram(
            filtered_df,
            x="Inventory Level",
            nbins=30,
            title="Inventory Level Distribution",
            labels={"Inventory Level": "Daily Inventory Level (Units)"},
            color_discrete_sequence=[SECONDARY],
        )
        st.plotly_chart(style_plotly(fig_hist, 360), width="stretch")

    with c_right:
        cat_inv = filtered_df.groupby("Category", as_index=False)["Inventory Level"].mean().sort_values("Inventory Level", ascending=False)
        fig_ci = px.bar(
            cat_inv,
            x="Category",
            y="Inventory Level",
            title="Average Inventory by Category",
            labels={"Inventory Level": "Average Units"},
            color_discrete_sequence=[PRIMARY],
        )
        st.plotly_chart(style_plotly(fig_ci, 360), width="stretch")

    sample_n = min(3000, len(filtered_df))
    scatter_df = filtered_df.sample(n=sample_n, random_state=42)
    fig_sc = px.scatter(
        scatter_df,
        x="Demand Forecast Cleaned",
        y="Inventory Level",
        color="Stock-Out Risk",
        color_discrete_map=RISK_COLORS,
        opacity=0.55,
        title=f"Cleaned Demand Forecast vs Inventory Level ({sample_n:,}-row sample)",
        labels={"Demand Forecast Cleaned": "Cleaned Demand Forecast (Units)", "Inventory Level": "Inventory Level (Units)"},
        hover_data=["Date", "Store ID", "Product ID", "Inventory Coverage"],
    )
    max_axis = max(float(scatter_df["Demand Forecast Cleaned"].max()), float(scatter_df["Inventory Level"].max()), 100)
    fig_sc.add_shape(type="line", x0=0, y0=0, x1=max_axis, y1=max_axis, line=dict(color="#0F172A", width=1.6, dash="dash"))
    st.plotly_chart(style_plotly(fig_sc, 420), width="stretch")

    st.markdown(f'<div class="section-title">Lowest-Inventory Pairs on Latest Filtered Date ({latest_date.strftime("%Y-%m-%d")})</div>', unsafe_allow_html=True)
    low_tbl = latest_snap[["Date", "Store ID", "Product ID", "Category", "Region", "Inventory Level", "Demand Forecast Cleaned", "Inventory Coverage", "Stock-Out Risk"]].sort_values("Inventory Level").head(20)
    st.dataframe(low_tbl, width="stretch", hide_index=True)

    st.download_button(
        "Download Latest Snapshot Inventory (CSV)",
        data=to_csv_bytes(latest_snap),
        file_name="latest_inventory_snapshot.csv",
        mime="text/csv",
    )


# ======================================================================
# PAGE 4: STOCK-OUT RISK ANALYSIS
# ======================================================================
elif page == "Stock-Out Risk Analysis":
    st.title("Stock-Out Risk Analysis")
    st.caption("Historical risk frequency computed using non-negative `Demand Forecast Cleaned` (0 negative coverage values).")

    st.markdown(
        '<div class="info-banner">'
        '<strong>Stock-Out Risk Rules (Historical Record-Level):</strong> '
        '<strong>High Risk</strong>: Inventory ≤ Cleaned Forecast &nbsp;|&nbsp; '
        '<strong>Medium Risk</strong>: Forecast &lt; Inventory ≤ 1.5 × Forecast &nbsp;|&nbsp; '
        '<strong>Low Risk</strong>: Inventory &gt; 1.5 × Forecast. '
        'Zero-forecast rows map Coverage safely to <code>N/A</code> (never negative or infinity).'
        '</div>',
        unsafe_allow_html=True,
    )

    rc = filtered_df["Stock-Out Risk"].value_counts()
    hr = int(rc.get("High Risk", 0))
    mr = int(rc.get("Medium Risk", 0))
    lr = int(rc.get("Low Risk", 0))
    total = len(filtered_df)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("High Risk Records", f"{hr:,}", f"{hr / total * 100:.2f}% of filtered")
    with c2:
        kpi_card("Medium Risk Records", f"{mr:,}", f"{mr / total * 100:.2f}% of filtered")
    with c3:
        kpi_card("Low Risk Records", f"{lr:,}", f"{lr / total * 100:.2f}% of filtered")
    with c4:
        kpi_card("Zero-Forecast Rows", f"{int((filtered_df['Demand Forecast Cleaned'] == 0).sum()):,}", "Coverage set safely to NaN")

    c_left, c_right = st.columns(2)
    with c_left:
        st_risk = (
            filtered_df.groupby("Store ID", as_index=False)
            .agg(Total=("Stock-Out Risk", "count"), High=("Stock-Out Risk", lambda s: (s == "High Risk").sum()))
        )
        st_risk["High Risk %"] = (st_risk["High"] / st_risk["Total"] * 100).round(2)
        fig_sr = px.bar(
            st_risk,
            x="Store ID",
            y="High Risk %",
            text="High Risk %",
            title="High Stock-Out Risk Rate (%) by Store ID",
            color_discrete_sequence=["#D9534F"],
        )
        fig_sr.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
        st.plotly_chart(style_plotly(fig_sr, 360), width="stretch")

    with c_right:
        cat_risk = (
            filtered_df.groupby("Category", as_index=False)
            .agg(Total=("Stock-Out Risk", "count"), High=("Stock-Out Risk", lambda s: (s == "High Risk").sum()))
        )
        cat_risk["High Risk %"] = (cat_risk["High"] / cat_risk["Total"] * 100).round(2)
        cat_risk = cat_risk.sort_values("High Risk %", ascending=False)
        fig_cr = px.bar(
            cat_risk,
            x="Category",
            y="High Risk %",
            text="High Risk %",
            title="High Stock-Out Risk Rate (%) by Category",
            color_discrete_sequence=["#C0392B"],
        )
        fig_cr.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
        st.plotly_chart(style_plotly(fig_cr, 360), width="stretch")

    # Store × Product heatmap from filtered data
    pair_hr = (
        filtered_df.assign(is_hr=(filtered_df["Stock-Out Risk"] == "High Risk").astype(int))
        .groupby(["Store ID", "Product ID"], as_index=False)["is_hr"]
        .sum()
    )
    heat_pivot = pair_hr.pivot(index="Store ID", columns="Product ID", values="is_hr").fillna(0)
    fig_hm = px.imshow(
        heat_pivot,
        text_auto=True,
        aspect="auto",
        color_continuous_scale="YlOrRd",
        title="High-Risk Days Heatmap (Store ID × Product ID, Filtered Range)",
        labels=dict(x="Product ID", y="Store ID", color="High-Risk Days"),
    )
    st.plotly_chart(style_plotly(fig_hm, 360), width="stretch")

    # Full 100-pair summary table
    st.markdown('<div class="section-title">Store-Product Risk Summary (Full Historical Dataset, 100 Unique Pairs)</div>', unsafe_allow_html=True)
    rs_filt = risk_summary_df[risk_summary_df["Store ID"].isin(selected_stores)].copy()
    st.dataframe(rs_filt, width="stretch", hide_index=True)

    st.download_button(
        "Download Store-Product Risk Summary (CSV)",
        data=to_csv_bytes(rs_filt),
        file_name="stockout_high_risk_summary.csv",
        mime="text/csv",
    )


# ======================================================================
# PAGE 5: REORDER RECOMMENDATIONS
# ======================================================================
elif page == "Reorder Recommendations":
    st.title("Reorder Recommendations")
    st.caption("Safety-stock and reorder-point planning across all 100 unique `Store ID + Product ID` pairs.")

    st.markdown(
        '<div class="warn-banner">'
        '<strong>Assumption Disclosure (NOT Actual Supplier Data):</strong> '
        'The raw dataset has no supplier lead-time or SLA columns. Default verified recommendations use '
        '<strong><code>LEAD_TIME_DAYS = 7</code></strong> and <strong><code>SERVICE_LEVEL_Z = 1.65</code></strong> (~95% cycle service level), '
        'with 30-day historical velocity from <code>2023-12-02</code> to <code>2023-12-31</code>. '
        'Adjust the interactive sliders below to explore "what-if" scenarios.'
        '</div>',
        unsafe_allow_html=True,
    )

    sim_c1, sim_c2 = st.columns(2)
    with sim_c1:
        lead_time = st.slider("Assumed Lead Time (Days)", min_value=1, max_value=14, value=7, step=1)
    with sim_c2:
        service_z = st.selectbox(
            "Assumed Cycle Service Level (Z-score)",
            options=[1.28, 1.65, 1.96, 2.33],
            index=1,
            format_func=lambda z: {1.28: "1.28 (~90%)", 1.65: "1.65 (~95% — default)", 1.96: "1.96 (~97.5%)", 2.33: "2.33 (~99%)"}[z],
        )

    # Recompute transparently using exact Phase 3B formulas (matches CSV 100% when 7 & 1.65)
    sim = reorder_df[reorder_df["Store ID"].isin(selected_stores)].copy()
    sim["Safety Stock"] = (service_z * sim["Daily Sales Std (30d)"] * np.sqrt(lead_time)).round(2)
    sim["Reorder Point"] = ((sim["Avg Daily Demand (30d)"] * lead_time) + sim["Safety Stock"]).round(2)
    sim["Recommended Reorder Quantity"] = (sim["Reorder Point"] - sim["Current Inventory"]).clip(lower=0.0).round(2)

    def _prio(r):
        if r["Current Inventory"] <= r["Safety Stock"]:
            return "Critical", "Below Safety Stock"
        elif r["Current Inventory"] <= r["Reorder Point"]:
            return "Urgent", "Below Reorder Point"
        elif r["Current Inventory"] <= 1.25 * r["Reorder Point"]:
            return "Moderate", "Near Reorder Point"
        return "Normal", "Sufficient Stock"

    ps = sim.apply(_prio, axis=1)
    sim["Reorder Priority"] = [x[0] for x in ps]
    sim["Inventory Status"] = [x[1] for x in ps]

    # Sort by priority urgency
    rank = {"Critical": 0, "Urgent": 1, "Moderate": 2, "Normal": 3}
    sim = sim.sort_values(by="Recommended Reorder Quantity", ascending=False)
    sim = sim.sort_values(by="Reorder Priority", key=lambda s: s.map(rank), kind="mergesort")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("Pairs Evaluated", f"{len(sim)}", "Zero-reorder rows kept")
    with c2:
        kpi_card("Total Reorder Units", f"{sim['Recommended Reorder Quantity'].sum():,.2f}", f"LT={lead_time}d, Z={service_z}")
    with c3:
        kpi_card("Critical Pairs", f"{int((sim['Reorder Priority'] == 'Critical').sum())}", "Inv ≤ Safety Stock")
    with c4:
        kpi_card("Urgent Pairs", f"{int((sim['Reorder Priority'] == 'Urgent').sum())}", "Safety Stock < Inv ≤ ROP")

    c_left, c_right = st.columns([1, 1.5])
    with c_left:
        p_counts = sim["Reorder Priority"].value_counts().reindex(["Critical", "Urgent", "Moderate", "Normal"], fill_value=0).reset_index()
        p_counts.columns = ["Priority", "Pairs"]
        fig_p = px.bar(
            p_counts,
            x="Priority",
            y="Pairs",
            text="Pairs",
            title="Store-Product Pairs by Reorder Priority",
            color="Priority",
            color_discrete_map=PRIORITY_COLORS,
        )
        fig_p.update_layout(showlegend=False)
        st.plotly_chart(style_plotly(fig_p, 370), width="stretch")

    with c_right:
        top15 = sim.head(15).copy()
        top15["SKU"] = top15["Store ID"] + " - " + top15["Product ID"]
        top15 = top15.sort_values("Recommended Reorder Quantity", ascending=True)
        fig_rq = px.bar(
            top15,
            x="Recommended Reorder Quantity",
            y="SKU",
            orientation="h",
            title="Top 15 Pairs by Recommended Reorder Qty",
            color="Reorder Priority",
            color_discrete_map=PRIORITY_COLORS,
        )
        st.plotly_chart(style_plotly(fig_rq, 370), width="stretch")

    st.markdown('<div class="section-title">All Recommendations (Historical Risk Kept Separate from Current Reorder Priority)</div>', unsafe_allow_html=True)
    display_cols = [
        "Snapshot Date", "Store ID", "Product ID", "Latest Category", "Current Inventory",
        "Avg Daily Demand (30d)", "Daily Sales Std (30d)", "Inventory Coverage (Days)",
        "Safety Stock", "Reorder Point", "Recommended Reorder Quantity",
        "Reorder Priority", "Inventory Status", "Hist High Risk Days", "Historical Risk Tier",
    ]
    st.dataframe(sim[display_cols], width="stretch", hide_index=True)

    st.download_button(
        "Download Reorder Recommendations (CSV)",
        data=to_csv_bytes(sim[display_cols]),
        file_name=f"reorder_recommendations_LT{lead_time}_Z{service_z}.csv",
        mime="text/csv",
    )


# ======================================================================
# PAGE 6: DEMAND FORECASTING
# ======================================================================
elif page == "Demand Forecasting":
    st.title("Demand Forecasting (Next-Day Predictions)")
    st.caption(f"Chronological test-period predictions from the selected leak-free model: **{ml_meta['selected_model']}**.")

    st.markdown(
        '<div class="warn-banner">'
        f'<strong>Honest Model Disclaimer:</strong> The selected leak-free next-day model (<strong>{ml_meta["selected_model"]}</strong>) '
        f'achieves <strong>Test R² = {ml_meta["selected_test_metrics"]["R2"]:.4f}</strong> '
        f'(essentially equal to the naive mean baseline). Because historical lags in this synthetic dataset have near-zero correlation '
        'with tomorrow’s sales (<code>|r| &lt; 0.005</code>), predictions remain close to the historical average. '
        'Do <strong>not</strong> rely on this model for automated purchasing without richer real-world demand drivers.'
        '</div>',
        unsafe_allow_html=True,
    )

    p_filt = ml_preds_df[ml_preds_df["Store ID"].isin(selected_stores)].copy()
    mae_val = float(p_filt["Absolute Error"].mean())
    rmse_val = float(np.sqrt((p_filt["Error (Actual - Pred)"] ** 2).mean()))
    bias_val = float(p_filt["Error (Actual - Pred)"].mean())

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("Selected Model", ml_meta["selected_model"], "Horizon: 1 day ahead")
    with c2:
        kpi_card("Test MAE", f"{mae_val:.2f}", "Units (filtered stores)")
    with c3:
        kpi_card("Test RMSE", f"{rmse_val:.2f}", "Units (filtered stores)")
    with c4:
        kpi_card("Mean Error (Bias)", f"{bias_val:.2f}", "Actual − Predicted")

    daily_agg = p_filt.groupby("Date", as_index=False).agg(
        Actual=("Actual Units Sold", "sum"),
        Predicted=("Predicted Units Sold", "sum"),
    )
    fig_agg = go.Figure()
    fig_agg.add_trace(go.Scatter(x=daily_agg["Date"], y=daily_agg["Actual"], mode="lines", name="Actual Daily Units", line=dict(color=PRIMARY, width=1.8)))
    fig_agg.add_trace(go.Scatter(x=daily_agg["Date"], y=daily_agg["Predicted"], mode="lines", name="Predicted Daily Units", line=dict(color=ACCENT, width=2.2, dash="dash")))
    fig_agg.update_layout(title="Actual vs Predicted Daily Total Units Sold (Test Period)", xaxis_title="Date", yaxis_title="Total Units Sold")
    st.plotly_chart(style_plotly(fig_agg, 370), width="stretch")

    st.markdown('<div class="section-title">Inspect a Single Store + Product Pair</div>', unsafe_allow_html=True)
    sc1, sc2 = st.columns(2)
    with sc1:
        pick_store = st.selectbox("Select Store ID", sorted(p_filt["Store ID"].unique()))
    with sc2:
        pick_prod = st.selectbox("Select Product ID", sorted(p_filt["Product ID"].unique()))

    sku_pred = p_filt[(p_filt["Store ID"] == pick_store) & (p_filt["Product ID"] == pick_prod)].sort_values("Date")
    fig_sku = go.Figure()
    fig_sku.add_trace(go.Scatter(x=sku_pred["Date"], y=sku_pred["Actual Units Sold"], mode="lines+markers", name="Actual", line=dict(color=PRIMARY, width=1.5), marker=dict(size=4)))
    fig_sku.add_trace(go.Scatter(x=sku_pred["Date"], y=sku_pred["Predicted Units Sold"], mode="lines", name="Predicted", line=dict(color=ACCENT, width=2.2, dash="dash")))
    fig_sku.update_layout(title=f"Next-Day Forecast vs Actual: {pick_store} - {pick_prod}", xaxis_title="Date", yaxis_title="Units Sold")
    st.plotly_chart(style_plotly(fig_sku, 350), width="stretch")

    fig_err = px.histogram(
        p_filt,
        x="Error (Actual - Pred)",
        nbins=40,
        title="Prediction Error Distribution (Actual − Predicted)",
        color_discrete_sequence=[SECONDARY],
    )
    fig_err.add_vline(x=0, line_dash="dash", line_color="#0F172A")
    st.plotly_chart(style_plotly(fig_err, 320), width="stretch")

    st.download_button(
        "Download Test Predictions (CSV)",
        data=to_csv_bytes(p_filt),
        file_name="ml_test_predictions.csv",
        mime="text/csv",
    )


# ======================================================================
# PAGE 7: MODEL PERFORMANCE
# ======================================================================
elif page == "Model Performance":
    st.title("Model Performance & Leakage Audit")
    st.caption("Transparent comparison of baselines, ML models, diagnostic sensitivity check, and leakage safeguards.")

    st.markdown(
        '<div class="warn-banner">'
        '<strong>Why is Test R² ≈ 0?</strong> All lag/rolling correlations with next-day <code>Units Sold</code> are '
        'below <code>|r| = 0.005</code>. The separate diagnostic check below shows that adding day-<code>t</code> '
        '<code>Inventory Level</code> raises R² from <strong>-0.0001</strong> to <strong>0.3401</strong> — explaining why '
        'the original baseline V2 scored ~0.325 (because sales are capped by same-day stock).'
        '</div>',
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("Selected Model", ml_meta["selected_model"], "Best RMSE/MAE among ML")
    with c2:
        kpi_card("Selected Test MAE", f"{ml_meta['selected_test_metrics']['MAE']:.2f}", f"Train rows: {ml_meta['train_rows']:,}")
    with c3:
        kpi_card("Selected Test RMSE", f"{ml_meta['selected_test_metrics']['RMSE']:.2f}", f"Test rows: {ml_meta['test_rows']:,}")
    with c4:
        kpi_card("Selected Test R²", f"{ml_meta['selected_test_metrics']['R2']:.4f}", "Honest leak-free score")

    c_left, c_right = st.columns(2)
    with c_left:
        fig_rmse = px.bar(
            ml_metrics_df,
            x="Model",
            y=["Test_MAE", "Test_RMSE"],
            barmode="group",
            title="Test MAE & RMSE Comparison (Lower is Better)",
            labels={"value": "Error (Units)", "variable": "Metric"},
            color_discrete_sequence=[SECONDARY, PRIMARY],
        )
        fig_rmse.update_xaxes(tickangle=-18)
        st.plotly_chart(style_plotly(fig_rmse, 380), width="stretch")

    with c_right:
        fig_r2 = px.bar(
            ml_metrics_df,
            x="Model",
            y="Test_R2",
            text="Test_R2",
            title="Test R² Score Comparison (Higher is Better)",
            color="Selected",
            color_discrete_map={True: PRIMARY, False: "#94A3B8"},
        )
        fig_r2.update_traces(texttemplate="%{text:.4f}", textposition="outside")
        fig_r2.add_hline(y=0, line_dash="dash", line_color="#0F172A")
        fig_r2.update_xaxes(tickangle=-18)
        st.plotly_chart(style_plotly(fig_r2, 380), width="stretch")

    st.markdown('<div class="section-title">Full Model Metrics Table (Strict Leak-Free Split)</div>', unsafe_allow_html=True)
    st.dataframe(ml_metrics_df, width="stretch", hide_index=True)

    st.markdown('<div class="section-title">Diagnostic Sensitivity Check (Separate from Primary Model)</div>', unsafe_allow_html=True)
    st.dataframe(ml_sens_df, width="stretch", hide_index=True)

    st.markdown('<div class="section-title">Verified Leakage Safeguards & Assumptions</div>', unsafe_allow_html=True)
    for note in ml_meta["known_ahead_assumptions"]:
        st.markdown(f"- {note}")
    st.markdown(f"- **Excluded leakage columns**: `{', '.join(ml_meta['excluded_columns'])}`")
    st.markdown(
        f"- **Chronological split**: Train `{ml_meta['train_date_range'][0]}` → `{ml_meta['train_date_range'][1]}` "
        f"| Test `{ml_meta['test_date_range'][0]}` → `{ml_meta['test_date_range'][1]}` (zero date overlap)"
    )

    st.download_button(
        "Download Model Metrics (CSV)",
        data=to_csv_bytes(ml_metrics_df),
        file_name="model_metrics.csv",
        mime="text/csv",
    )
