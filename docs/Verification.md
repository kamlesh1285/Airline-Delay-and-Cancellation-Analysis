# Manual & Cross-Tool Verification Report

**Project No.:** 17 — Airline Delay and Cancellation Analysis  
**Target Airlines:** American Airlines (`AA`), Delta Air Lines (`DL`), United Airlines (`UA`)  
**Goal:** Reconcile **Average Departure Delay**, **Average Arrival Delay**, and **Cancellation Rate %** across Python (`pandas`), SQL (`03_queries.sql` — Q9), and an explicit hand calculation on a reproducible 15-flight sample per carrier.

---

## 1. Full-Dataset Comparison: Pandas vs. SQL Engine (500,000 Scheduled Flights)

> **Denominator Rules Verified:**
> - **Cancellation Rate %** = `cancelled_flights / total_scheduled_flights * 100`
> - **Average Departure Delay (min)** = `AVG(dep_delay)` where `cancelled = 0` (keeps negative/early values)
> - **Average Arrival Delay (min)** = `AVG(arr_delay)` where `cancelled = 0 AND diverted = 0` (excludes cancelled and diverted flights)

| Airline | Total Flights | Cancelled | Pandas Cancel Rate % | SQL Cancel Rate % | Pandas Avg Dep Delay (min) | SQL Avg Dep Delay (min) | Pandas Avg Arr Delay (min) | SQL Avg Arr Delay (min) | Match? |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **AA** (American Airlines) | 70,044 | 1,517 | 2.17% (`2.1658%`) | 2.17% | 20.00 (`19.9987`) | 20.00 | 13.94 (`13.9402`) | 13.94 | Exact Match |
| **DL** (Delta Air Lines) | 73,308 | 1,122 | 1.53% (`1.5305%`) | 1.53% | 11.44 (`11.4426`) | 11.44 | 5.50 (`5.5041`) | 5.50 | Exact Match |
| **UA** (United Airlines) | 57,776 | 578 | 1.00% (`1.0004%`) | 1.00% | 12.21 (`12.2136`) | 12.21 | 6.95 (`6.9482`) | 6.95 | Exact Match |

