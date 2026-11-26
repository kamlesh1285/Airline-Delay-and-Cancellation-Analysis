# Insights Summary & Recommendations

**Project No.:** 17 — Airline Delay and Cancellation Analysis  
**Scope:** `500,000` scheduled US domestic flights (`2025-01-01` to `2026-08-31`) across 14 airlines and 361 airports  
**Overall Baseline:** `14.25 min` avg departure delay | `8.83 min` avg arrival delay | `1.78%` cancellation rate (`8,884` flights) | `77.86%` On-Time Performance (`<= 15 min`)

---

## Key Data-Backed Insights

### 1. Regional & Ultra-Low-Cost Carriers Lead Delay Rankings
- **PSA Airlines (`OH`)** recorded the worst overall performance: **18.89 min** average arrival delay, **23.47 min** average departure delay, **4.91%** cancellation rate (`855` of `17,418` flights), and **72.75%** OTP.
- **Allegiant Air (`G4`, 15.75 min avg arr delay)**, **Frontier Airlines (`F9`, 13.95 min)**, and **American Airlines (`AA`, 13.94 min)** followed closely behind.
- By contrast, **Alaska Airlines (`AS`, 4.02 min)** and **Delta Air Lines (`DL`, 5.50 min, 80.83% OTP)** maintained the strongest arrival reliability among major carriers, while **Hawaiian Airlines (`HA`)** achieved the highest OTP overall (**83.49%**).

### 2. Regional Carriers Experience Disproportionately High Cancellation Rates
- **PSA Airlines (`OH`, 4.91%)** and **Republic Airways (`YX`, 4.15%)** cancelled more than **4×** the rate of **United Airlines (`UA`, 1.00%)** and **Southwest Airlines (`WN`, 0.93%)**.
- During hub disruption events, mainline airlines frequently prioritize larger mainline jets over regional feeder flights operated by `OH` and `YX`, inflating regional cancellation shares.

### 3. Mega-Hub Congestion vs. Mountain/Regional Bottlenecks
- Among airports with at least 500 scheduled departures, **Aspen-Pitkin County (`ASE`)** had the highest average departure delay (**26.02 min**) and highest cancellation rate (**7.69%**, `41` of `533` departures) due to high-altitude terrain and mountain weather.
- Among high-volume national hubs, **Chicago O'Hare (`ORD`, 24,306 departures)** averaged **20.01 min** departure delay (`2.40%` cancel rate), **Dallas/Fort Worth (`DFW`, 22,332 departures)** averaged **19.27 min** (`2.97%` cancel rate), and **Ronald Reagan Washington National (`DCA`, 10,153 departures)** suffered a **4.24%** cancellation rate.

### 4. Dual Seasonal Peaks: Summer Thunderstorms (Delays) vs. Winter Storms (Cancellations)
- **Peak Delay Month:** **July** consistently produced the worst arrival delays in both years—**17.10 min** in **July 2025** (`21.17 min` dep delay) and **15.36 min** in **July 2026** (`21.18 min` dep delay)—driven by convective summer storms and peak leisure traffic.
- **Peak Cancellation Month:** **January 2026** experienced the highest cancellation spike (**4.64%**, `1,072` cancelled flights), followed by **January 2025** (**3.19%**, `750` cancelled), driven by winter ice and snowstorms.
- **Best Performing Months:** **September 2025** (**2.67 min** avg arrival delay, **0.56%** cancel rate) and **October 2025** (**5.44 min**, **0.45%** cancel rate) offered the highest schedule reliability.

### 5. Top 5 Worst Routes Are Concentrated Around DFW and East/Midwest Hubs
Among routes with at least 100 operated flights, the 5 worst directional city-pairs by average arrival delay were:

