-- ============================================================================
-- Oracle PL/SQL Stored Procedure: GENERATE_STOCK_ALERTS
-- File:    oracle_plsql/stock_alert_procedure.sql
-- Target:  Oracle Database 19c / 21c / 23ai (Oracle PL/SQL — NOT SQLite)
--
-- Alert Classification Logic (HCL Requirement):
--   CRITICAL  : INVENTORY_LEVEL <= 0.50 * REORDER_POINT
--   LOW STOCK : INVENTORY_LEVEL <= REORDER_POINT AND INVENTORY_LEVEL > 0.50 * REORDER_POINT
--   NORMAL    : INVENTORY_LEVEL >  REORDER_POINT
--
-- Upsert Guarantee:
--   Uses Oracle MERGE INTO keyed on (STORE_ID, PRODUCT_ID) so repeated
--   executions INSERT new store-product pairs and UPDATE existing ones in
--   place — NEVER creating duplicate alert records.
--
-- Note:
--   These PL/SQL alert thresholds (50% of ROP / 100% of ROP) are kept distinct
--   from the Python Reorder Priority bands (Safety Stock / ROP / 1.25 * ROP).
--   No existing Python logic is modified.
-- ============================================================================

CREATE OR REPLACE PROCEDURE GENERATE_STOCK_ALERTS IS
    -- Summary counters for operational logging via DBMS_OUTPUT
    v_total_merged    PLS_INTEGER := 0;
    v_critical_count  PLS_INTEGER := 0;
    v_low_stock_count PLS_INTEGER := 0;
    v_normal_count    PLS_INTEGER := 0;
BEGIN
    -- Atomically insert new alerts or update existing alerts for each (STORE_ID, PRODUCT_ID)
    MERGE INTO INVENTORY_STOCK_ALERTS tgt
    USING (
        SELECT
            s.STORE_ID,
            s.PRODUCT_ID,
            s.CURRENT_INVENTORY AS INVENTORY_LEVEL,
            s.REORDER_POINT,
            -- Recompute safely so alert reorder qty is never negative
            GREATEST(ROUND(s.REORDER_POINT - s.CURRENT_INVENTORY, 2), 0) AS REORDER_QUANTITY,
            CASE
                WHEN s.CURRENT_INVENTORY <= (0.50 * s.REORDER_POINT) THEN 'CRITICAL'
                WHEN s.CURRENT_INVENTORY <= s.REORDER_POINT          THEN 'LOW STOCK'
                ELSE 'NORMAL'
            END AS ALERT_STATUS,
            CASE
                WHEN s.CURRENT_INVENTORY <= (0.50 * s.REORDER_POINT) THEN
                    'Immediate replenishment required: inventory ('
                    || TO_CHAR(s.CURRENT_INVENTORY, 'FM999990.00')
                    || ') is at or below 50% of reorder point ('
                    || TO_CHAR(s.REORDER_POINT, 'FM999990.00') || ').'
                WHEN s.CURRENT_INVENTORY <= s.REORDER_POINT THEN
                    'Low stock warning: inventory ('
                    || TO_CHAR(s.CURRENT_INVENTORY, 'FM999990.00')
                    || ') is at or below reorder point ('
                    || TO_CHAR(s.REORDER_POINT, 'FM999990.00') || ').'
                ELSE
                    'Stock healthy: inventory ('
                    || TO_CHAR(s.CURRENT_INVENTORY, 'FM999990.00')
                    || ') exceeds reorder point ('
                    || TO_CHAR(s.REORDER_POINT, 'FM999990.00') || ').'
            END AS ALERT_MESSAGE
        FROM REORDER_RECOMMENDATIONS_STG s
    ) src
    ON (
        tgt.STORE_ID   = src.STORE_ID
        AND tgt.PRODUCT_ID = src.PRODUCT_ID
    )
    WHEN MATCHED THEN
        UPDATE SET
            tgt.INVENTORY_LEVEL  = src.INVENTORY_LEVEL,
            tgt.REORDER_POINT    = src.REORDER_POINT,
            tgt.REORDER_QUANTITY = src.REORDER_QUANTITY,
            tgt.ALERT_STATUS     = src.ALERT_STATUS,
            tgt.ALERT_MESSAGE    = src.ALERT_MESSAGE,
            tgt.ALERT_TIMESTAMP  = SYSTIMESTAMP
    WHEN NOT MATCHED THEN
        INSERT (
            STORE_ID,
            PRODUCT_ID,
            INVENTORY_LEVEL,
            REORDER_POINT,
            REORDER_QUANTITY,
            ALERT_STATUS,
            ALERT_MESSAGE,
            ALERT_TIMESTAMP
        )
        VALUES (
            src.STORE_ID,
            src.PRODUCT_ID,
            src.INVENTORY_LEVEL,
            src.REORDER_POINT,
            src.REORDER_QUANTITY,
            src.ALERT_STATUS,
            src.ALERT_MESSAGE,
            SYSTIMESTAMP
        );

    -- Capture number of rows inserted/updated by the MERGE statement
    v_total_merged := SQL%ROWCOUNT;

    -- Collect active alert tier breakdown for audit log output
    SELECT
        NVL(SUM(CASE WHEN ALERT_STATUS = 'CRITICAL'  THEN 1 ELSE 0 END), 0),
        NVL(SUM(CASE WHEN ALERT_STATUS = 'LOW STOCK' THEN 1 ELSE 0 END), 0),
        NVL(SUM(CASE WHEN ALERT_STATUS = 'NORMAL'    THEN 1 ELSE 0 END), 0)
    INTO
        v_critical_count,
        v_low_stock_count,
        v_normal_count
    FROM INVENTORY_STOCK_ALERTS;

    -- Commit the atomic MERGE transaction
    COMMIT;

    -- Print concise execution summary (visible when SERVEROUTPUT ON)
    DBMS_OUTPUT.PUT_LINE('GENERATE_STOCK_ALERTS completed successfully.');
    DBMS_OUTPUT.PUT_LINE('  Rows merged   : ' || v_total_merged);
    DBMS_OUTPUT.PUT_LINE('  CRITICAL      : ' || v_critical_count);
    DBMS_OUTPUT.PUT_LINE('  LOW STOCK     : ' || v_low_stock_count);
    DBMS_OUTPUT.PUT_LINE('  NORMAL        : ' || v_normal_count);

EXCEPTION
    WHEN VALUE_ERROR THEN
        ROLLBACK;
        DBMS_OUTPUT.PUT_LINE('ERROR [VALUE_ERROR] in GENERATE_STOCK_ALERTS: ' || SQLERRM);
        RAISE;
    WHEN OTHERS THEN
        ROLLBACK;
        DBMS_OUTPUT.PUT_LINE('ERROR [SQLCODE ' || SQLCODE || '] in GENERATE_STOCK_ALERTS: ' || SQLERRM);
        RAISE;
END GENERATE_STOCK_ALERTS;
/
