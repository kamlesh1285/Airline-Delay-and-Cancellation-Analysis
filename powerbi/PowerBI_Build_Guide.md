# Power BI Dashboard Build Guide

**Project No.:** 17 — Airline Delay and Cancellation Analysis  
**Final Output File:** Save your completed dashboard as **`powerbi/Airline_Delay_Dashboard.pbix`** (Power BI Desktop runs on Windows; use Windows / Parallels / VM / lab PC to generate and save the `.pbix` file).

---

## Step 1: Import Data into Power BI Desktop

You have **two equivalent options** to load data into Power BI Desktop:

### Option A: Import Cleaned CSVs (Fastest & Offline-Friendly)
1. Open **Power BI Desktop** → Click **Get Data** → **Text/CSV**.
2. Import all three files from `data/cleaned/`:
   - `flights_cleaned.csv` (Fact table — rename query to `FACT_FLIGHTS`)
   - `dim_airline.csv` (rename query to `DIM_AIRLINE`)
   - `dim_airport.csv` (rename query to `DIM_AIRPORT`)
3. In **Power Query Editor** (`Transform Data`):
   - Confirm `flight_date` is type **Date**, `year`, `month`, `day`, `cancelled`, `diverted`, `is_overnight` are **Whole Number**, and `dep_delay`, `arr_delay`, `latitude`, `longitude` are **Decimal Number**.
   - Make sure `Use First Row as Headers` is applied on all 3 tables.
   - Click **Close & Apply**.

### Option B: Connect Directly to Oracle XE Views (`04_views.sql`)
1. Click **Get Data** → **Database** → **Oracle database**.
2. Server: `localhost:1521/XEPDB1` (with Oracle XE Docker running).
3. Import `FACT_FLIGHTS`, `DIM_AIRLINE`, `DIM_AIRPORT`, `DIM_DATE`, `DIM_CANCELLATION_REASON` (or the pre-aggregated views `VW_AIRLINE_DELAY`, `VW_AIRPORT_DELAY`, `VW_MONTHLY_TREND`, `VW_WORST_ROUTES`, `VW_CANCELLATIONS`).

---

## Step 2: Configure Star-Schema Model & Relationships

Go to **Model View** (left sidebar) and verify these relationships:

1. `DIM_AIRLINE[airline_code]` **(1)** → `FACT_FLIGHTS[airline_code]` **(*)** — *Active, Single cross-filter*
2. `DIM_AIRPORT[airport_code]` **(1)** → `FACT_FLIGHTS[origin]` **(*)** — *Active, Single cross-filter (Origin role)*
3. `DIM_AIRPORT[airport_code]` **(1)** → `FACT_FLIGHTS[dest]` **(*)** — *Inactive relationship (Destination role, use `USERELATIONSHIP` if needed)*
4. Create a clean **Date Table** or Date Hierarchy on `FACT_FLIGHTS[flight_date]` (`Year` → `Month` → `Day`).

---

## Step 3: Create Required DAX Measures

In **Report View** or **Table View**, select `FACT_FLIGHTS` → Click **New Measure** and add these 5 core measures (plus 2 helpful supporting measures):

```dax
Total Flights = 
COUNTROWS(FACT_FLIGHTS)
```

```dax
Avg Dep Delay = 
CALCULATE(
    AVERAGE(FACT_FLIGHTS[dep_delay]),
    FACT_FLIGHTS[cancelled] = 0
)
```

```dax
Avg Arr Delay = 
CALCULATE(
    AVERAGE(FACT_FLIGHTS[arr_delay]),
    FACT_FLIGHTS[cancelled] = 0,
    FACT_FLIGHTS[diverted] = 0
)
```

```dax
Cancellation Rate % = 
DIVIDE(
    CALCULATE(COUNTROWS(FACT_FLIGHTS), FACT_FLIGHTS[cancelled] = 1),
    [Total Flights],
    0
) * 100
```

```dax
On-Time % = 
VAR OperatedFlights =
    CALCULATE(
        COUNTROWS(FACT_FLIGHTS),
        FACT_FLIGHTS[cancelled] = 0,
        FACT_FLIGHTS[diverted] = 0
    )
VAR OnTimeFlights =
    CALCULATE(
        COUNTROWS(FACT_FLIGHTS),
        FACT_FLIGHTS[cancelled] = 0,
        FACT_FLIGHTS[diverted] = 0,
        FACT_FLIGHTS[arr_delay] <= 15
    )
RETURN
DIVIDE(OnTimeFlights, OperatedFlights, 0) * 100
```

```dax
Operated Flights = 
CALCULATE(
    COUNTROWS(FACT_FLIGHTS),
    FACT_FLIGHTS[cancelled] = 0,
    FACT_FLIGHTS[diverted] = 0
)
```

