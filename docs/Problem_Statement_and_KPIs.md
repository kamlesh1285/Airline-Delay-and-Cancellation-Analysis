# Problem Statement & KPI Definitions

**Project No.:** 17  
**Project Title:** Airline Delay and Cancellation Analysis  
**Domain:** Travel, Transport, and Food  
**Tool Stack:** Python (`pandas`, `numpy`, `matplotlib`, `seaborn`, `oracledb`), Oracle SQL, Power BI  
**Dataset:** US Flight Delays & Cancellations (2025–2026) — 500,000-row sample (`flights_sample.csv`) with reference tables (`airlines.csv`, `airports.csv`, `daily_airport_stats.csv`) covering **2025-01-01 to 2026-08-31** across **14 US carriers** and **361 airports**.

---

## 1. Problem Statement

Flight delays and cancellations disrupt passenger travel schedules, increase airline operating costs (crew overtime, fuel burn, gate reassignments, and passenger rebooking), and create cascading bottlenecks across hub-and-spoke airport networks. Aviation operations teams and airport planners need clear, reproducible visibility into **which carriers, airports, routes, and months** drive the worst delays and cancellations, and **what operational causes** (carrier, weather, National Air System, security, or late-arriving aircraft) account for lost schedule reliability.

This project builds an end-to-end analytics pipeline—starting from raw flight logs cleaned in **Python**, modeled into a **Star Schema** in **Oracle SQL**, manually verified across tools, and visualized in an interactive **Power BI** dashboard—to quantify airline delay performance, cancellation behavior, and route-level bottlenecks.

---

## 2. Objectives

1. **Data Quality & Edge-Case Handling:** Audit and clean 500,000 flight records in Python, explicitly handling cancelled flights (preserving them for cancellation rate while excluding them from delay averages), negative delays (early departures/arrivals), overnight midnight-crossing vs. westbound timezone-shifted flights, time-format standardization (`2400` → `00:00`, `HHMM` → `HH:MM`), and extreme multi-day delays.
2. **Dimensional Modeling & SQL Warehousing:** Design and implement a normalized **Star Schema** (`FACT_FLIGHTS`, `DIM_AIRLINE`, `DIM_AIRPORT`, `DIM_DATE`, `DIM_CANCELLATION_REASON`) in Oracle SQL with primary keys, foreign keys, check constraints, analytical queries, and Power BI-ready views.
3. **Cross-Tool Verification:** Reconcile average departure/arrival delays and cancellation rates for 3 major airlines (`AA`, `DL`, `UA`) across **Python (`pandas`)**, **Oracle SQL**, and a **manual spreadsheet/hand calculation** on a verifiable sample.
4. **Interactive BI Reporting:** Build a multi-visual Power BI dashboard with slicers (`Airline`, `Airport`, `Month`, `Origin State`) and hierarchical drill-downs (`Year > Month > Day` and `Airline > Route`) to support operational decision-making.

---

## 3. Scope

- **In Scope:**
  - US domestic scheduled flights from **January 1, 2025 to August 31, 2026** (`500,000` flights in `flights_sample.csv`).
  - 14 US airlines (`WN`, `DL`, `AA`, `OO`, `UA`, `YX`, `MQ`, `AS`, `OH`, `B6`, `F9`, `NK`, `G4`, `HA`) and 361 origin/destination airports.
  - Delay analysis across 5 FAA delay-cause categories: Carrier, Weather, National Air System (NAS), Security, and Late Aircraft.
  - Cancellation breakdown by reason code (`A` = Carrier, `B` = Weather, `C` = National Air System, `D` = Security).
- **Out of Scope:**
  - International non-US carriers outside the BTS/US dataset.
  - Real-time streaming ingestion or predictive ML delay forecasting.
  - Ticket pricing, passenger load factors, and financial loss modeling.

---

## 4. KPI Definitions & Formulas

> **Important Convention (BTS/FAA Standard):**  
> - **Cancellation KPIs** use **all scheduled flights** (`total_flights`) in the denominator.  
> - **Delay & On-Time KPIs** exclude **cancelled** (`cancelled = 1`) and **diverted** (`diverted = 1`) flights where actual arrival/departure delay is undefined (`NULL`), so cancelled flights never distort average delay minutes.

