-- ============================================================================
-- 01_ddl.sql — Oracle Star Schema DDL for Airline Delay & Cancellation Analysis
-- Project No. 17 | Compatible with Oracle Database 19c / 21c XE / 23c Free
-- ============================================================================
-- Optional reset (uncomment if re-running on an existing schema):
-- DROP VIEW vw_cancellations;
-- DROP VIEW vw_worst_routes;
-- DROP VIEW vw_monthly_trend;
-- DROP VIEW vw_airport_delay;
-- DROP VIEW vw_airline_delay;
-- DROP TABLE fact_flights CASCADE CONSTRAINTS;
-- DROP TABLE dim_cancellation_reason CASCADE CONSTRAINTS;
-- DROP TABLE dim_date CASCADE CONSTRAINTS;
-- DROP TABLE dim_airport CASCADE CONSTRAINTS;
-- DROP TABLE dim_airline CASCADE CONSTRAINTS;

-- ----------------------------------------------------------------------------
-- 1. Dimension: DIM_AIRLINE
-- ----------------------------------------------------------------------------
CREATE TABLE dim_airline (
    airline_code          VARCHAR2(10)   NOT NULL,
    airline_name          VARCHAR2(100)  NOT NULL,
    total_network_flights NUMBER(10),
    on_time_arrival_rate  NUMBER(6, 4),
    cancel_rate           NUMBER(6, 4),
    first_flight_date     DATE,
    last_flight_date      DATE,
    CONSTRAINT pk_dim_airline PRIMARY KEY (airline_code)
);

-- ----------------------------------------------------------------------------
-- 2. Dimension: DIM_AIRPORT (Role-Playing for Origin & Destination)
-- ----------------------------------------------------------------------------
CREATE TABLE dim_airport (
    airport_code  VARCHAR2(10)   NOT NULL,
    icao_code     VARCHAR2(10),
    airport_name  VARCHAR2(150)  NOT NULL,
    city          VARCHAR2(100)  NOT NULL,
    state         VARCHAR2(10)   NOT NULL,
    latitude      NUMBER(10, 6),
    longitude     NUMBER(10, 6),
    elevation_ft  NUMBER(8),
    airport_type  VARCHAR2(30),
    CONSTRAINT pk_dim_airport PRIMARY KEY (airport_code)
);

-- ----------------------------------------------------------------------------
-- 3. Dimension: DIM_DATE
-- ----------------------------------------------------------------------------
CREATE TABLE dim_date (
    date_key      NUMBER(8)      NOT NULL, -- Format: YYYYMMDD
    full_date     DATE           NOT NULL,
    year_num      NUMBER(4)      NOT NULL,
    quarter_num   NUMBER(1)      NOT NULL,
    month_num     NUMBER(2)      NOT NULL,
    month_name    VARCHAR2(15)   NOT NULL,
    day_of_month  NUMBER(2)      NOT NULL,
    day_of_week   NUMBER(1)      NOT NULL, -- 1 = Monday .. 7 = Sunday
    day_name      VARCHAR2(15)   NOT NULL,
    is_weekend    NUMBER(1)      DEFAULT 0 NOT NULL,
    CONSTRAINT pk_dim_date PRIMARY KEY (date_key),
    CONSTRAINT uq_dim_date_full UNIQUE (full_date),
    CONSTRAINT chk_dim_date_month CHECK (month_num BETWEEN 1 AND 12),
    CONSTRAINT chk_dim_date_dow CHECK (day_of_week BETWEEN 1 AND 7),
    CONSTRAINT chk_dim_date_wknd CHECK (is_weekend IN (0, 1))
);

-- ----------------------------------------------------------------------------
-- 4. Dimension: DIM_CANCELLATION_REASON
-- ----------------------------------------------------------------------------
CREATE TABLE dim_cancellation_reason (
    cancellation_code    VARCHAR2(10)  NOT NULL,
    cancellation_reason  VARCHAR2(50)  NOT NULL,
    category_group       VARCHAR2(30)  NOT NULL,
    CONSTRAINT pk_dim_cancel_reason PRIMARY KEY (cancellation_code)
);

