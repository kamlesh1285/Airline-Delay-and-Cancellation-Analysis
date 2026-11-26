-- ============================================================================
-- 02_load.sql — Reference Seed Data & Loading Instructions for Oracle XE
-- Project No. 17 | Airline Delay and Cancellation Analysis
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Seed Static Lookup Table: DIM_CANCELLATION_REASON
-- ----------------------------------------------------------------------------
MERGE INTO dim_cancellation_reason tgt
USING (
    SELECT 'A'    AS cancellation_code, 'Carrier'             AS cancellation_reason, 'Airline Controlled'  AS category_group FROM dual UNION ALL
    SELECT 'B'    AS cancellation_code, 'Weather'             AS cancellation_reason, 'External Weather'    AS category_group FROM dual UNION ALL
    SELECT 'C'    AS cancellation_code, 'National Air System' AS cancellation_reason, 'Airspace / ATC'      AS category_group FROM dual UNION ALL
    SELECT 'D'    AS cancellation_code, 'Security'            AS cancellation_reason, 'Security Incident'   AS category_group FROM dual UNION ALL
    SELECT 'NONE' AS cancellation_code, 'Not Cancelled'       AS cancellation_reason, 'Operated / Diverted' AS category_group FROM dual
) src
ON (tgt.cancellation_code = src.cancellation_code)
WHEN NOT MATCHED THEN
    INSERT (cancellation_code, cancellation_reason, category_group)
    VALUES (src.cancellation_code, src.cancellation_reason, src.category_group);

COMMIT;

-- ----------------------------------------------------------------------------
-- 2. Loading Cleaned CSV Data into Oracle XE
-- ----------------------------------------------------------------------------
-- Option A (Recommended): Automated Python batch loader using python-oracledb
--   1) Start Oracle XE 21c via Docker:
--      docker run -d --name oracle-xe -p 1521:1521 \
--        -e ORACLE_PASSWORD=OraclePass123 gvenzl/oracle-xe:21-slim
--   2) Run the loader script from the project root:
--      ./venv/bin/python python/load_to_oracle.py --init-ddl
--      (Add --limit 50000 for a quick 50k-row load on low-RAM machines)
--
-- Option B: SQL*Loader control file template (if loading via sqlldr CLI)
--   LOAD DATA
--   INFILE 'data/cleaned/dim_airline.csv'
--   INTO TABLE dim_airline
--   FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
--   TRAILING NULLCOLS
--   (airline_code, airline_name, total_network_flights, on_time_arrival_rate,
--    cancel_rate, first_flight_date DATE "YYYY-MM-DD", last_flight_date DATE "YYYY-MM-DD")
--
-- Verify loaded row counts after running load_to_oracle.py:
SELECT 'DIM_AIRLINE'             AS table_name, COUNT(*) AS row_count FROM dim_airline
UNION ALL
SELECT 'DIM_AIRPORT'             AS table_name, COUNT(*) AS row_count FROM dim_airport
UNION ALL
SELECT 'DIM_DATE'                AS table_name, COUNT(*) AS row_count FROM dim_date
UNION ALL
SELECT 'DIM_CANCELLATION_REASON' AS table_name, COUNT(*) AS row_count FROM dim_cancellation_reason
UNION ALL
SELECT 'FACT_FLIGHTS'            AS table_name, COUNT(*) AS row_count FROM fact_flights;
