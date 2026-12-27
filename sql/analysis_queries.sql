-- ============================================================================
-- Inventory and Stock-Out Analysis — SQL Business Queries (SQLite)
-- Database: sql/inventory.db
--
-- Note on Data Design:
--   `category` and `region` are stored at the transaction/snapshot level in
--   `inventory_records`, NOT as permanent attributes of `stores` or `products`,
--   because in this synthetic dataset those labels change across dates.
-- ============================================================================

-- QUERY 1: Total Sales, Net Revenue, Average Inventory & Risk Summary
SELECT
    COUNT(*)                                                          AS total_records,
    MIN(date)                                                         AS start_date,
    MAX(date)                                                         AS end_date,
    SUM(units_sold)                                                   AS total_units_sold,
    ROUND(SUM(revenue), 2)                                            AS total_net_revenue,
    ROUND(AVG(inventory_level), 2)                                    AS avg_inventory_level,
    SUM(CASE WHEN stockout_risk = 'High Risk' THEN 1 ELSE 0 END)      AS high_risk_records,
    SUM(negative_forecast_flag)                                       AS flagged_negative_forecasts
FROM inventory_records;

-- QUERY 2: Category-Wise Sales and Net Revenue (Transaction-Level)
SELECT
    category,
    COUNT(*)                                                          AS record_count,
    SUM(units_sold)                                                   AS total_units_sold,
    ROUND(SUM(revenue), 2)                                            AS total_net_revenue,
    ROUND(SUM(revenue) * 100.0 / (SELECT SUM(revenue) FROM inventory_records), 2) AS revenue_share_pct,
    ROUND(AVG(inventory_level), 2)                                    AS avg_inventory_level
FROM inventory_records
GROUP BY category
ORDER BY total_net_revenue DESC;

-- QUERY 3: Store-Wise Performance (Aggregated Across All Dates)
SELECT
    s.store_id,
    COUNT(i.product_id)                                               AS record_count,
    SUM(i.units_sold)                                                 AS total_units_sold,
    ROUND(SUM(i.revenue), 2)                                          AS total_net_revenue,
    ROUND(AVG(i.inventory_level), 2)                                  AS avg_inventory_level,
    SUM(CASE WHEN i.stockout_risk = 'High Risk' THEN 1 ELSE 0 END)    AS high_risk_records,
    ROUND(
        SUM(CASE WHEN i.stockout_risk = 'High Risk' THEN 1.0 ELSE 0.0 END)
        * 100.0 / COUNT(*),
        2
    )                                                                 AS high_risk_pct
FROM stores s
JOIN inventory_records i ON s.store_id = i.store_id
GROUP BY s.store_id
ORDER BY total_net_revenue DESC;

-- QUERY 4: Top 10 Selling Products (Aggregated Across All Stores)
SELECT
    p.product_id,
    SUM(i.units_sold)                                                 AS total_units_sold,
    ROUND(SUM(i.revenue), 2)                                          AS total_net_revenue,
    ROUND(AVG(i.effective_price), 2)                                  AS avg_effective_price,
    ROUND(AVG(i.inventory_level), 2)                                  AS avg_inventory_level
FROM products p
JOIN inventory_records i ON p.product_id = i.product_id
GROUP BY p.product_id
ORDER BY total_units_sold DESC
LIMIT 10;

-- QUERY 5: Low-Inventory Products at Latest Snapshot (Lowest 15 Store-Product Pairs)
SELECT
    i.date                                                            AS snapshot_date,
    i.store_id,
    i.product_id,
    i.category                                                        AS latest_category,
    i.inventory_level,
    i.demand_forecast_cleaned,
    i.inventory_coverage,
    i.stockout_risk
FROM inventory_records i
WHERE i.date = (SELECT MAX(date) FROM inventory_records)
ORDER BY i.inventory_level ASC, i.demand_forecast_cleaned DESC
LIMIT 15;

-- QUERY 6: Top 15 High Stock-Out Risk Store ID + Product ID Pairs (Historical Frequency)
SELECT
    store_id,
    product_id,
    latest_category,
    high_risk_days,
    high_risk_pct,
    medium_risk_days,
    avg_inventory,
    avg_cleaned_forecast,
    latest_inventory,
    latest_risk_tier
FROM stockout_risk_summary
ORDER BY high_risk_days DESC, medium_risk_days DESC, store_id ASC, product_id ASC
LIMIT 15;

-- QUERY 7: Top 15 Reorder Recommendations (Assumptions: Lead Time = 7d, Z = 1.65)
SELECT
    snapshot_date,
    store_id,
    product_id,
    latest_category,
    current_inventory,
    avg_daily_demand_30d,
    safety_stock,
    reorder_point,
    recommended_reorder_qty,
    reorder_priority,
    inventory_status,
    hist_high_risk_days
FROM reorder_recommendations
ORDER BY
    CASE reorder_priority
        WHEN 'Critical' THEN 1
        WHEN 'Urgent'   THEN 2
        WHEN 'Moderate' THEN 3
        ELSE 4
    END,
    recommended_reorder_qty DESC
LIMIT 15;

-- QUERY 8: ML Demand Forecasting Model Performance Comparison
SELECT
    model_name,
    test_mae,
    test_rmse,
    test_r2,
    CASE WHEN selected = 1 THEN 'YES' ELSE '' END                     AS selected_model
FROM ml_model_metrics
ORDER BY test_rmse ASC, test_mae ASC;
