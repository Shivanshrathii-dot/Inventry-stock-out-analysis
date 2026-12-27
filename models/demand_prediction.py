"""
Phase 4A: Leak-Free Next-Day Demand Forecasting Pipeline
--------------------------------------------------------
Project: Inventory and Stock-Out Analysis

TASK DEFINITION:
Predict next-day `Units Sold` (day t) for each `Store ID + Product ID` pair,
using ONLY information available at the end of day t - 1 (plus deterministic
calendar / known-in-advance schedule attributes for day t).

STRICT LEAKAGE SAFEGUARDS:
1. Completely EXCLUDES `Demand Forecast`, `Demand Forecast Cleaned`,
   `Negative Forecast Flag`, `Revenue`, and `Effective Price`.
2. Explicitly sorts by (`Date`, `Store ID`, `Product ID`) before creating features.
3. Lags ALL historical sales and operational/market features by at least 1 day
   strictly within each (`Store ID`, `Product ID`) group:
      - Sales lags & rolling stats (via `shift(1)`): 1d, 7d, 14d lags; 7d/14d/30d rolling means; 7d rolling std
      - Lagged operational/market features: Inventory Level, Units Ordered, Price, Discount,
        Competitor Pricing, Price Difference, Weather Condition, Category, Region
4. Splits chronologically 80:20 by UNIQUE dates (zero date overlap between train and test).
5. Uses a scikit-learn `Pipeline` with `OneHotEncoder(handle_unknown="ignore")` so the
   saved model handles unseen categories safely during deployment (e.g. Streamlit).

NOTE: A separate diagnostic sensitivity check (adding day-t `Inventory Level`)
is run ONLY for comparison to explain why baseline V2 achieved R2 ~ 0.325.
It is NOT used to select the primary leak-free forecasting model.
"""

from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


# Paths relative to project root
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "dataset" / "cleaned_inventory.csv"
MODELS_DIR = BASE_DIR / "models"
MODEL_PATH = MODELS_DIR / "trained_model.joblib"
METADATA_PATH = MODELS_DIR / "model_metadata.json"
METRICS_PATH = MODELS_DIR / "model_metrics.csv"
SENSITIVITY_PATH = MODELS_DIR / "sensitivity_metrics.csv"
PREDICTIONS_PATH = MODELS_DIR / "test_predictions.csv"

# Features that must NEVER enter the model
FORBIDDEN_COLUMNS = {
    "Demand Forecast",
    "Demand Forecast Cleaned",
    "Negative Forecast Flag",
    "Revenue",
    "Effective Price",
    "Units Sold",
    "Inventory Level",       # unlagged day-t
    "Units Ordered",         # unlagged day-t
    "Price",                 # unlagged day-t
    "Discount",              # unlagged day-t
    "Competitor Pricing",    # unlagged day-t
    "Weather Condition",     # unlagged day-t
    "Category",              # unlagged day-t (changes over time in synthetic data)
    "Region",                # unlagged day-t (changes over time in synthetic data)
}

NUMERIC_FEATURES = [
    # Deterministic calendar features for day t
    "Year",
    "Month",
    "Day",
    "DayOfWeek",
    "IsWeekend",
    # Scheduled / known-ahead flag for day t (assumption documented in report)
    "Holiday/Promotion",
    # Historical sales features (strictly <= t-1, per Store ID + Product ID)
    "sales_lag_1",
    "sales_lag_7",
    "sales_lag_14",
    "sales_rolling_mean_7",
    "sales_rolling_std_7",
    "sales_rolling_mean_14",
    "sales_rolling_mean_30",
    # Lagged operational & market features (day t-1, per Store ID + Product ID)
    "inv_lag_1",
    "orders_lag_1",
    "price_lag_1",
    "discount_lag_1",
    "comp_price_lag_1",
    "price_diff_lag_1",
]

CATEGORICAL_FEATURES = [
    "Store ID",
    "Product ID",
    "Seasonality",        # calendar/season known ahead for day t
    "weather_lag_1",      # previous day weather
    "category_lag_1",     # previous day category label
    "region_lag_1",       # previous day region label
]