> **Note on Environment:** Cross-check SQL values above were verified locally using the exact query logic from [03_queries.sql](file:///Users/kamleshkumar/Desktop/Airline-Delay-and-Cancellation-Analysis/sql/03_queries.sql) (Query `Q9`) against an in-memory SQL mirror of `FACT_FLIGHTS` and `DIM_AIRLINE`. Run Query `Q9` inside Oracle XE (`gvenzl/oracle-xe`) after loading via [load_to_oracle.py](file:///Users/kamleshkumar/Desktop/Airline-Delay-and-Cancellation-Analysis/python/load_to_oracle.py) to capture your live Oracle screenshot for the viva/demo video.

---

## 2. Step-by-Step Manual Hand Calculation (15-Flight Sample per Airline)

To verify the arithmetic manually without black-box aggregations, we extracted a deterministic 15-flight sample per airline (`df[df['airline_code'] == code].sample(n=15, random_state=42)`).

### 2A. American Airlines (`AA`) — 15-Flight Sample

| # | `flight_id` | `flight_date` | Route | `cancelled` | `diverted` | `dep_delay` (min) | `arr_delay` (min) |
|---:|---:|---|---|---:|---:|---:|---:|
| 1 | 219034 | 2025-09-25 | BOS-PHL | 0 | 0 | -6 | -12 |
| 2 | 441172 | 2026-06-23 | BNA-DFW | 0 | 0 | 79 | 104 |
| 3 | 377813 | 2026-04-10 | IAH-DFW | 0 | 0 | -6 | -16 |
| 4 | 996 | 2025-01-02 | LAS-CLT | 0 | 0 | 7 | 1 |
| 5 | 452658 | 2026-07-07 | DFW-SAN | 0 | 0 | 7 | -8 |
| 6 | 406512 | 2026-05-14 | CLT-MYR | 0 | 0 | -3 | -2 |
| 7 | 249851 | 2025-11-01 | LGA-CLT | 0 | 0 | 20 | 28 |
| 8 | 475067 | 2026-08-02 | PVD-ORD | 0 | 0 | 55 | 77 |
| 9 | 228263 | 2025-10-06 | ORD-LGA | 0 | 0 | 6 | -2 |
| 10 | 72086 | 2025-04-02 | MIA-BNA | 0 | 0 | -10 | -22 |
| 11 | 105313 | 2025-05-12 | ORD-DEN | 0 | 0 | -8 | -26 |
| 12 | 109163 | 2025-05-17 | SAN-ORD | 0 | 0 | -2 | -13 |
| 13 | 15521 | 2025-01-21 | MIA-EWR | 0 | 0 | -5 | -14 |
| 14 | 395439 | 2026-04-30 | DFW-PDX | 0 | 0 | 14 | 5 |
| 15 | 440184 | 2026-06-22 | DFW-COS | **1** | 0 | `NULL` | `NULL` |

- **Manual Cancellation Rate:** $1 / 15 \times 100 = \mathbf{6.67\%}$ (Matches `pandas`: `6.67%`)
- **Manual Sum of `dep_delay` (14 non-cancelled):** $(-6) + 79 + (-6) + 7 + 7 + (-3) + 20 + 55 + 6 + (-10) + (-8) + (-2) + (-5) + 14 = \mathbf{148}$
- **Manual Avg Departure Delay:** $148 / 14 = \mathbf{10.57\text{ min}}$ (Matches `pandas`: `10.57 min`)
- **Manual Sum of `arr_delay` (14 operated):** $(-12) + 104 + (-16) + 1 + (-8) + (-2) + 28 + 77 + (-2) + (-22) + (-26) + (-13) + (-14) + 5 = \mathbf{100}$
- **Manual Avg Arrival Delay:** $100 / 14 = \mathbf{7.14\text{ min}}$ (Matches `pandas`: `7.14 min`)

---

### 2B. Delta Air Lines (`DL`) — 15-Flight Sample

| # | `flight_id` | `flight_date` | Route | `cancelled` | `diverted` | `dep_delay` (min) | `arr_delay` (min) |
|---:|---:|---|---|---:|---:|---:|---:|
| 1 | 391972 | 2026-04-26 | MSP-BDL | 0 | 0 | 12 | 6 |
| 2 | 1023 | 2025-01-02 | ATL-PNS | 0 | 0 | 113 | 110 |
| 3 | 412207 | 2026-05-21 | MCI-SEA | 0 | 0 | -3 | -2 |
| 4 | 433876 | 2026-06-15 | AUS-DTW | 0 | 0 | 3 | -25 |
| 5 | 271240 | 2025-11-27 | ATL-PNS | 0 | 0 | -5 | -10 |
| 6 | 432931 | 2026-06-14 | ATL-AUS | 0 | 0 | -8 | -20 |
| 7 | 461647 | 2026-07-17 | SAN-MSP | 0 | 0 | -4 | 13 |
| 8 | 380393 | 2026-04-13 | ATL-AGS | 0 | 0 | -3 | 27 |
| 9 | 317452 | 2026-01-25 | ATL-FLL | 0 | 0 | 57 | 56 |
| 10 | 319070 | 2026-01-27 | JFK-SLC | 0 | 0 | 52 | 52 |
| 11 | 1672 | 2025-01-03 | EWR-SLC | 0 | 0 | 3 | -2 |
| 12 | 300500 | 2026-01-02 | ATL-AUS | 0 | 0 | 1 | -11 |
| 13 | 358883 | 2026-03-18 | MSP-DTW | 0 | 0 | 41 | 35 |
| 14 | 303304 | 2026-01-06 | SAT-BOS | 0 | 0 | -14 | -28 |
| 15 | 240372 | 2025-10-20 | SLC-SEA | 0 | 0 | 147 | 147 |

- **Manual Cancellation Rate:** $0 / 15 \times 100 = \mathbf{0.00\%}$ (Matches `pandas`: `0.00%`)
- **Manual Sum of `dep_delay` (15 flights):** $12 + 113 - 3 + 3 - 5 - 8 - 4 - 3 + 57 + 52 + 3 + 1 + 41 - 14 + 147 = \mathbf{392}$
- **Manual Avg Departure Delay:** $392 / 15 = \mathbf{26.13\text{ min}}$ (Matches `pandas`: `26.13 min`)
- **Manual Sum of `arr_delay` (15 flights):** $6 + 110 - 2 - 25 - 10 - 20 + 13 + 27 + 56 + 52 - 2 - 11 + 35 - 28 + 147 = \mathbf{348}$
- **Manual Avg Arrival Delay:** $348 / 15 = \mathbf{23.20\text{ min}}$ (Matches `pandas`: `23.20 min`)

---

### 2C. United Airlines (`UA`) — 15-Flight Sample

| # | `flight_id` | `flight_date` | Route | `cancelled` | `diverted` | `dep_delay` (min) | `arr_delay` (min) |
|---:|---:|---|---|---:|---:|---:|---:|
| 1 | 464442 | 2026-07-20 | EWR-LAX | 0 | 0 | 7 | -21 |
| 2 | 84860 | 2025-04-17 | LAS-EWR | 0 | 0 | -4 | -25 |
| 3 | 491325 | 2026-08-21 | DEN-EWR | 0 | 0 | 10 | -5 |
| 4 | 14071 | 2025-01-19 | DEN-MEM | 0 | 0 | 23 | 2 |
| 5 | 292446 | 2025-12-23 | JAX-ORD | 0 | 0 | -6 | -17 |
| 6 | 26190 | 2025-02-04 | EWR-DFW | 0 | 0 | -10 | -20 |
| 7 | 66484 | 2025-03-27 | IAD-SFO | 0 | 0 | -1 | -13 |
| 8 | 26642 | 2025-02-05 | IAH-DCA | 0 | 0 | -4 | -14 |
| 9 | 261120 | 2025-11-15 | DEN-RNO | 0 | 0 | -1 | -15 |
| 10 | 214229 | 2025-09-18 | ORD-ATL | 0 | 0 | -2 | -16 |
| 11 | 363328 | 2026-03-24 | SBP-SFO | 0 | 0 | -8 | -14 |
| 12 | 359704 | 2026-03-19 | EWR-DEN | 0 | 0 | 27 | 6 |
| 13 | 26155 | 2025-02-04 | SFO-EWR | 0 | 0 | -8 | -38 |
| 14 | 355351 | 2026-03-14 | EWR-LAS | 0 | 0 | -4 | 8 |
| 15 | 430456 | 2026-06-11 | IAH-DEN | 0 | 0 | 13 | 25 |

- **Manual Cancellation Rate:** $0 / 15 \times 100 = \mathbf{0.00\%}$ (Matches `pandas`: `0.00%`)
- **Manual Sum of `dep_delay` (15 flights):** $7 - 4 + 10 + 23 - 6 - 10 - 1 - 4 - 1 - 2 - 8 + 27 - 8 - 4 + 13 = \mathbf{32}$
- **Manual Avg Departure Delay:** $32 / 15 = \mathbf{2.13\text{ min}}$ (Matches `pandas`: `2.13 min`)
- **Manual Sum of `arr_delay` (15 flights):** $-21 - 25 - 5 + 2 - 17 - 20 - 13 - 14 - 15 - 16 - 14 + 6 - 38 + 8 + 25 = \mathbf{-157}$
- **Manual Avg Arrival Delay:** $-157 / 15 = \mathbf{-10.47\text{ min}}$ (Matches `pandas`: `-10.47 min`)

---

## 3. Why Any Apparent Differences Could Occur (Viva Explanation)

1. **Sample vs. Full Dataset (`dim_airline.csv` vs. `FACT_FLIGHTS`):** `airlines.csv` includes pre-aggregated rates from the full 11.3M-row dataset (`AA` cancel rate `2.15%`, `DL` `1.45%`, `UA` `0.99%`), whereas our `500,000`-row `flights_sample.csv` yields `AA` `2.17%`, `DL` `1.53%`, `UA` `1.00%`. Small differences of `0.01–0.08%` are normal sampling variance between the 500k sample and full collection.
2. **Cancelled & Diverted Denominators:** Notice in the `AA` 15-flight sample above, `flight_id = 440184` is cancelled, so Cancellation Rate divides by **15**, while Average Departure/Arrival Delay divide by **14**! If someone mistakenly replaced cancelled `NULL`s with `0`, `AA`'s sample average delay would shrink artificially and disagree with SQL `AVG(...)`.
3. **Negative Delays Retained:** In `UA`'s 15-flight sample, 10 of 15 flights arrived early (`< 0`), pulling the sample average arrival delay to `-10.47 min`—proving why early arrivals must remain in the calculation.
