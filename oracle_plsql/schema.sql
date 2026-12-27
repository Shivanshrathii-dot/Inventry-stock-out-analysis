-- ============================================================================
-- Oracle Database Schema — Inventory Stock-Alert Module
-- File:    oracle_plsql/schema.sql
-- Target:  Oracle Database 19c / 21c / 23ai (Oracle SQL syntax — NOT SQLite)
-- Purpose: Creates the staging table for reorder recommendations and the
--          persistent stock-alerts table populated by GENERATE_STOCK_ALERTS.
--
-- Note:    In this project's synthetic dataset, Category and Region vary over
--          time for the same Store/Product ID, so those columns are omitted
--          from the key/alert constraint design.
-- ============================================================================

-- Optional cleanup when re-initializing in a development schema:
-- DROP TABLE INVENTORY_STOCK_ALERTS PURGE;
-- DROP TABLE REORDER_RECOMMENDATIONS_STG PURGE;

-- ----------------------------------------------------------------------------
-- 1. Staging Table: REORDER_RECOMMENDATIONS_STG
--    Matches the core columns produced by analysis/reorder_recommendation.py
--    (dataset/reorder_recommendations.csv).
--    NOTE: LEAD_TIME_DAYS = 7 and SERVICE_LEVEL_Z = 1.65 are configurable
--          project assumptions, NOT actual supplier contract data.
-- ----------------------------------------------------------------------------
CREATE TABLE REORDER_RECOMMENDATIONS_STG (
    SNAPSHOT_DATE              DATE           NOT NULL,
    STORE_ID                   VARCHAR2(10)   NOT NULL,
    PRODUCT_ID                 VARCHAR2(10)   NOT NULL,
    CURRENT_INVENTORY          NUMBER(12, 2)  NOT NULL,
    REORDER_POINT              NUMBER(12, 2)  NOT NULL,
    RECOMMENDED_REORDER_QTY    NUMBER(12, 2)  NOT NULL,
    CONSTRAINT PK_REORDER_REC_STG
        PRIMARY KEY (STORE_ID, PRODUCT_ID),
    CONSTRAINT CHK_STG_INV_NONNEG
        CHECK (CURRENT_INVENTORY >= 0),
    CONSTRAINT CHK_STG_ROP_NONNEG
        CHECK (REORDER_POINT >= 0),
    CONSTRAINT CHK_STG_RQ_NONNEG
        CHECK (RECOMMENDED_REORDER_QTY >= 0)
);

COMMENT ON TABLE REORDER_RECOMMENDATIONS_STG IS
    'Staging table holding latest-snapshot inventory and Python-calculated reorder recommendations.';
COMMENT ON COLUMN REORDER_RECOMMENDATIONS_STG.REORDER_POINT IS
    'Calculated in Python using assumed LEAD_TIME_DAYS = 7 and SERVICE_LEVEL_Z = 1.65 (not actual supplier data).';

-- ----------------------------------------------------------------------------
-- 2. Target Table: INVENTORY_STOCK_ALERTS
--    One active alert row per unique (STORE_ID, PRODUCT_ID) pair.
--    Repeated executions of GENERATE_STOCK_ALERTS update rows in place via MERGE.
-- ----------------------------------------------------------------------------
CREATE TABLE INVENTORY_STOCK_ALERTS (
    STORE_ID          VARCHAR2(10)   NOT NULL,
    PRODUCT_ID        VARCHAR2(10)   NOT NULL,
    INVENTORY_LEVEL   NUMBER(12, 2)  NOT NULL,
    REORDER_POINT     NUMBER(12, 2)  NOT NULL,
    REORDER_QUANTITY  NUMBER(12, 2)  NOT NULL,
    ALERT_STATUS      VARCHAR2(15)   NOT NULL,
    ALERT_MESSAGE     VARCHAR2(300)  NOT NULL,
    ALERT_TIMESTAMP   TIMESTAMP      DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT PK_INV_STOCK_ALERTS
        PRIMARY KEY (STORE_ID, PRODUCT_ID),
    CONSTRAINT CHK_ALERT_STATUS
        CHECK (ALERT_STATUS IN ('CRITICAL', 'LOW STOCK', 'NORMAL')),
    CONSTRAINT CHK_ALERT_INV_NONNEG
        CHECK (INVENTORY_LEVEL >= 0),
    CONSTRAINT CHK_ALERT_ROP_NONNEG
        CHECK (REORDER_POINT >= 0),
    CONSTRAINT CHK_ALERT_RQ_NONNEG
        CHECK (REORDER_QUANTITY >= 0)
);

-- Secondary index to speed up dashboard/report queries filtering by alert tier
CREATE INDEX IDX_STOCK_ALERTS_STATUS
    ON INVENTORY_STOCK_ALERTS (ALERT_STATUS);

COMMENT ON TABLE INVENTORY_STOCK_ALERTS IS
    'Active stock-out alert per Store + Product pair, maintained idempotently by GENERATE_STOCK_ALERTS.';
COMMENT ON COLUMN INVENTORY_STOCK_ALERTS.ALERT_STATUS IS
    'CRITICAL: Inventory <= 50% of ROP | LOW STOCK: 50% ROP < Inventory <= ROP | NORMAL: Inventory > ROP.';