> Format `Avg Dep Delay` and `Avg Arr Delay` as `0.00` (minutes), `Cancellation Rate %` and `On-Time %` as `0.00"%"` (or divide without `* 100` and choose Percentage format).

---

## Step 4: Create Required Drill-Down Hierarchies

1. **Date Drill-Down (`Year > Month > Day`):**
   - Right-click `FACT_FLIGHTS[year]` → **Create hierarchy** → Rename to `Date Hierarchy`.
   - Right-click `FACT_FLIGHTS[month_name]` → **Add to hierarchy** → `Date Hierarchy`.
   - Right-click `FACT_FLIGHTS[day]` → **Add to hierarchy** → `Date Hierarchy`.
2. **Airline > Route Drill-Down (`Airline > Route`):**
   - Create a hierarchy or place `DIM_AIRLINE[airline_name]` above `FACT_FLIGHTS[route]` in the **Axis / Rows** field well of your bar chart or matrix so clicking the **Drill Down (↓)** icon drills from an airline directly into its routes!

---

## Step 5: Build Dashboard Pages & Visuals

### Page 1: Executive Overview — Delays & Cancellations
1. **Top Row — 5 KPI Cards:**
   - Card 1: `Total Flights` (`500K`)
   - Card 2: `Avg Dep Delay` (`14.25 min`)
   - Card 3: `Avg Arr Delay` (`8.83 min`)
   - Card 4: `Cancellation Rate %` (`1.78%`)
   - Card 5: `On-Time %` (`77.86%`)
2. **Left Slicer Panel (4 Required Slicers):**
   - Slicer 1: `DIM_AIRLINE[airline_name]` (Dropdown)
   - Slicer 2: `DIM_AIRPORT[airport_code]` or `DIM_AIRPORT[city]` (Dropdown with Search)
   - Slicer 3: `FACT_FLIGHTS[month_name]` (Dropdown / Tile)
   - Slicer 4: `DIM_AIRPORT[state]` (Origin State Dropdown)
3. **Visual 1 (Top-Left): Average Delay by Airline (Clustered Bar Chart)**
   - Y-axis: `DIM_AIRLINE[airline_name]` (plus `FACT_FLIGHTS[route]` below it for **Airline > Route drill-down**!)
   - X-axis: `Avg Arr Delay` and `Avg Dep Delay`
   - Sort descending by `Avg Arr Delay`.
4. **Visual 2 (Top-Right): Monthly Trend (Line Chart with Drill-Down)**
   - X-axis: `Date Hierarchy` (`Year > Month > Day`)
   - Y-axis: `Avg Arr Delay` (and secondary Y-axis: `Cancellation Rate %`)
   - Turn on **Drill Down** arrows so users can drill from Year (2025/2026) → Month → Day!
5. **Visual 3 (Bottom-Left): Airport Delay Map / Bar**
   - Use **Map** (or **Filled Map / Bubble Map**): Location = `DIM_AIRPORT[airport_code]`, Latitude = `latitude`, Longitude = `longitude`, Bubble Size = `Total Flights`, Color Saturation = `Avg Dep Delay`.
   - *(Tip: Add a Visual-level filter `Total Flights >= 500` so tiny regional strips don't skew color scale.)*
6. **Visual 4 (Bottom-Center): Cancellation Reasons (Donut Chart)**
   - Legend: `FACT_FLIGHTS[cancellation_reason]`
   - Values: `Total Flights`
   - Visual-level filter: `FACT_FLIGHTS[cancelled] = 1` (so only `Weather`, `Carrier`, `National Air System`, `Security` appear).
7. **Visual 5 (Bottom-Right): Top 5 Worst Routes (Table Visual)**
   - Columns: `FACT_FLIGHTS[route]`, `FACT_FLIGHTS[origin_city]`, `FACT_FLIGHTS[dest_city]`, `Operated Flights`, `Avg Dep Delay`, `Avg Arr Delay`, `On-Time %`.
   - Add **Visual-level filter** on `Operated Flights` is greater than or equal to `100`.
   - Add **Top N filter** on `route`: Show top `5` by `Avg Arr Delay`.

### Page 2 (Optional Viva Bonus): Delay Causes & Edge-Case Audit
- Stacked Bar Chart of Delay Cause Minutes (`carrier_delay`, `weather_delay`, `nas_delay`, `security_delay`, `late_aircraft_delay`).
- Cards showing **Early Arrivals (`is_early = 1`)** and **Overnight Flights (`is_overnight = 1`)** to demonstrate your edge-case engineering visually!

---

## Step 6: Save & Export Screenshots
1. Save the file inside this repository at:  
   **`powerbi/Airline_Delay_Dashboard.pbix`**
2. Take 2–3 screenshots of the live Power BI pages (`reports/charts/powerbi_overview.png`) so they can be embedded in `README.md` and shown in your demo video.