-- ----------------------------------------------------------------------------
-- 5. Fact Table: FACT_FLIGHTS
-- ----------------------------------------------------------------------------
CREATE TABLE fact_flights (
    flight_id            NUMBER(12)    NOT NULL,
    date_key             NUMBER(8)     NOT NULL,
    airline_code         VARCHAR2(10)  NOT NULL,
    origin_airport       VARCHAR2(10)  NOT NULL,
    dest_airport         VARCHAR2(10)  NOT NULL,
    cancellation_code    VARCHAR2(10)  DEFAULT 'NONE' NOT NULL,
    tail_number          VARCHAR2(15),
    flight_number        NUMBER(6)     NOT NULL,
    route                VARCHAR2(25)  NOT NULL,
    sched_dep_time_str   VARCHAR2(5)   NOT NULL,
    dep_time_str         VARCHAR2(5),
    dep_delay            NUMBER(8, 2),
    dep_del15            NUMBER(1),
    sched_arr_time_str   VARCHAR2(5)   NOT NULL,
    arr_time_str         VARCHAR2(5),
    arr_delay            NUMBER(8, 2),
    arr_del15            NUMBER(1),
    cancelled            NUMBER(1)     DEFAULT 0 NOT NULL,
    diverted             NUMBER(1)     DEFAULT 0 NOT NULL,
    sched_elapsed_time   NUMBER(8, 2)  NOT NULL,
    actual_elapsed_time  NUMBER(8, 2),
    duration_min         NUMBER(8, 2),
    air_time             NUMBER(8, 2),
    distance             NUMBER(8)     NOT NULL,
    carrier_delay        NUMBER(8, 2),
    weather_delay        NUMBER(8, 2),
    nas_delay            NUMBER(8, 2),
    security_delay       NUMBER(8, 2),
    late_aircraft_delay  NUMBER(8, 2),
    is_early_dep         NUMBER(1),
    is_early_arr         NUMBER(1),
    is_early             NUMBER(1),
    is_overnight         NUMBER(1)     DEFAULT 0 NOT NULL,
    actual_dep_date      DATE,
    arrival_date         DATE,
    delay_category       VARCHAR2(20)  NOT NULL,
    CONSTRAINT pk_fact_flights PRIMARY KEY (flight_id),
    CONSTRAINT fk_fact_date FOREIGN KEY (date_key)
        REFERENCES dim_date (date_key),
    CONSTRAINT fk_fact_airline FOREIGN KEY (airline_code)
        REFERENCES dim_airline (airline_code),
    CONSTRAINT fk_fact_origin FOREIGN KEY (origin_airport)
        REFERENCES dim_airport (airport_code),
    CONSTRAINT fk_fact_dest FOREIGN KEY (dest_airport)
        REFERENCES dim_airport (airport_code),
    CONSTRAINT fk_fact_cancel FOREIGN KEY (cancellation_code)
        REFERENCES dim_cancellation_reason (cancellation_code),
    CONSTRAINT chk_fact_cancelled CHECK (cancelled IN (0, 1)),
    CONSTRAINT chk_fact_diverted CHECK (diverted IN (0, 1)),
    CONSTRAINT chk_fact_overnight CHECK (is_overnight IN (0, 1)),
    CONSTRAINT chk_fact_distance CHECK (distance > 0)
);

-- Indexes for analytical queries and Power BI view joins
CREATE INDEX idx_fact_date     ON fact_flights (date_key);
CREATE INDEX idx_fact_airline  ON fact_flights (airline_code);
CREATE INDEX idx_fact_origin   ON fact_flights (origin_airport);
CREATE INDEX idx_fact_dest     ON fact_flights (dest_airport);
CREATE INDEX idx_fact_route    ON fact_flights (route);
CREATE INDEX idx_fact_cancel   ON fact_flights (cancelled, cancellation_code);
