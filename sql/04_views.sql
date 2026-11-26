-- ============================================================================
-- 04_views.sql — Power BI Reporting Views (Oracle SQL)
-- Project No. 17 | Airline Delay and Cancellation Analysis
-- ============================================================================

-- ----------------------------------------------------------------------------
-- View 1: VW_AIRLINE_DELAY
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_airline_delay AS
SELECT
    a.airline_code,
    a.airline_name,
    COUNT(*) AS total_flights,
    SUM(CASE WHEN f.cancelled = 0 AND f.diverted = 0 THEN 1 ELSE 0 END) AS operated_flights,
    SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) AS cancelled_flights,
    SUM(CASE WHEN f.diverted = 1 THEN 1 ELSE 0 END) AS diverted_flights,
    ROUND(AVG(CASE WHEN f.cancelled = 0 THEN f.dep_delay END), 2) AS avg_dep_delay_min,
    ROUND(AVG(CASE WHEN f.cancelled = 0 AND f.diverted = 0 THEN f.arr_delay END), 2) AS avg_arr_delay_min,
    ROUND(100.0 * SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancel_rate_pct,
    ROUND(
        100.0 * SUM(CASE WHEN f.cancelled = 0 AND f.diverted = 0 AND f.arr_delay <= 15 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.cancelled = 0 AND f.diverted = 0 THEN 1 ELSE 0 END), 0),
        2
    ) AS otp_pct,
    ROUND(
        100.0 * SUM(CASE WHEN f.cancelled = 0 AND f.diverted = 0 AND f.arr_delay > 15 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.cancelled = 0 AND f.diverted = 0 THEN 1 ELSE 0 END), 0),
        2
    ) AS delay_rate_pct
FROM fact_flights f
JOIN dim_airline a ON f.airline_code = a.airline_code
GROUP BY a.airline_code, a.airline_name;

-- ----------------------------------------------------------------------------
-- View 2: VW_AIRPORT_DELAY (Origin Airport Perspective)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_airport_delay AS
SELECT
    ap.airport_code,
    ap.airport_name,
    ap.city,
    ap.state,
    ap.latitude,
    ap.longitude,
    ap.airport_type,
    COUNT(*) AS total_departures,
    SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) AS cancelled_departures,
    ROUND(AVG(CASE WHEN f.cancelled = 0 THEN f.dep_delay END), 2) AS avg_dep_delay_min,
    ROUND(AVG(CASE WHEN f.cancelled = 0 AND f.diverted = 0 THEN f.arr_delay END), 2) AS avg_arr_delay_min,
    ROUND(100.0 * SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancel_rate_pct,
    ROUND(
        100.0 * SUM(CASE WHEN f.cancelled = 0 AND f.diverted = 0 AND f.arr_delay <= 15 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.cancelled = 0 AND f.diverted = 0 THEN 1 ELSE 0 END), 0),
        2
    ) AS otp_pct
FROM fact_flights f
JOIN dim_airport ap ON f.origin_airport = ap.airport_code
GROUP BY
    ap.airport_code,
    ap.airport_name,
    ap.city,
    ap.state,
    ap.latitude,
    ap.longitude,
    ap.airport_type;

-- ----------------------------------------------------------------------------
-- View 3: VW_MONTHLY_TREND
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_monthly_trend AS
SELECT
    d.year_num,
    d.month_num,
    d.month_name,
    TO_CHAR(d.year_num) || '-' || LPAD(TO_CHAR(d.month_num), 2, '0') AS year_month,
    COUNT(*) AS total_flights,
    SUM(CASE WHEN f.cancelled = 0 AND f.diverted = 0 THEN 1 ELSE 0 END) AS operated_flights,
    SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) AS cancelled_flights,
    ROUND(AVG(CASE WHEN f.cancelled = 0 THEN f.dep_delay END), 2) AS avg_dep_delay_min,
    ROUND(AVG(CASE WHEN f.cancelled = 0 AND f.diverted = 0 THEN f.arr_delay END), 2) AS avg_arr_delay_min,
    ROUND(100.0 * SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancel_rate_pct,
    ROUND(
        100.0 * SUM(CASE WHEN f.cancelled = 0 AND f.diverted = 0 AND f.arr_delay <= 15 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.cancelled = 0 AND f.diverted = 0 THEN 1 ELSE 0 END), 0),
        2
    ) AS otp_pct
FROM fact_flights f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.year_num, d.month_num, d.month_name;

-- ----------------------------------------------------------------------------
-- View 4: VW_WORST_ROUTES (Top 5 Worst Routes, Min 100 Operated Flights)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_worst_routes AS
SELECT
    route,
    origin_airport,
    origin_city,
    dest_airport,
    dest_city,
    operated_flights,
    avg_dep_delay_min,
    avg_arr_delay_min,
    otp_pct,
    route_rank
FROM (
    SELECT
        f.route,
        f.origin_airport,
        orig.city AS origin_city,
        f.dest_airport,
        dest.city AS dest_city,
        COUNT(*) AS operated_flights,
        ROUND(AVG(f.dep_delay), 2) AS avg_dep_delay_min,
        ROUND(AVG(f.arr_delay), 2) AS avg_arr_delay_min,
        ROUND(100.0 * SUM(CASE WHEN f.arr_delay <= 15 THEN 1 ELSE 0 END) / COUNT(*), 2) AS otp_pct,
        RANK() OVER (ORDER BY AVG(f.arr_delay) DESC) AS route_rank
    FROM fact_flights f
    JOIN dim_airport orig ON f.origin_airport = orig.airport_code
    JOIN dim_airport dest ON f.dest_airport = dest.airport_code
    WHERE f.cancelled = 0
      AND f.diverted = 0
    GROUP BY f.route, f.origin_airport, orig.city, f.dest_airport, dest.city
    HAVING COUNT(*) >= 100
)
WHERE route_rank <= 5;

-- ----------------------------------------------------------------------------
-- View 5: VW_CANCELLATIONS
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_cancellations AS
SELECT
    c.cancellation_code,
    c.cancellation_reason,
    c.category_group,
    a.airline_code,
    a.airline_name,
    d.year_num,
    d.month_num,
    d.month_name,
    COUNT(*) AS cancelled_flights
FROM fact_flights f
JOIN dim_cancellation_reason c ON f.cancellation_code = c.cancellation_code
JOIN dim_airline a ON f.airline_code = a.airline_code
JOIN dim_date d ON f.date_key = d.date_key
WHERE f.cancelled = 1
GROUP BY
    c.cancellation_code,
    c.cancellation_reason,
    c.category_group,
    a.airline_code,
    a.airline_name,
    d.year_num,
    d.month_num,
    d.month_name;