ALL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET_COL = "Units Sold"


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create strictly leak-free next-day features sorted by (Date, Store ID, Product ID)."""
    work = df.copy()
    work["Date"] = pd.to_datetime(work["Date"])

    # Mandatory explicit chronological sort BEFORE any shift/rolling operation
    work = work.sort_values(["Date", "Store ID", "Product ID"]).reset_index(drop=True)

    # Calendar features for target day t
    work["Year"] = work["Date"].dt.year
    work["Month"] = work["Date"].dt.month
    work["Day"] = work["Date"].dt.day
    work["DayOfWeek"] = work["Date"].dt.day_of_week
    work["IsWeekend"] = (work["DayOfWeek"] >= 5).astype(int)

    # Group strictly by Store ID + Product ID so groups NEVER bleed into one another
    grp = work.groupby(["Store ID", "Product ID"], sort=False)

    # Historical sales features (shift(1) ensures day t NEVER enters its own features)
    work["sales_lag_1"] = grp["Units Sold"].shift(1)
    work["sales_lag_7"] = grp["Units Sold"].shift(7)
    work["sales_lag_14"] = grp["Units Sold"].shift(14)

    shifted_sales = grp["Units Sold"].shift(1)
    work["sales_rolling_mean_7"] = (
        shifted_sales.groupby([work["Store ID"], work["Product ID"]]).transform(
            lambda s: s.rolling(window=7, min_periods=7).mean()
        )
    )
    work["sales_rolling_std_7"] = (
        shifted_sales.groupby([work["Store ID"], work["Product ID"]]).transform(
            lambda s: s.rolling(window=7, min_periods=7).std(ddof=1)
        )
    )
    work["sales_rolling_mean_14"] = (
        shifted_sales.groupby([work["Store ID"], work["Product ID"]]).transform(
            lambda s: s.rolling(window=14, min_periods=14).mean()
        )
    )
    work["sales_rolling_mean_30"] = (
        shifted_sales.groupby([work["Store ID"], work["Product ID"]]).transform(
            lambda s: s.rolling(window=30, min_periods=30).mean()
        )
    )

    # Lag operational, market, weather, and dynamic label features by 1 day
    work["inv_lag_1"] = grp["Inventory Level"].shift(1)
    work["orders_lag_1"] = grp["Units Ordered"].shift(1)
    work["price_lag_1"] = grp["Price"].shift(1)
    work["discount_lag_1"] = grp["Discount"].shift(1)
    work["comp_price_lag_1"] = grp["Competitor Pricing"].shift(1)
    work["price_diff_lag_1"] = work["price_lag_1"] - work["comp_price_lag_1"]
    work["weather_lag_1"] = grp["Weather Condition"].shift(1)
    work["category_lag_1"] = grp["Category"].shift(1)
    work["region_lag_1"] = grp["Region"].shift(1)

    return work


def split_chronologically_by_date(df: pd.DataFrame, train_ratio: float = 0.80) -> tuple[pd.DataFrame, pd.DataFrame, pd.Timestamp]:
    """Split DataFrame chronologically using UNIQUE dates (no date overlap possible)."""
    unique_dates = np.sort(df["Date"].unique())
    split_idx = int(len(unique_dates) * train_ratio)
    cutoff_date = pd.Timestamp(unique_dates[split_idx - 1])

    train_df = df[df["Date"] <= cutoff_date].copy()
    test_df = df[df["Date"] > cutoff_date].copy()

    # Safety assertion: zero overlap
    assert train_df["Date"].max() < test_df["Date"].min(), "Date leakage detected in train/test split!"
    return train_df, test_df, cutoff_date


def make_preprocessor(num_cols: list[str], cat_cols: list[str], scale_numeric: bool = False) -> ColumnTransformer:
    """Create a scikit-learn ColumnTransformer for numeric & categorical features."""
    num_transformer = StandardScaler() if scale_numeric else "passthrough"
    return ColumnTransformer(
        transformers=[
            ("num", num_transformer, num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols),
        ]
    )


def evaluate_predictions(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    """Calculate MAE, RMSE, and R2 metrics."""
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(mean_squared_error(y_true, y_pred) ** 0.5)
    r2 = float(r2_score(y_true, y_pred))
    return {"MAE": round(mae, 4), "RMSE": round(rmse, 4), "R2": round(r2, 4)}


def main() -> None:
    print("========== PHASE 4A: LEAK-FREE DEMAND FORECASTING ==========")

    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Cleaned dataset not found: {DATA_PATH}. Run Phase 1 first.")

    raw_df = pd.read_csv(DATA_PATH)
    print(f"Loaded cleaned dataset: {raw_df.shape[0]:,} rows x {raw_df.shape[1]} columns")

    # 1. Engineer leak-free features
    feat_df = build_features(raw_df)

    # Confirm no forbidden columns are in feature list
    overlap = set(ALL_FEATURES).intersection(FORBIDDEN_COLUMNS)
    if overlap:
        raise ValueError(f"FORBIDDEN LEAKAGE FEATURES DETECTED: {overlap}")

    # Drop initial warmup rows where 30-day rolling history is incomplete
    rows_before = len(feat_df)
    model_df = feat_df.dropna(subset=ALL_FEATURES + [TARGET_COL]).reset_index(drop=True)
    rows_dropped = rows_before - len(model_df)
    print(f"Warmup rows dropped (incomplete 30-day lag window): {rows_dropped:,} ({rows_dropped // 100} days x 100 pairs)")
    print(f"Modeling dataset: {len(model_df):,} rows ({model_df['Date'].min().strftime('%Y-%m-%d')} to {model_df['Date'].max().strftime('%Y-%m-%d')})")

    # 2. Chronological 80:20 split by UNIQUE dates
    train_df, test_df, cutoff_date = split_chronologically_by_date(model_df, train_ratio=0.80)
    print(
        f"Chronological Split (by unique Date):\n"
        f"  Train: {len(train_df):,} rows | {train_df['Date'].nunique()} dates "
        f"({train_df['Date'].min().strftime('%Y-%m-%d')} to {train_df['Date'].max().strftime('%Y-%m-%d')})\n"
        f"  Test:  {len(test_df):,} rows | {test_df['Date'].nunique()} dates "
        f"({test_df['Date'].min().strftime('%Y-%m-%d')} to {test_df['Date'].max().strftime('%Y-%m-%d')})"
    )

    X_train = train_df[ALL_FEATURES]
    y_train = train_df[TARGET_COL].values
    X_test = test_df[ALL_FEATURES]
    y_test = test_df[TARGET_COL].values

    # 3. Evaluate Naive Baselines + 3 ML Models
    results = []
    fitted_pipelines = {}
    test_preds_map = {}

    # Baseline 1: Global Training Mean
    global_mean = float(y_train.mean())
    pred_mean_train = np.full_like(y_train, fill_value=global_mean, dtype=float)
    pred_mean_test = np.full_like(y_test, fill_value=global_mean, dtype=float)
    m_train = evaluate_predictions(y_train, pred_mean_train)
    m_test = evaluate_predictions(y_test, pred_mean_test)
    results.append(
        {
            "Model": "Naive Baseline (Train Mean)",
            "Train_MAE": m_train["MAE"],
            "Train_RMSE": m_train["RMSE"],
            "Train_R2": m_train["R2"],
            "Test_MAE": m_test["MAE"],
            "Test_RMSE": m_test["RMSE"],
            "Test_R2": m_test["R2"],
            "Selected": False,
        }
    )
    test_preds_map["Naive Baseline (Train Mean)"] = pred_mean_test

    # Baseline 2 (Reference): 7-day rolling mean
    pred_rm7_train = train_df["sales_rolling_mean_7"].values
    pred_rm7_test = test_df["sales_rolling_mean_7"].values
    rm7_train = evaluate_predictions(y_train, pred_rm7_train)
    rm7_test = evaluate_predictions(y_test, pred_rm7_test)
    results.append(
        {
            "Model": "Naive Baseline (7-Day Rolling Mean)",
            "Train_MAE": rm7_train["MAE"],
            "Train_RMSE": rm7_train["RMSE"],
            "Train_R2": rm7_train["R2"],
            "Test_MAE": rm7_test["MAE"],
            "Test_RMSE": rm7_test["RMSE"],
            "Test_R2": rm7_test["R2"],
            "Selected": False,
        }
    )
    test_preds_map["Naive Baseline (7-Day Rolling Mean)"] = pred_rm7_test

    # ML Models (regularized to prevent overfitting on noisy retail demand)
    model_specs = [
        (
            "Linear Regression",
            Pipeline(
                steps=[
                    ("preprocess", make_preprocessor(NUMERIC_FEATURES, CATEGORICAL_FEATURES, scale_numeric=True)),
                    ("model", LinearRegression()),
                ]
            ),
        ),
        (
            "Random Forest",
            Pipeline(
                steps=[
                    ("preprocess", make_preprocessor(NUMERIC_FEATURES, CATEGORICAL_FEATURES, scale_numeric=False)),
                    (
                        "model",
                        RandomForestRegressor(
                            n_estimators=150,
                            max_depth=8,
                            min_samples_leaf=20,
                            random_state=42,
                            n_jobs=-1,
                        ),
                    ),
                ]
            ),
        ),
        (
            "Gradient Boosting",
            Pipeline(
                steps=[
                    ("preprocess", make_preprocessor(NUMERIC_FEATURES, CATEGORICAL_FEATURES, scale_numeric=False)),
                    (
                        "model",
                        GradientBoostingRegressor(
                            n_estimators=150,
                            learning_rate=0.05,
                            max_depth=3,
                            min_samples_leaf=20,
                            subsample=0.8,
                            random_state=42,
                        ),
                    ),
                ]
            ),
        ),
    ]

    for name, pipe in model_specs:
        print(f"\nTraining {name}...")
        pipe.fit(X_train, y_train)
        pred_tr = np.clip(pipe.predict(X_train), 0.0, None)
        pred_te = np.clip(pipe.predict(X_test), 0.0, None)

        mt_tr = evaluate_predictions(y_train, pred_tr)
        mt_te = evaluate_predictions(y_test, pred_te)
        print(f"  Train -> MAE: {mt_tr['MAE']:.2f} | RMSE: {mt_tr['RMSE']:.2f} | R2: {mt_tr['R2']:.4f}")
        print(f"  Test  -> MAE: {mt_te['MAE']:.2f} | RMSE: {mt_te['RMSE']:.2f} | R2: {mt_te['R2']:.4f}")

        results.append(
            {
                "Model": name,
                "Train_MAE": mt_tr["MAE"],
                "Train_RMSE": mt_tr["RMSE"],
                "Train_R2": mt_tr["R2"],
                "Test_MAE": mt_te["MAE"],
                "Test_RMSE": mt_te["RMSE"],
                "Test_R2": mt_te["R2"],
                "Selected": False,
            }
        )
        fitted_pipelines[name] = pipe
        test_preds_map[name] = pred_te

    # 4. Select best ML model based on OVERALL test performance:
    #    primary = lowest Test RMSE, tie-breaker = lowest Test MAE
    metrics_df = pd.DataFrame(results)
    ml_only = metrics_df[metrics_df["Model"].isin(fitted_pipelines.keys())].copy()
    best_row = ml_only.sort_values(["Test_RMSE", "Test_MAE"], ascending=[True, True]).iloc[0]
    best_model_name = str(best_row["Model"])
    metrics_df.loc[metrics_df["Model"] == best_model_name, "Selected"] = True
    best_pipe = fitted_pipelines[best_model_name]

    # Save metrics CSV
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    metrics_df.to_csv(METRICS_PATH, index=False)

    # 5. Save best trained model pipeline
    joblib.dump(best_pipe, MODEL_PATH)

    # 6. Save test predictions CSV for best model (+ naive baseline for comparison)
    best_preds = np.round(test_preds_map[best_model_name], 2)
    pred_df = pd.DataFrame(
        {
            "Date": test_df["Date"].dt.strftime("%Y-%m-%d").values,
            "Store ID": test_df["Store ID"].values,
            "Product ID": test_df["Product ID"].values,
            "Actual Units Sold": y_test,
            "Predicted Units Sold": best_preds,
            "Baseline Mean Pred": np.round(test_preds_map["Naive Baseline (Train Mean)"], 2),
            "Error (Actual - Pred)": np.round(y_test - best_preds, 2),
            "Absolute Error": np.round(np.abs(y_test - best_preds), 2),
            "Selected Model": best_model_name,
        }
    )
    pred_df.to_csv(PREDICTIONS_PATH, index=False)

    # 7. Diagnostic Sensitivity Check (SEPARATE from primary leak-free model!)
    #    Explains why original demand_prediction_v2.py achieved R2 ~ 0.325
    print("\nRunning diagnostic sensitivity check (adding day-t Inventory Level)...")
    sens_num = NUMERIC_FEATURES + ["Inventory Level"]
    sens_pipe = Pipeline(
        steps=[
            ("preprocess", make_preprocessor(sens_num, CATEGORICAL_FEATURES, scale_numeric=False)),
            (
                "model",
                RandomForestRegressor(
                    n_estimators=100,
                    max_depth=10,
                    min_samples_leaf=20,
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    sens_pipe.fit(train_df[sens_num + CATEGORICAL_FEATURES], y_train)
    sens_pred_tr = np.clip(sens_pipe.predict(train_df[sens_num + CATEGORICAL_FEATURES]), 0.0, None)
    sens_pred_te = np.clip(sens_pipe.predict(test_df[sens_num + CATEGORICAL_FEATURES]), 0.0, None)
    s_tr = evaluate_predictions(y_train, sens_pred_tr)
    s_te = evaluate_predictions(y_test, sens_pred_te)

    sens_df = pd.DataFrame(
        [
            {
                "Scenario": "Strict Next-Day Leak-Free (Primary Selected Model)",
                "Model": best_model_name,
                "Uses Day-t Inventory Level": False,
                "Train_MAE": float(best_row["Train_MAE"]),
                "Train_RMSE": float(best_row["Train_RMSE"]),
                "Train_R2": float(best_row["Train_R2"]),
                "Test_MAE": float(best_row["Test_MAE"]),
                "Test_RMSE": float(best_row["Test_RMSE"]),
                "Test_R2": float(best_row["Test_R2"]),
            },
            {
                "Scenario": "Diagnostic Only (Adds Day-t Inventory Level)",
                "Model": "Random Forest (with day-t Inventory)",
                "Uses Day-t Inventory Level": True,
                "Train_MAE": s_tr["MAE"],
                "Train_RMSE": s_tr["RMSE"],
                "Train_R2": s_tr["R2"],
                "Test_MAE": s_te["MAE"],
                "Test_RMSE": s_te["RMSE"],
                "Test_R2": s_te["R2"],
            },
        ]
    )
    sens_df.to_csv(SENSITIVITY_PATH, index=False)
    print(f"  Sensitivity RF (with day-t Inventory) Test -> MAE: {s_te['MAE']:.2f} | RMSE: {s_te['RMSE']:.2f} | R2: {s_te['R2']:.4f}")

    # 8. Save metadata JSON
    metadata = {
        "task": "Next-day Units Sold prediction (day t predicted from history <= t-1 + calendar/scheduled flags)",
        "forecast_horizon_days": 1,
        "selected_model": best_model_name,
        "selection_criterion": "Lowest Test RMSE (tie-breaker: lowest Test MAE) among ML models",
        "selected_test_metrics": {
            "MAE": float(best_row["Test_MAE"]),
            "RMSE": float(best_row["Test_RMSE"]),
            "R2": float(best_row["Test_R2"]),
        },
        "naive_train_mean_test_metrics": m_test,
        "train_global_mean_units": round(global_mean, 4),
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "excluded_columns": sorted(list(FORBIDDEN_COLUMNS)),
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "train_dates": int(train_df["Date"].nunique()),
        "test_dates": int(test_df["Date"].nunique()),
        "train_date_range": [
            train_df["Date"].min().strftime("%Y-%m-%d"),
            train_df["Date"].max().strftime("%Y-%m-%d"),
        ],
        "test_date_range": [
            test_df["Date"].min().strftime("%Y-%m-%d"),
            test_df["Date"].max().strftime("%Y-%m-%d"),
        ],
        "warmup_rows_dropped": int(rows_dropped),
        "known_ahead_assumptions": [
            "Calendar features (Year, Month, Day, DayOfWeek, IsWeekend) are deterministic for day t.",
            "Holiday/Promotion is assumed to be known from the retail marketing/holiday calendar.",
            "Seasonality is assumed to be known from the calendar season.",
            "Inventory Level, Units Ordered, Price, Discount, Competitor Pricing, Weather Condition, Category, and Region are all lagged by 1 day (t-1) to prevent look-ahead leakage.",
        ],
    }
    METADATA_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print("\n--- Final Model Comparison (Leak-Free Next-Day Test Set) ---")
    print(metrics_df[["Model", "Test_MAE", "Test_RMSE", "Test_R2", "Selected"]].to_string(index=False))
    print(f"\nSaved model:       {MODEL_PATH}")
    print(f"Saved metadata:    {METADATA_PATH}")
    print(f"Saved metrics:     {METRICS_PATH}")
    print(f"Saved sensitivity: {SENSITIVITY_PATH}")
    print(f"Saved predictions: {PREDICTIONS_PATH}")
    print("Phase 4A completed successfully!")


if __name__ == "__main__":
    main()