| Rank | Route | City Pair | Operated Flights | Avg Dep Delay | Avg Arr Delay | On-Time % |
|---:|---|---|---:|---:|---:|---:|
| 1 | **`OMA-DFW`** | Omaha, NE → Dallas/Fort Worth, TX | 111 | 59.43 min | **49.71 min** | 72.97% |
| 2 | **`ORD-FSD`** | Chicago, IL → Sioux Falls, SD | 119 | 47.66 min | **45.45 min** | 57.14% |
| 3 | **`PNS-DFW`** | Pensacola, FL → Dallas/Fort Worth, TX | 126 | 44.14 min | **40.73 min** | 61.11% |
| 4 | **`FLL-RDU`** | Fort Lauderdale, FL → Raleigh/Durham, NC | 103 | 41.23 min | **38.22 min** | 66.02% |
| 5 | **`JAX-DCA`** | Jacksonville, FL → Washington, DC | 104 | 38.50 min | **36.77 min** | 72.12% |

Two of the top three worst routes (`OMA-DFW` and `PNS-DFW`) terminate at **DFW**, highlighting severe arrival-bank congestion into Dallas/Fort Worth.

### 6. Weather Causes Most Cancellations, While Cascading Delays Drive Total Delay Minutes
- **Cancellations (`8,884` flights):** **Weather (`B`)** accounted for **64.39%** (`5,720` cancellations), followed by **Carrier (`A`, 20.62%, `1,832`)**, **National Air System (`C`, 14.89%, `1,323`)**, and **Security (`D`, 0.10%, `9`)**.
- **Delay Minutes (`8.20M` total attributed minutes):** **Late Aircraft Delay** was the #1 contributor (**39.36%**, `3.23M` min), followed by **Carrier Delay** (**32.59%**, `2.67M` min), **NAS Delay** (**21.29%**, `1.75M` min), **Weather Delay** (**6.62%**, `0.54M` min), and **Security** (**0.14%**).
- **Operational Takeaway:** Weather triggers **proactive cancellations**, whereas **airline scheduling & aircraft rotation ripple effects** (Late Aircraft + Carrier = **71.95%** of delay minutes) drive day-to-day arrival delays.

### 7. Early Arrivals Pull Average Delays Down Significantly (Why Negative Delays Matter)
- **60.42%** of operated flights (`295,861` flights) arrived *earlier* than scheduled (`arr_delay < 0`), and **57.32%** of non-cancelled flights (`281,521` flights) departed early.
- Built-in schedule padding lets carriers like **Delta (`DL`, 5.50 min avg arr delay vs 11.44 min dep delay)** and **United (`UA`, 6.95 min avg arr delay vs 12.21 min dep delay)** absorb moderate departure delays en route.

### 8. Overnight Flights & Gate-Pushback Cancellations Require Explicit Cleaning Logic
- **`22,825` true overnight flights** crossed midnight (distinct from `887` same-day westbound timezone-shifted flights where `arr_time < dep_time` due to clock zones).
- **`398` cancelled flights** had partial departure/pushback timestamps recorded before returning to the gate—confirming why data pipelines must explicitly nullify all delay fields when `cancelled = 1`.

---

## Actionable Recommendations

1. **Increase Turnaround Buffers on High-Risk Regional Spokes (`DFW`, `ORD`, `DCA`):** Add 10–15 minutes of ground turnaround padding for regional feeders (`OH`, `YX`, and routes like `OMA-DFW`, `ORD-FSD`, `PNS-DFW`) to break **Late Aircraft** cascading delays (`39.36%` of all delay minutes).
2. **Pre-Stage Spare Aircraft & Crew Before Summer & Winter Peaks:** Deploy reserve aircraft and crew at `ORD`, `DFW`, and `DCA` ahead of **July** thunderstorm banks and **January** winter storms to curb `AA`/`OH`/`YX` spike cancellations.
3. **Audit Carrier-Controlled Delay Drivers (`32.59%` of delay minutes):** Carriers `OH`, `G4`, `F9`, and `AA` should target gate-turnaround bottlenecks (baggage loading, maintenance dispatch, crew readiness) where airline-controlled delays exceed industry benchmarks.
4. **Traveler & Corporate Booking Guidance:** Schedule time-sensitive travel on **Delta (`DL`)**, **Alaska (`AS`)**, or **United (`UA`)**, prefer **September–October** or morning departure banks, and build longer connection layovers when transiting **ORD** or **DFW**.
