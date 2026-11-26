# Data Quality Report

**Project No.:** 17 — Airline Delay and Cancellation Analysis  
**Dataset:** US Flight Delays & Cancellations (2025–2026) (`data/raw/flights_sample.csv`, `airlines.csv`, `airports.csv`)  
**Cleaning Script:** [clean_data.py](file:///Users/kamleshkumar/Desktop/Airline-Delay-and-Cancellation-Analysis/python/clean_data.py)  
**Notebook:** [01_cleaning_eda.ipynb](file:///Users/kamleshkumar/Desktop/Airline-Delay-and-Cancellation-Analysis/notebooks/01_cleaning_eda.ipynb)

---

## 1. Row Counts Before and After Cleaning

| Dataset / Stage | Row Count | Column Count | Notes |
|---|---:|---:|---|
| Raw `flights_sample.csv` | 500,000 | 40 | Covers `2025-01-01` to `2026-08-31` |
| Raw `airlines.csv` | 14 | 7 | Master airline dimension |
| Raw `airports.csv` | 361 | 11 | Master airport dimension |
| Exact duplicate rows removed | 0 | — | Verified with `df.duplicated().sum()` |
| Logical key duplicates removed | 0 | — | Key: `(flight_date, airline_code, flight_number, origin, dest, sched_dep_time)` |
| Missing airline/airport code rows removed | 0 | — | 0 unmatched codes against `airlines.csv` / `airports.csv` |
| **Cleaned `flights_cleaned.csv`** | **500,000** | **57** | Retains all cancelled (`8,884`) and diverted (`1,480`) flights for full denominator accuracy |

---

## 2. Null Values Per Column (Before vs. After Cleaning)

### Raw Data Nulls (`flights_sample.csv`)
Only columns with missing values are listed below (all identifier, date, airport, airline, schedule, and distance columns had **0 nulls**):

| Column | Raw Null Count | Raw Null % | Explanation |
|---|---:|---:|---|
| `tail_number` | 1,162 | 0.23% | Missing aircraft registration on certain cancelled/unassigned flights |
| `dep_time` | 8,486 | 1.70% | Cancelled flights that never departed (`398` cancelled flights had partial pushback times) |
| `dep_delay`, `dep_del15` | 8,520 | 1.70% | Cancelled flights without departure delay (`364` cancelled flights had raw partial `dep_delay`) |
| `taxi_out`, `wheels_off` | 8,813 | 1.76% | Cancelled before takeoff |
| `wheels_on`, `taxi_in`, `arr_time` | 9,070 | 1.81% | `8,884` cancelled + `186` diverted flights without landing time |
| `arr_delay`, `arr_del15`, `actual_elapsed_time`, `air_time` | 10,364 | 2.07% | `8,884` cancelled + `1,480` diverted flights |
| `cancellation_code`, `cancellation_reason` | 491,116 | 98.22% | Expected NULL for non-cancelled flights (`cancelled = 0`) |
| `carrier_delay`, `weather_delay`, `nas_delay`, `security_delay`, `late_aircraft_delay` | 388,296 | 77.66% | BTS/FAA only populates cause breakdown when `arr_delay >= 15` min |

### After-Cleaning Nulls (`flights_cleaned.csv`)
| Column(s) | Post-Clean Null Count | Action Taken |
|---|---:|---|
| `dep_time`, `dep_delay`, `dep_del15`, `taxi_out`, `wheels_off`, `is_early_dep`, `dep_time_str`, `actual_dep_date` | **8,884** | Nullified partial departure metrics on all `8,884` cancelled flights so no cancelled flight affects average delay |
| `wheels_on`, `taxi_in`, `arr_time`, `arr_time_str` | **9,070** | `8,884` cancelled + `186` diverted flights missing destination landing |
| `arr_delay`, `arr_del15`, `actual_elapsed_time`, `air_time`, `is_early_arr`, `is_early`, `arrival_date`, `duration_min` | **10,364** | `8,884` cancelled + `1,480` diverted flights (no valid arrival at scheduled destination) |
| `cancellation_code`, `cancellation_reason` | **0** | Standardized to `'NONE'` and `'Not Cancelled'` for non-cancelled flights |
| `tail_number` | 1,162 | Preserved as NULL (not required for delay/cancellation KPIs) |
| Delay cause columns (`carrier_delay`, etc.) | 388,296 | Preserved as NULL for on-time/cancelled/diverted flights per BTS standard (coalesced to `0` only when summing cause minutes) |

---

## 3. Handling of Key Test Cases

### Test Case A: Cancelled Flights with Missing (or Partial) Times
- **Finding:** There are **8,884 cancelled flights** (`1.78%`). Of these, **8,486** had `dep_time = NULL`, while **398** had a recorded `dep_time` (and **364** had a recorded `dep_delay`)—representing flights that pushed back from the gate before returning and cancelling. All **8,884** had `arr_time = NULL` and `arr_delay = NULL`.
- **Action:** Kept all **8,884** cancelled rows so **Cancellation Rate %** has the true scheduled denominator (`500,000`), explicitly set all delay/time fields (`dep_time`, `dep_delay`, `arr_time`, `arr_delay`, `actual_elapsed_time`, `air_time`, etc.) to `NULL` (`NaN`), labeled `delay_category = 'Cancelled'`, and excluded them from average delay and On-Time Performance calculations.

### Test Case B: Negative Delays (Early Departures & Arrivals)
- **Finding:** **281,521** non-cancelled flights (`57.32%` of non-cancelled) departed early (`dep_delay < 0`, min `-53` min), and **295,861** operated flights (`60.42%` of operated) arrived early (`arr_delay < 0`, min `-83` min).
- **Action:** **Retained as valid data.** Added explicit indicator columns `is_early_dep`, `is_early_arr`, and `is_early` (`1` when delay `< 0`, `0` otherwise). Dropping negative delays or clamping them to zero would artificially inflate average airline delays and understate On-Time Performance.

### Test Case C: Overnight Flights (`arr_time < dep_time` & Midnight Crossings)
- **Finding:** Among operated flights with valid times, **23,712** flights had `arr_time < dep_time`. Inspecting clock math against `actual_elapsed_time` revealed two distinct groups:
  1. **True overnight midnight-crossing flights (`22,825` flights):** e.g., departing `21:35` and arriving `00:44` (`189` min elapsed).
  2. **Same-day westbound timezone-shifted flights (`887` flights):** e.g., `IND -> ORD` departing `06:25` EST and arriving `06:19` CST (`54` min elapsed).
- **Action:** Disambiguated using `|(1440 - dep_min + arr_min) - actual_elapsed_time| < |(arr_min - dep_min) - actual_elapsed_time|`. Flagged the **22,825** true midnight crossings with `is_overnight = 1`, computed `actual_dep_date` (accounting for delayed departures pushed past midnight) and `arrival_date` (`actual_dep_date + 1 day` when `is_overnight = 1`), and stored validated `duration_min = actual_elapsed_time`.

### Test Case D: Time Formats, Duplicates, Missing Codes & Impossible Values
- **Time Format Standardization:** Converted all numeric `HHMM` times to `HH:MM` strings (`sched_dep_time_str`, `dep_time_str`, `sched_arr_time_str`, `arr_time_str`), explicitly normalizing **`2400` → `00:00`** for **53** departure times and **278** arrival times.
- **Duplicates & Referential Integrity:** `0` exact duplicates, `0` logical key duplicates, `0` missing or unmatched airline/airport codes, and `0` mismatches between `flight_date` and `(year, month, day)`.
- **Extreme & Impossible Values:**
  - `0` flights had `actual_elapsed_time <= 0`, `air_time <= 0`, `taxi_out < 0`, `taxi_in < 0`, or `distance <= 0`.
  - **62** operated flights had delays exceeding 24 hours (`> 1,440` min; max `dep_delay = 3,458` min, max `arr_delay = 3,432` min). Cross-checking the schedule identity `arr_delay ≈ dep_delay + actual_elapsed_time - sched_elapsed_time` showed **0 conflicts** among these 62 extreme delays—confirming they are genuine multi-day delayed operations (e.g., aircraft held overnight and operated the next day under the same flight number), so they were retained.

---

## 4. Key Assumptions

1. **Sample Representativeness:** `flights_sample.csv` (`500,000` rows) is a representative sample of the full 2025–2026 US flight dataset (`flights.parquet`), spanning `2025-01-01` through `2026-08-31`.
2. **FAA On-Time Definition:** A flight is considered **On-Time** if it operated (`cancelled = 0` and `diverted = 0`) and arrived within 15 minutes of its scheduled arrival time (`arr_delay <= 15`).
3. **Diverted Flights:** The `1,480` diverted flights (`0.30%`) are excluded from `avg_arr_delay` and `OTP%` because they did not reach their scheduled destination (`arr_delay` is NULL), though they are included in `total_flights` and `avg_dep_delay` (since they did depart).
4. **Route Sample Threshold:** For ranking **Top 5 Worst Routes**, routes with fewer than **100 operated flights** are excluded to avoid small-sample distortion (e.g., a route flown only once with a severe storm delay).
5. **Airline & Airport Master Columns:** In `dim_airline.csv`, `flights`, `on_time_arrival_rate`, and `cancel_rate` reflect the pre-aggregated full-dataset summary provided by the source (`2025-01-01` to `2026-08-31`), whereas all project KPIs are computed directly from the cleaned `500,000`-row `FACT_FLIGHTS` table so Python, Oracle SQL, and Power BI agree identically.
