-- ============================================================================
-- 03_queries.sql — Core Analytical & Test-Case Verification Queries (Oracle SQL)
-- Project No. 17 | Airline Delay and Cancellation Analysis
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Q1. Average Delay & On-Time Performance by Airline (Window RANK)
--     Excludes cancelled flights from delay averages; keeps negative delays.
-- ----------------------------------------------------------------------------
SELECT
    a.airline_code,
    a.airline_name,
    COUNT(*) AS total_scheduled_flights,
    SUM(CASE WHEN f.cancelled = 0 AND f.diverted = 0 THEN 1 ELSE 0 END) AS operated_flights,
    ROUND(AVG(CASE WHEN f.cancelled = 0 THEN f.dep_delay END), 2) AS avg_dep_delay_min,
    ROUND(AVG(CASE WHEN f.cancelled = 0 AND f.diverted = 0 THEN f.arr_delay END), 2) AS avg_arr_delay_min,
    ROUND(
        100.0 * SUM(CASE WHEN f.cancelled = 0 AND f.diverted = 0 AND f.arr_delay <= 15 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.cancelled = 0 AND f.diverted = 0 THEN 1 ELSE 0 END), 0),
        2
    ) AS otp_pct,
    RANK() OVER (
        ORDER BY AVG(CASE WHEN f.cancelled = 0 AND f.diverted = 0 THEN f.arr_delay END) DESC
    ) AS delay_rank
FROM fact_flights f
JOIN dim_airline a ON f.airline_code = a.airline_code
GROUP BY a.airline_code, a.airline_name
ORDER BY avg_arr_delay_min DESC;

-- ----------------------------------------------------------------------------
-- Q2. Average Delay by Origin Airport (Minimum 500 Scheduled Flights, DENSE_RANK)
-- ----------------------------------------------------------------------------
SELECT
    ap.airport_code,
    ap.airport_name,
    ap.city,
    ap.state,
    COUNT(*) AS total_flights,
    ROUND(AVG(CASE WHEN f.cancelled = 0 THEN f.dep_delay END), 2) AS avg_dep_delay_min,
    ROUND(AVG(CASE WHEN f.cancelled = 0 AND f.diverted = 0 THEN f.arr_delay END), 2) AS avg_arr_delay_min,
    DENSE_RANK() OVER (
        ORDER BY AVG(CASE WHEN f.cancelled = 0 THEN f.dep_delay END) DESC
    ) AS airport_delay_rank
FROM fact_flights f
JOIN dim_airport ap ON f.origin_airport = ap.airport_code
GROUP BY ap.airport_code, ap.airport_name, ap.city, ap.state
HAVING COUNT(*) >= 500
ORDER BY avg_dep_delay_min DESC
FETCH FIRST 15 ROWS ONLY;

-- ----------------------------------------------------------------------------
-- Q3. Average Delay by Month (Year-Month Chronological Trend)
-- ----------------------------------------------------------------------------
SELECT
    d.year_num,
    d.month_num,
    d.month_name,
    COUNT(*) AS total_flights,
    ROUND(AVG(CASE WHEN f.cancelled = 0 THEN f.dep_delay END), 2) AS avg_dep_delay_min,
    ROUND(AVG(CASE WHEN f.cancelled = 0 AND f.diverted = 0 THEN f.arr_delay END), 2) AS avg_arr_delay_min
FROM fact_flights f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.year_num, d.month_num, d.month_name
ORDER BY d.year_num, d.month_num;

