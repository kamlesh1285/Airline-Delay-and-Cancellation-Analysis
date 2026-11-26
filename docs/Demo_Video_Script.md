# Demo Video Script (4:30 – 5:00 Minutes)

**Project No.:** 17 — Airline Delay and Cancellation Analysis  
**Save Recorded Video To:** `demo_video/Airline_Delay_Demo.mp4`  
**Recommended Tools:** QuickTime Player / OBS Studio (Screen + Mic recording, 1080p)

---

### [00:00 – 00:35] Introduction & Problem Statement
- **On Screen:** Show `README.md` and `docs/Problem_Statement_and_KPIs.md`.
- **Narration:**
  > "Hello everyone, I am Kamlesh Kumar, a B.Tech 2nd Year Data Analytics student. Today I am presenting Project 17: **Airline Delay and Cancellation Analysis**. Our goal is to analyze 500,000 US domestic flight records from January 2025 to August 2026 across 14 airlines and 361 airports using **Python**, **Oracle SQL**, and **Power BI**. We track key aviation KPIs: Average Departure and Arrival Delay, Cancellation Rate %, On-Time Performance %, Delay Rate %, and the Top 5 Worst Routes."

### [00:35 – 01:35] Data Cleaning & Key Edge-Case Handling (Python)
- **On Screen:** Open `python/clean_data.py` and run/scroll through `notebooks/01_cleaning_eda.ipynb` + `docs/Data_Quality_Report.md`.
- **Narration:**
  > "Before building any charts or SQL tables, we wrote a modular cleaning pipeline in `python/clean_data.py`. Let's highlight four critical edge cases we explicitly handled:
  > 1. **Cancelled Flights (8,884 rows):** We kept them for the Cancellation Rate denominator, but discovered 398 cancelled flights had partial gate-pushback departure times. We nullified all delay metrics for cancelled flights so they never distort average delays.
  > 2. **Negative Delays (295,861 early arrivals):** Rather than dropping negative delays, we retained them as valid data and added an `is_early` flag.
  > 3. **Overnight Flights (22,825 true midnight crossings):** Not every flight with `arr_time < dep_time` is overnight—887 were short westbound flights crossing a US timezone! We compared clock math against `actual_elapsed_time` to flag true overnight flights accurately and compute `arrival_date`.
  > 4. **Time Formats:** Standardized `HHMM` to `HH:MM`, fixing `2400` to `00:00` across 53 departures and 278 arrivals."

### [01:35 – 02:35] Star Schema & Oracle SQL Implementation
- **On Screen:** Show `diagrams/star_schema.png`, then scroll through `sql/01_ddl.sql`, `sql/03_queries.sql`, and `sql/04_views.sql`.
- **Narration:**
  > "Next, we modeled the cleaned data into a **Star Schema** in Oracle SQL. `FACT_FLIGHTS` sits at the center with 500,000 rows, joined to four dimensions: `DIM_AIRLINE`, `DIM_DATE`, `DIM_CANCELLATION_REASON`, and a role-playing `DIM_AIRPORT` linked twice—once for Origin and once for Destination.
  > In `01_ddl.sql`, we enforced primary keys, foreign keys, and check constraints. In `03_queries.sql`, we used `JOIN`, `GROUP BY`, `CASE WHEN`, and window functions like `RANK()` and `DENSE_RANK()` to rank airlines, airports, monthly trends, and the Top 5 Worst Routes with at least 100 operated flights. Finally, `04_views.sql` exposes five clean reporting views for Power BI."

### [02:35 – 03:20] Manual & Cross-Tool Verification
- **On Screen:** Show `docs/Verification.md`.
- **Narration:**
  > "To guarantee accuracy, we verified three major airlines—**American (AA)**, **Delta (DL)**, and **United (UA)**—across `pandas`, SQL, and a step-by-step hand calculation on a 15-flight sample per carrier. Across the full 500,000 rows, Python and SQL matched identically: AA averaged 13.94 min arrival delay (2.17% cancel rate), DL averaged 5.50 min (1.53%), and UA averaged 6.95 min (1.00%). In the 15-row hand check for AA, one cancelled flight demonstrates why the cancellation denominator is 15 while the delay denominator is 14."

### [03:20 – 04:25] Power BI Interactive Dashboard Walkthrough
- **On Screen:** Open `powerbi/Airline_Delay_Dashboard.pbix` (or show `reports/charts/` + `powerbi/PowerBI_Build_Guide.md`). Click slicers (`Airline`, `Airport`, `Month`, `Origin State`) and demonstrate drill-down (`Year > Month > Day` and `Airline > Route`).
- **Narration:**
  > "Here is our interactive Power BI dashboard built using DAX measures for `Total Flights`, `Avg Dep Delay`, `Avg Arr Delay`, `Cancellation Rate %`, and `On-Time %`. At the top, our KPI cards show 500K total flights, 8.83 min average arrival delay, 1.78% cancellation rate, and 77.86% On-Time Performance.
  > On the left, I can filter dynamically by Airline, Airport, Month, or Origin State. On the monthly trend line chart, clicking Drill Down lets us move from Year to Month to Day. On the airline bar chart, drilling down from PSA Airlines (`OH`) or American Airlines (`AA`) reveals route-level delays."

### [04:25 – 04:55] Key Insights & Conclusion
- **On Screen:** Show `docs/Insights_Summary.md` and the GitHub repository page.
- **Narration:**
  > "To wrap up with key takeaways: **PSA Airlines (`OH`)** had the highest arrival delay (18.89 min) and cancellation rate (4.91%), while **Delta (`DL`)** and **Alaska (`AS`)** led reliability. **July** had the worst delays (over 15 min) while **January 2026** had the worst cancellations (4.64%). **Weather** caused 64.4% of cancellations, whereas **Late Aircraft** (39.4%) and **Carrier delays** (32.6%) caused most delay minutes. And **OMA–DFW** (49.71 min) topped the worst routes list. All code, SQL scripts, diagrams, and documentation are available on GitHub. Thank you!"