| # | KPI Name | Business Definition | Formula |
|---|---|---|---|
| 1 | **Total Flights** | Total number of scheduled flights in the selected slice. | $\text{COUNT}(\text{flight\_id})$ |
| 2 | **Average Departure Delay (min)** | Mean difference between actual and scheduled departure time across non-cancelled flights (negative values = early departures, kept in average). | $\dfrac{\sum \text{dep\_delay}}{\text{COUNT}(\text{non-cancelled flights with non-null dep\_delay})}$ |
| 3 | **Average Arrival Delay (min)** | Mean difference between actual and scheduled arrival time across operated (non-cancelled, non-diverted) flights (negative values = early arrivals, kept in average). | $\dfrac{\sum \text{arr\_delay}}{\text{COUNT}(\text{operated flights with non-null arr\_delay})}$ |
| 4 | **Cancellation Rate (%)** | Percentage of scheduled flights that were cancelled (`cancelled = 1`). | $\dfrac{\text{COUNT}(\text{cancelled} = 1)}{\text{Total Flights}} \times 100$ |
| 5 | **On-Time Performance % (OTP)** | Percentage of operated flights arriving within 15 minutes of schedule ($\text{arr\_delay} \le 15$ min, FAA standard; includes early arrivals). | $\dfrac{\text{COUNT}(\text{cancelled} = 0 \text{ AND } \text{diverted} = 0 \text{ AND } \text{arr\_delay} \le 15)}{\text{COUNT}(\text{operated flights})} \times 100$ |
| 6 | **Delay Rate (%)** | Percentage of operated flights arriving strictly more than 15 minutes late ($\text{arr\_delay} > 15$ min, i.e., `arr_del15 = 1`). Note: $\text{OTP\%} + \text{Delay Rate\%} = 100\%$. | $\dfrac{\text{COUNT}(\text{cancelled} = 0 \text{ AND } \text{diverted} = 0 \text{ AND } \text{arr\_delay} > 15)}{\text{COUNT}(\text{operated flights})} \times 100$ |
| 7 | **Top 5 Worst Routes** | Highest average arrival delay directional city-pair routes (`ORIGIN-DEST`) having **at least 100 operated flights** (to filter out tiny-sample noise). | $\text{RANK}() \text{ OVER } (\text{ORDER BY } \text{AVG}(\text{arr\_delay}) \text{ DESC})$ where $\text{COUNT}(\text{operated flights}) \ge 100$, top 5 |
| 8 | **Delay by Airline, Airport & Month** | Average arrival & departure delay and delay rate grouped by `airline_code`, `origin` airport, and `year-month`. | $\text{AVG}(\text{arr\_delay}),\ \text{AVG}(\text{dep\_delay})$ grouped by dimension |
| 9 | **Cancellation Reasons Breakdown** | Share of cancelled flights attributed to each FAA cancellation code (`A` Carrier, `B` Weather, `C` NAS, `D` Security). | $\dfrac{\text{COUNT}(\text{cancelled flights by reason})}{\text{COUNT}(\text{all cancelled flights})} \times 100$ |

---

## 5. Delay Category Classification

For operational segmentation in SQL and Power BI, operated flights are grouped into 5 arrival-delay buckets (`delay_category`):

| `delay_category` | Condition (`arr_delay` in minutes) | Meaning |
|---|---|---|
| `Cancelled` | `cancelled = 1` | Flight did not operate (`arr_delay` is NULL) |
| `Diverted` | `cancelled = 0 AND diverted = 1` | Flight diverted (`arr_delay` is NULL) |
| `Early` | `arr_delay < 0` | Arrived ahead of schedule |
| `On-Time` | `0 <= arr_delay <= 15` | Arrived on time per FAA 15-min threshold |
| `Moderate Delay` | `15 < arr_delay <= 60` | Delayed 16 to 60 minutes |
| `Severe Delay` | `arr_delay > 60` | Delayed over 1 hour |