-- ----------------------------------------------------------------------------
-- Q4A. Cancellation Rate by Airline
-- ----------------------------------------------------------------------------
SELECT
    a.airline_code,
    a.airline_name,
    COUNT(*) AS total_flights,
    SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) AS cancelled_flights,
    ROUND(100.0 * SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancel_rate_pct
FROM fact_flights f
JOIN dim_airline a ON f.airline_code = a.airline_code
GROUP BY a.airline_code, a.airline_name
ORDER BY cancel_rate_pct DESC;

-- ----------------------------------------------------------------------------
-- Q4B. Cancellation Rate by Origin Airport (Minimum 500 Flights)
-- ----------------------------------------------------------------------------
SELECT
    ap.airport_code,
    ap.city,
    ap.state,
    COUNT(*) AS total_flights,
    SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) AS cancelled_flights,
    ROUND(100.0 * SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancel_rate_pct
FROM fact_flights f
JOIN dim_airport ap ON f.origin_airport = ap.airport_code
GROUP BY ap.airport_code, ap.city, ap.state
HAVING COUNT(*) >= 500
ORDER BY cancel_rate_pct DESC
FETCH FIRST 15 ROWS ONLY;

-- ----------------------------------------------------------------------------
-- Q4C. Cancellation Rate by Month
-- ----------------------------------------------------------------------------
SELECT
    d.year_num,
    d.month_num,
    d.month_name,
    COUNT(*) AS total_flights,
    SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) AS cancelled_flights,
    ROUND(100.0 * SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancel_rate_pct
FROM fact_flights f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.year_num, d.month_num, d.month_name
ORDER BY d.year_num, d.month_num;

-- ----------------------------------------------------------------------------
-- Q5. Top 5 Worst Routes (Origin -> Dest, Minimum 100 Operated Flights)
-- ----------------------------------------------------------------------------
SELECT
    f.route,
    orig.city AS origin_city,
    dest.city AS dest_city,
    COUNT(*) AS operated_flights,
    ROUND(AVG(f.dep_delay), 2) AS avg_dep_delay_min,
    ROUND(AVG(f.arr_delay), 2) AS avg_arr_delay_min,
    ROUND(100.0 * SUM(CASE WHEN f.arr_delay <= 15 THEN 1 ELSE 0 END) / COUNT(*), 2) AS otp_pct,
    RANK() OVER (ORDER BY AVG(f.arr_delay) DESC) AS worst_route_rank
FROM fact_flights f
JOIN dim_airport orig ON f.origin_airport = orig.airport_code
JOIN dim_airport dest ON f.dest_airport = dest.airport_code
WHERE f.cancelled = 0
  AND f.diverted = 0
GROUP BY f.route, orig.city, dest.city
HAVING COUNT(*) >= 100
ORDER BY avg_arr_delay_min DESC
FETCH FIRST 5 ROWS ONLY;

-- ----------------------------------------------------------------------------
-- Q6. Overnight Flights Count (Key Test Case C)
-- ----------------------------------------------------------------------------
SELECT
    COUNT(*) AS total_operated_flights,
    SUM(CASE WHEN f.is_overnight = 1 THEN 1 ELSE 0 END) AS overnight_flights_count,
    ROUND(100.0 * SUM(CASE WHEN f.is_overnight = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS overnight_pct
FROM fact_flights f
WHERE f.cancelled = 0
  AND f.diverted = 0;

-- ----------------------------------------------------------------------------
-- Q7. Negative-Delay (Early) Flights Count (Key Test Case B)
-- ----------------------------------------------------------------------------
SELECT
    SUM(CASE WHEN f.cancelled = 0 AND f.dep_delay < 0 THEN 1 ELSE 0 END) AS early_departure_flights,
    SUM(CASE WHEN f.cancelled = 0 AND f.diverted = 0 AND f.arr_delay < 0 THEN 1 ELSE 0 END) AS early_arrival_flights,
    ROUND(AVG(CASE WHEN f.cancelled = 0 AND f.diverted = 0 AND f.arr_delay < 0 THEN f.arr_delay END), 2) AS avg_early_arr_min
FROM fact_flights f;

-- ----------------------------------------------------------------------------
-- Q8. Cancelled Flights with Missing Times Audit (Key Test Case A)
-- ----------------------------------------------------------------------------
SELECT
    c.cancellation_code,
    c.cancellation_reason,
    COUNT(*) AS cancelled_flights,
    SUM(CASE WHEN f.dep_time_str IS NULL AND f.arr_time_str IS NULL THEN 1 ELSE 0 END) AS missing_both_times,
    SUM(CASE WHEN f.dep_delay IS NULL AND f.arr_delay IS NULL THEN 1 ELSE 0 END) AS nullified_delay_fields
FROM fact_flights f
JOIN dim_cancellation_reason c ON f.cancellation_code = c.cancellation_code
WHERE f.cancelled = 1
GROUP BY c.cancellation_code, c.cancellation_reason
ORDER BY cancelled_flights DESC;

-- ----------------------------------------------------------------------------
-- Q9. Manual Verification Target Query: 3 Major Airlines (AA, DL, UA)
-- ----------------------------------------------------------------------------
SELECT
    a.airline_code,
    a.airline_name,
    COUNT(*) AS total_flights,
    SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) AS cancelled_flights,
    ROUND(100.0 * SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancel_rate_pct,
    ROUND(AVG(CASE WHEN f.cancelled = 0 THEN f.dep_delay END), 2) AS avg_dep_delay_min,
    ROUND(AVG(CASE WHEN f.cancelled = 0 AND f.diverted = 0 THEN f.arr_delay END), 2) AS avg_arr_delay_min
FROM fact_flights f
JOIN dim_airline a ON f.airline_code = a.airline_code
WHERE a.airline_code IN ('AA', 'DL', 'UA')
GROUP BY a.airline_code, a.airline_name
ORDER BY a.airline_code;
