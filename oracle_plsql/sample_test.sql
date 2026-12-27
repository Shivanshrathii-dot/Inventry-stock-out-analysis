-- ============================================================================
-- Oracle PL/SQL Sample Test Script for GENERATE_STOCK_ALERTS
-- File:    oracle_plsql/sample_test.sql
-- Target:  Oracle SQL Developer / SQL*Plus / Oracle Live SQL
--
-- Demonstrates:
--   1. CRITICAL alert   (Inventory <= 50% of Reorder Point)
--   2. LOW STOCK alert  (50% of ROP < Inventory <= Reorder Point)
--   3. NORMAL alert     (Inventory > Reorder Point)
--   4. Boundary tests   (exactly 50% of ROP -> CRITICAL; exactly ROP -> LOW STOCK)
--   5. Repeated execution & update-in-place with ZERO duplicate rows
--
-- Prerequisites:
--   Run @oracle_plsql/schema.sql and @oracle_plsql/stock_alert_procedure.sql first.
-- ============================================================================

SET SERVEROUTPUT ON SIZE UNLIMITED;
SET LINESIZE 180;
SET PAGESIZE 50;

-- Clean test tables before running
DELETE FROM INVENTORY_STOCK_ALERTS;
DELETE FROM REORDER_RECOMMENDATIONS_STG;
COMMIT;

-- Seed 5 sample rows (first row uses real values from dataset/reorder_recommendations.csv;
-- rows 2-5 cover exact boundary and LOW STOCK / NORMAL test scenarios)
INSERT INTO REORDER_RECOMMENDATIONS_STG
    (SNAPSHOT_DATE, STORE_ID, PRODUCT_ID, CURRENT_INVENTORY, REORDER_POINT, RECOMMENDED_REORDER_QTY)
VALUES
    (DATE '2024-01-01', 'S002', 'P0007',  53.00, 1806.24, 1753.24); -- Expected: CRITICAL (real CSV row)

INSERT INTO REORDER_RECOMMENDATIONS_STG
    (SNAPSHOT_DATE, STORE_ID, PRODUCT_ID, CURRENT_INVENTORY, REORDER_POINT, RECOMMENDED_REORDER_QTY)
VALUES
    (DATE '2024-01-01', 'S001', 'P0010', 500.00, 1000.00,  500.00); -- Expected: CRITICAL (exact 50% boundary)

INSERT INTO REORDER_RECOMMENDATIONS_STG
    (SNAPSHOT_DATE, STORE_ID, PRODUCT_ID, CURRENT_INVENTORY, REORDER_POINT, RECOMMENDED_REORDER_QTY)
VALUES
    (DATE '2024-01-01', 'S003', 'P0005', 750.00, 1000.00,  250.00); -- Expected: LOW STOCK (75% of ROP)

INSERT INTO REORDER_RECOMMENDATIONS_STG
    (SNAPSHOT_DATE, STORE_ID, PRODUCT_ID, CURRENT_INVENTORY, REORDER_POINT, RECOMMENDED_REORDER_QTY)
VALUES
    (DATE '2024-01-01', 'S004', 'P0012', 1000.00, 1000.00,   0.00); -- Expected: LOW STOCK (exact 100% ROP boundary)

INSERT INTO REORDER_RECOMMENDATIONS_STG
    (SNAPSHOT_DATE, STORE_ID, PRODUCT_ID, CURRENT_INVENTORY, REORDER_POINT, RECOMMENDED_REORDER_QTY)
VALUES
    (DATE '2024-01-01', 'S005', 'P0001', 1250.00, 1000.00,   0.00); -- Expected: NORMAL (> ROP)

COMMIT;

-- ----------------------------------------------------------------------------
-- TEST RUN 1: Initial Alert Generation (INSERT path of MERGE)
-- ----------------------------------------------------------------------------
PROMPT === TEST RUN 1: INITIAL EXECUTION ===
BEGIN
    GENERATE_STOCK_ALERTS;
END;
/

COLUMN STORE_ID         FORMAT A8
COLUMN PRODUCT_ID       FORMAT A10
COLUMN ALERT_STATUS     FORMAT A11
COLUMN ALERT_MESSAGE    FORMAT A78

SELECT
    STORE_ID,
    PRODUCT_ID,
    INVENTORY_LEVEL,
    REORDER_POINT,
    REORDER_QUANTITY,
    ALERT_STATUS,
    ALERT_MESSAGE
FROM INVENTORY_STOCK_ALERTS
ORDER BY STORE_ID, PRODUCT_ID;

-- Expected after Run 1: TOTAL_ROWS = 5, DISTINCT_PAIRS = 5, DUPLICATE_PAIRS = 0
SELECT
    COUNT(*) AS TOTAL_ROWS,
    COUNT(DISTINCT STORE_ID || '-' || PRODUCT_ID) AS DISTINCT_PAIRS,
    COUNT(*) - COUNT(DISTINCT STORE_ID || '-' || PRODUCT_ID) AS DUPLICATE_PAIRS
FROM INVENTORY_STOCK_ALERTS;

-- ----------------------------------------------------------------------------
-- TEST RUN 2: Simulate Restock + Re-Run (UPDATE path of MERGE — no duplicates!)
-- ----------------------------------------------------------------------------
PROMPT === TEST RUN 2: SIMULATE RESTOCK OF S002-P0007 AND RE-RUN ===
UPDATE REORDER_RECOMMENDATIONS_STG
SET CURRENT_INVENTORY       = 1900.00,
    RECOMMENDED_REORDER_QTY = 0.00
WHERE STORE_ID   = 'S002'
  AND PRODUCT_ID = 'P0007';
COMMIT;

BEGIN
    GENERATE_STOCK_ALERTS;
END;
/

-- Expected for S002-P0007: ALERT_STATUS changed from CRITICAL -> NORMAL, REORDER_QUANTITY = 0.00
SELECT
    STORE_ID,
    PRODUCT_ID,
    INVENTORY_LEVEL,
    REORDER_POINT,
    REORDER_QUANTITY,
    ALERT_STATUS
FROM INVENTORY_STOCK_ALERTS
WHERE STORE_ID = 'S002'
  AND PRODUCT_ID = 'P0007';

-- Duplicate check after repeated run: MUST still be TOTAL_ROWS = 5, DUPLICATE_PAIRS = 0
SELECT
    COUNT(*) AS TOTAL_ROWS,
    COUNT(DISTINCT STORE_ID || '-' || PRODUCT_ID) AS DISTINCT_PAIRS,
    COUNT(*) - COUNT(DISTINCT STORE_ID || '-' || PRODUCT_ID) AS DUPLICATE_PAIRS
FROM INVENTORY_STOCK_ALERTS;

-- Tier summary after Run 2 (Expected: CRITICAL=1, LOW STOCK=2, NORMAL=2)
SELECT ALERT_STATUS, COUNT(*) AS PAIR_COUNT
FROM INVENTORY_STOCK_ALERTS
GROUP BY ALERT_STATUS
ORDER BY ALERT_STATUS;
