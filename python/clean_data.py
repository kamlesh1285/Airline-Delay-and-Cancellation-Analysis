"""
Airline Delay and Cancellation Analysis — Data Cleaning & EDA Script
Project No. 17 | US Flight Delays & Cancellations (2025-2026)

This script reads the raw flight, airline, and airport CSV files from data/raw/,
applies explicit data-quality checks and edge-case handling, derives analytical
columns, exports cleaned CSVs to data/cleaned/, and saves EDA charts to
reports/charts/.
"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# ---------------------------------------------------------------------------
# 1. Paths & Visual Style
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEANED_DIR = PROJECT_ROOT / "data" / "cleaned"
CHARTS_DIR = PROJECT_ROOT / "reports" / "charts"

CLEANED_DIR.mkdir(parents=True, exist_ok=True)
CHARTS_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid", palette="deep")
plt.rcParams["figure.dpi"] = 120


# ---------------------------------------------------------------------------
# 2. Helper Functions
# ---------------------------------------------------------------------------
def hhmm_to_minutes(series: pd.Series) -> pd.Series:
    """Convert numeric HHMM times (e.g., 635, 2400) to minutes since midnight."""
    vals = pd.to_numeric(series, errors="coerce")
    hours = (vals // 100).astype("float64")
    minutes = (vals % 100).astype("float64")
    # Convert 2400 (24:00) to 0 minutes (00:00) for consistent clock math
    hours = hours.where(vals != 2400, 0)
    minutes = minutes.where(vals != 2400, 0)
    return hours * 60 + minutes


def format_hhmm_str(series: pd.Series) -> pd.Series:
    """Format numeric HHMM times into 'HH:MM' strings, converting 2400 -> '00:00'."""
    vals = pd.to_numeric(series, errors="coerce")
    result = pd.Series(pd.NA, index=series.index, dtype="object")
    valid = vals.notna()
    int_vals = vals[valid].astype(int)
    int_vals = int_vals.where(int_vals != 2400, 0)
    hh = (int_vals // 100).astype(str).str.zfill(2)
    mm = (int_vals % 100).astype(str).str.zfill(2)
    result.loc[valid] = hh + ":" + mm
    return result


def classify_delay(row: pd.Series) -> str:
    """Classify each flight into an operational delay bucket."""
    if row["cancelled"] == 1:
        return "Cancelled"
    if row["diverted"] == 1:
        return "Diverted"
    arr_delay = row["arr_delay"]
    if pd.isna(arr_delay):
        return "Unknown"
    if arr_delay < 0:
        return "Early"
    if arr_delay <= 15:
        return "On-Time"
    if arr_delay <= 60:
        return "Moderate Delay"
    return "Severe Delay"


def classify_delay_vectorized(df: pd.DataFrame) -> pd.Series:
    """Vectorized version of delay classification for fast 500k-row processing."""
    conditions = [
        df["cancelled"] == 1,
        df["diverted"] == 1,
        df["arr_delay"] < 0,
        (df["arr_delay"] >= 0) & (df["arr_delay"] <= 15),
        (df["arr_delay"] > 15) & (df["arr_delay"] <= 60),
        df["arr_delay"] > 60,
    ]
    choices = [
        "Cancelled",
        "Diverted",
        "Early",
        "On-Time",
        "Moderate Delay",
        "Severe Delay",
    ]
    return pd.Series(
        np.select(conditions, choices, default="Unknown"),
        index=df.index,
        dtype="object",
    )


# ---------------------------------------------------------------------------
# 3. Load & Inspect Raw Data
# ---------------------------------------------------------------------------
def load_raw_data():
    """Load raw CSV files and print initial inspection metrics."""
    flights = pd.read_csv(RAW_DIR / "flights_sample.csv", low_memory=False)
    airlines = pd.read_csv(RAW_DIR / "airlines.csv")
    airports = pd.read_csv(RAW_DIR / "airports.csv")

    print("=" * 70)
    print("STEP 1: RAW DATA INSPECTION")
    print("=" * 70)
    print(f"flights_sample.csv shape : {flights.shape}")
    print(f"airlines.csv shape       : {airlines.shape}")
    print(f"airports.csv shape       : {airports.shape}")
    print(f"Date range               : {flights['flight_date'].min()} to {flights['flight_date'].max()}")
    print("\nMissing values per column (raw flights):")
    nulls = flights.isna().sum()
    print(nulls[nulls > 0].to_string())

    return flights, airlines, airports


# ---------------------------------------------------------------------------
# 4. Clean & Transform Data
# ---------------------------------------------------------------------------
def clean_flights_data(
    flights: pd.DataFrame, airlines: pd.DataFrame, airports: pd.DataFrame
):
    """Apply all cleaning rules, test-case handling, merges, and feature engineering."""
    df = flights.copy()
    raw_rows = len(df)

    # --- 4.1 Duplicates & Missing Codes ---
    exact_dups = int(df.duplicated().sum())
    if exact_dups > 0:
        df = df.drop_duplicates().reset_index(drop=True)

    key_cols = ["flight_date", "airline_code", "flight_number", "origin", "dest", "sched_dep_time"]
    key_dups = int(df.duplicated(subset=key_cols).sum())
    if key_dups > 0:
        df = df.drop_duplicates(subset=key_cols, keep="first").reset_index(drop=True)

    missing_codes_mask = (
        df["airline_code"].isna() | df["origin"].isna() | df["dest"].isna()
    )
    missing_codes_count = int(missing_codes_mask.sum())
    if missing_codes_count > 0:
        df = df[~missing_codes_mask].reset_index(drop=True)

    # Verify referential integrity against airlines and airports master files
    unmatched_airlines = set(df["airline_code"].unique()) - set(airlines["airline_code"].unique())
    unmatched_origins = set(df["origin"].unique()) - set(airports["iata_code"].unique())
    unmatched_dests = set(df["dest"].unique()) - set(airports["iata_code"].unique())

    # --- 4.2 Build Proper Date Columns ---
    # Raw data already contains flight_date; parse it and construct an explicit
    # YEAR-MONTH-DAY date verification to guard against calendar anomalies.
    df["flight_date"] = pd.to_datetime(df["flight_date"], format="%Y-%m-%d", errors="raise")
    df["day"] = df["flight_date"].dt.day
    reconstructed_date = pd.to_datetime(
        {"year": df["year"], "month": df["month"], "day": df["day"]}
    )
    date_mismatch_count = int((df["flight_date"] != reconstructed_date).sum())

    # --- 4.3 Merge Dimension Attributes (Airlines & Airports) ---
    airline_lookup = airlines[["airline_code", "airline"]].rename(
        columns={"airline": "airline_name_ref"}
    )
    df = df.merge(airline_lookup, on="airline_code", how="left")
    df["airline"] = df["airline_name_ref"].fillna(df["airline"])
    df = df.drop(columns=["airline_name_ref"])

    origin_lookup = airports[
        ["iata_code", "airport_name", "city", "state", "latitude", "longitude"]
    ].rename(
        columns={
            "iata_code": "origin",
            "airport_name": "origin_airport_name",
            "city": "origin_city_ref",
            "state": "origin_state_ref",
            "latitude": "origin_lat",
            "longitude": "origin_lon",
        }
    )
    dest_lookup = airports[
        ["iata_code", "airport_name", "city", "state", "latitude", "longitude"]
    ].rename(
        columns={
            "iata_code": "dest",
            "airport_name": "dest_airport_name",
            "city": "dest_city_ref",
            "state": "dest_state_ref",
            "latitude": "dest_lat",
            "longitude": "dest_lon",
        }
    )
    df = df.merge(origin_lookup, on="origin", how="left")
    df = df.merge(dest_lookup, on="dest", how="left")
    df["origin_city"] = df["origin_city_ref"].fillna(df["origin_city"])
    df["origin_state"] = df["origin_state_ref"].fillna(df["origin_state"])
    df["dest_city"] = df["dest_city_ref"].fillna(df["dest_city"])
    df["dest_state"] = df["dest_state_ref"].fillna(df["dest_state"])
    df = df.drop(
        columns=["origin_city_ref", "origin_state_ref", "dest_city_ref", "dest_state_ref"]
    )

    # --- 4.4 Key Test Case A: Cancelled Flights ---
    # Keep cancelled flights for cancellation rate analysis, but nullify all
    # delay & flight-time metrics so partial pushbacks (dep_time recorded before
    # returning to gate) never contaminate average delay calculations.
    cancelled_mask = df["cancelled"] == 1
    cancelled_total = int(cancelled_mask.sum())
    cancelled_no_dep_time = int((cancelled_mask & df["dep_time"].isna()).sum())
    cancelled_partial_dep_time = int((cancelled_mask & df["dep_time"].notna()).sum())
    cancelled_partial_dep_delay = int((cancelled_mask & df["dep_delay"].notna()).sum())

    delay_and_time_cols = [
        "dep_time",
        "dep_delay",
        "dep_del15",
        "taxi_out",
        "wheels_off",
        "wheels_on",
        "taxi_in",
        "arr_time",
        "arr_delay",
        "arr_del15",
        "actual_elapsed_time",
        "air_time",
    ]
    df.loc[cancelled_mask, delay_and_time_cols] = np.nan

    # Fill missing cancellation codes/reasons cleanly for non-cancelled flights
    df["cancellation_code"] = df["cancellation_code"].fillna("NONE")
    df["cancellation_reason"] = df["cancellation_reason"].fillna("Not Cancelled")

    # --- 4.5 Key Test Case B: Negative Delays (Early Flights) ---
    # Early departures/arrivals (delay < 0) are completely valid operational data.
    # Retain them and add explicit boolean flags rather than dropping or clipping.
    early_dep_count = int((df["dep_delay"] < 0).sum())
    early_arr_count = int((df["arr_delay"] < 0).sum())
    df["is_early_dep"] = np.where(
        df["dep_delay"].notna(), (df["dep_delay"] < 0).astype(int), np.nan
    )
    df["is_early_arr"] = np.where(
        df["arr_delay"].notna(), (df["arr_delay"] < 0).astype(int), np.nan
    )
    # Primary is_early flag based on arrival delay (matches On-Time Performance focus)
    df["is_early"] = df["is_early_arr"]

    # --- 4.6 Time Formatting (HHMM -> HH:MM, 2400 -> 00:00) ---
    count_2400_dep = int((df["dep_time"] == 2400).sum())
    count_2400_arr = int((df["arr_time"] == 2400).sum())

    df["sched_dep_time_str"] = format_hhmm_str(df["sched_dep_time"])
    df["dep_time_str"] = format_hhmm_str(df["dep_time"])
    df["sched_arr_time_str"] = format_hhmm_str(df["sched_arr_time"])
    df["arr_time_str"] = format_hhmm_str(df["arr_time"])

    # --- 4.7 Key Test Case C: Overnight Flights ---
    # Distinguish true midnight-crossing flights from same-day westbound
    # timezone-crossing flights (where arr_time < dep_time only due to local clock shift).
    sched_dep_min = hhmm_to_minutes(df["sched_dep_time"])
    dep_min = hhmm_to_minutes(df["dep_time"])
    arr_min = hhmm_to_minutes(df["arr_time"])

    valid_times = (
        (df["cancelled"] == 0)
        & df["dep_time"].notna()
        & df["arr_time"].notna()
        & df["actual_elapsed_time"].notna()
    )
    arr_lt_dep = valid_times & (arr_min < dep_min)
    diff_overnight = (1440 - dep_min + arr_min) - df["actual_elapsed_time"]
    diff_sameday = (arr_min - dep_min) - df["actual_elapsed_time"]

    true_overnight_mask = arr_lt_dep & (diff_overnight.abs() < diff_sameday.abs())
    timezone_shift_mask = arr_lt_dep & (diff_overnight.abs() >= diff_sameday.abs())

    df["is_overnight"] = np.where(
        df["cancelled"] == 0, true_overnight_mask.astype(int), 0
    )

    # Compute actual departure datetime (accounts for delays pushing departure past midnight)
    sched_dep_dt = df["flight_date"] + pd.to_timedelta(sched_dep_min, unit="m")
    actual_dep_dt = sched_dep_dt + pd.to_timedelta(df["dep_delay"].fillna(0), unit="m")
    df["actual_dep_date"] = np.where(
        (df["cancelled"] == 0) & df["dep_delay"].notna(),
        actual_dep_dt.dt.strftime("%Y-%m-%d"),
        pd.NA,
    )

    # Arrival calendar date at destination: actual departure date + 1 day if overnight
    arr_date_dt = actual_dep_dt.dt.normalize() + pd.to_timedelta(
        df["is_overnight"], unit="D"
    )
    df["arrival_date"] = np.where(
        valid_times,
        arr_date_dt.dt.strftime("%Y-%m-%d"),
        pd.NA,
    )

    # Duration in minutes: use validated actual_elapsed_time (accounts for timezones)
    df["duration_min"] = df["actual_elapsed_time"]

    # --- 4.8 Key Test Case D: Impossible Values & Extreme Delay Audit ---
    operated_mask = (df["cancelled"] == 0) & (df["diverted"] == 0)
    extreme_delay_mask = operated_mask & (
        (df["dep_delay"].abs() > 1440) | (df["arr_delay"].abs() > 1440)
    )
    # Check whether any extreme delay conflicts with actual_elapsed_time via schedule identity
    identity_diff = (
        df["arr_delay"] - (df["dep_delay"] + df["actual_elapsed_time"] - df["sched_elapsed_time"])
    ).abs()
    conflicting_extreme = int((extreme_delay_mask & (identity_diff > 5)).sum())
    impossible_elapsed = int(
        (operated_mask & ((df["actual_elapsed_time"] <= 0) | (df["air_time"] <= 0))).sum()
    )
    impossible_distance = int((df["distance"] <= 0).sum())

    # --- 4.9 Derived Columns ---
    month_map = {
        1: "January", 2: "February", 3: "March", 4: "April",
        5: "May", 6: "June", 7: "July", 8: "August",
        9: "September", 10: "October", 11: "November", 12: "December",
    }
    # Dataset day_of_week follows 1=Monday .. 7=Sunday (verify with flight_date)
    dow_map = {
        1: "Monday", 2: "Tuesday", 3: "Wednesday", 4: "Thursday",
        5: "Friday", 6: "Saturday", 7: "Sunday",
    }
    df["month_name"] = df["month"].map(month_map)
    df["day_of_week_name"] = df["day_of_week"].map(dow_map)
    df["route"] = df["origin"] + "-" + df["dest"]
    df["delay_category"] = classify_delay_vectorized(df)

    # Add surrogate primary key flight_id for Star Schema loading
    df.insert(0, "flight_id", np.arange(1, len(df) + 1))

    # Format flight_date back to YYYY-MM-DD string for clean CSV & SQL export
    df["flight_date"] = df["flight_date"].dt.strftime("%Y-%m-%d")

    stats = {
        "raw_rows": raw_rows,
        "cleaned_rows": len(df),
        "exact_dups_removed": exact_dups,
        "key_dups_removed": key_dups,
        "missing_codes_removed": missing_codes_count,
        "unmatched_airlines": len(unmatched_airlines),
        "unmatched_origins": len(unmatched_origins),
        "unmatched_dests": len(unmatched_dests),
        "date_mismatches": date_mismatch_count,
        "cancelled_total": cancelled_total,
        "cancelled_no_dep_time": cancelled_no_dep_time,
        "cancelled_partial_dep_time": cancelled_partial_dep_time,
        "cancelled_partial_dep_delay_nullified": cancelled_partial_dep_delay,
        "diverted_total": int((df["diverted"] == 1).sum()),
        "early_dep_count": early_dep_count,
        "early_arr_count": early_arr_count,
        "count_2400_dep_fixed": count_2400_dep,
        "count_2400_arr_fixed": count_2400_arr,
        "arr_lt_dep_total": int(arr_lt_dep.sum()),
        "true_overnight_count": int(true_overnight_mask.sum()),
        "timezone_shift_not_overnight": int(timezone_shift_mask.sum()),
        "extreme_delay_gt_24h": int(extreme_delay_mask.sum()),
        "conflicting_extreme_delays": conflicting_extreme,
        "impossible_elapsed": impossible_elapsed,
        "impossible_distance": impossible_distance,
    }
    return df, stats


# ---------------------------------------------------------------------------
# 5. Export Dimension & Fact CSVs
# ---------------------------------------------------------------------------
def save_cleaned_outputs(df: pd.DataFrame, airlines: pd.DataFrame, airports: pd.DataFrame):
    """Save cleaned flights fact table and airline/airport dimension CSVs."""
    flights_out = CLEANED_DIR / "flights_cleaned.csv"
    airline_out = CLEANED_DIR / "dim_airline.csv"
    airport_out = CLEANED_DIR / "dim_airport.csv"

    df.to_csv(flights_out, index=False)

    dim_airline = airlines[
        ["airline_code", "airline", "flights", "on_time_arrival_rate", "cancel_rate",
         "first_flight_date", "last_flight_date"]
    ].rename(columns={"airline": "airline_name"})
    dim_airline.to_csv(airline_out, index=False)

    dim_airport = airports[
        ["iata_code", "icao_code", "airport_name", "city", "state",
         "latitude", "longitude", "elevation_ft", "airport_type"]
    ].rename(columns={"iata_code": "airport_code"})
    dim_airport.to_csv(airport_out, index=False)

    print(f"\nSaved: {flights_out} ({len(df):,} rows)")
    print(f"Saved: {airline_out} ({len(dim_airline):,} rows)")
    print(f"Saved: {airport_out} ({len(dim_airport):,} rows)")


# ---------------------------------------------------------------------------
# 6. Exploratory Data Analysis & Charts
# ---------------------------------------------------------------------------
def generate_eda_charts(df: pd.DataFrame):
    """Generate and save 6 high-resolution EDA charts in reports/charts/."""
    operated = df[(df["cancelled"] == 0) & (df["diverted"] == 0)].copy()

    # Chart 1: Average Arrival & Departure Delay by Airline
    airline_stats = (
        operated.groupby(["airline_code", "airline"], as_index=False)
        .agg(
            avg_arr_delay=("arr_delay", "mean"),
            avg_dep_delay=("dep_delay", "mean"),
            flights=("flight_id", "count"),
        )
        .sort_values("avg_arr_delay", ascending=False)
    )
    fig, ax = plt.subplots(figsize=(11, 6))
    x = np.arange(len(airline_stats))
    w = 0.38
    ax.bar(x - w / 2, airline_stats["avg_dep_delay"], width=w, label="Avg Departure Delay", color="#1f77b4")
    ax.bar(x + w / 2, airline_stats["avg_arr_delay"], width=w, label="Avg Arrival Delay", color="#ff7f0e")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(airline_stats["airline_code"], fontsize=10)
    ax.set_ylabel("Average Delay (minutes)")
    ax.set_title("Average Departure & Arrival Delay by Airline (2025-2026)", fontsize=13, fontweight="bold")
    ax.legend()
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "01_delay_by_airline.png")
    plt.close()

    # Chart 2: Top 15 Worst Origin Airports by Avg Departure Delay (min 500 flights)
    airport_stats = (
        df[df["cancelled"] == 0]
        .groupby(["origin", "origin_city"], as_index=False)
        .agg(avg_dep_delay=("dep_delay", "mean"), total_flights=("flight_id", "count"))
    )
    top15_airports = (
        airport_stats[airport_stats["total_flights"] >= 500]
        .sort_values("avg_dep_delay", ascending=False)
        .head(15)
    )
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.barplot(data=top15_airports, x="avg_dep_delay", y="origin", color="#d62728", ax=ax)
    ax.set_xlabel("Average Departure Delay (minutes)")
    ax.set_ylabel("Origin Airport (IATA)")
    ax.set_title("Top 15 Origin Airports by Average Departure Delay (Min 500 Flights)", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "02_top15_worst_airports.png")
    plt.close()

    # Chart 3: Monthly Trend — Avg Arrival Delay & Cancellation Rate
    df_ym = df.copy()
    df_ym["year_month"] = df_ym["year"].astype(str) + "-" + df_ym["month"].astype(str).str.zfill(2)
    monthly = (
        df_ym.groupby("year_month", as_index=False)
        .agg(
            total_flights=("flight_id", "count"),
            cancelled_flights=("cancelled", "sum"),
            avg_arr_delay=("arr_delay", "mean"),
        )
        .sort_values("year_month")
    )
    monthly["cancel_rate_pct"] = monthly["cancelled_flights"] / monthly["total_flights"] * 100

    fig, ax1 = plt.subplots(figsize=(12, 5.5))
    ax1.plot(monthly["year_month"], monthly["avg_arr_delay"], marker="o", color="#1f77b4", linewidth=2, label="Avg Arrival Delay (min)")
    ax1.set_ylabel("Avg Arrival Delay (minutes)", color="#1f77b4")
    ax1.tick_params(axis="x", rotation=45)
    ax2 = ax1.twinx()
    ax2.plot(monthly["year_month"], monthly["cancel_rate_pct"], marker="s", linestyle="--", color="#d62728", linewidth=2, label="Cancellation Rate (%)")
    ax2.set_ylabel("Cancellation Rate (%)", color="#d62728")
    ax1.set_title("Monthly Trend: Average Arrival Delay vs. Cancellation Rate (Jan 2025 – Aug 2026)", fontsize=13, fontweight="bold")
    fig.legend(loc="upper left", bbox_to_anchor=(0.12, 0.88))
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "03_monthly_delay_and_cancel_trend.png")
    plt.close()

    # Chart 4: Top 5 Worst Routes (Minimum 100 Operated Flights)
    route_stats = (
        operated.groupby("route", as_index=False)
        .agg(avg_arr_delay=("arr_delay", "mean"), flights=("flight_id", "count"))
    )
    top5_routes = (
        route_stats[route_stats["flights"] >= 100]
        .sort_values("avg_arr_delay", ascending=False)
        .head(5)
    )
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.barh(top5_routes["route"][::-1], top5_routes["avg_arr_delay"][::-1], color="#9467bd")
    for bar in bars:
        w_val = bar.get_width()
        ax.text(w_val + 0.4, bar.get_y() + bar.get_height() / 2, f"{w_val:.2f} min", va="center")
    ax.set_xlabel("Average Arrival Delay (minutes)")
    ax.set_ylabel("Route (Origin-Dest)")
    ax.set_title("Top 5 Worst Routes by Average Arrival Delay (Min 100 Operated Flights)", fontsize=12, fontweight="bold")
    ax.set_xlim(0, top5_routes["avg_arr_delay"].max() * 1.18)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "04_top5_worst_routes.png")
    plt.close()

    # Chart 5: Cancellation Reasons Breakdown
    cancel_df = df[df["cancelled"] == 1]["cancellation_reason"].value_counts().reset_index()
    cancel_df.columns = ["reason", "count"]
    fig, ax = plt.subplots(figsize=(8, 5))
    colors = ["#d62728", "#ff7f0e", "#2ca02c", "#1f77b4"]
    ax.pie(
        cancel_df["count"],
        labels=[f"{r} ({c:,})" for r, c in zip(cancel_df["reason"], cancel_df["count"])],
        autopct="%1.1f%%",
        startangle=140,
        colors=colors[: len(cancel_df)],
        wedgeprops={"width": 0.45, "edgecolor": "white"},
    )
    ax.set_title(f"Cancellation Reasons Breakdown (Total Cancelled: {len(df[df['cancelled'] == 1]):,})", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "05_cancellation_reasons.png")
    plt.close()

    # Chart 6: Delay Cause Minutes Share (Carrier, Weather, NAS, Security, Late Aircraft)
    cause_cols = [
        "carrier_delay", "weather_delay", "nas_delay", "security_delay", "late_aircraft_delay"
    ]
    cause_totals = operated[cause_cols].sum().sort_values(ascending=True)
    cause_labels = {
        "carrier_delay": "Carrier Delay",
        "weather_delay": "Weather Delay",
        "nas_delay": "National Air System (NAS)",
        "security_delay": "Security Delay",
        "late_aircraft_delay": "Late Aircraft Delay",
    }
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh([cause_labels[c] for c in cause_totals.index], cause_totals.values / 1e6, color="#2ca02c")
    ax.set_xlabel("Total Delay Minutes (Millions)")
    ax.set_title("Total Delay Minutes by FAA Cause Category", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "06_delay_causes_breakdown.png")
    plt.close()

    print(f"Saved 6 EDA charts in: {CHARTS_DIR}")


# ---------------------------------------------------------------------------
# 7. Summary Report Printer
# ---------------------------------------------------------------------------
def print_summary(df: pd.DataFrame, stats: dict):
    """Print before/after cleaning summary and key KPIs for verification."""
    operated = df[(df["cancelled"] == 0) & (df["diverted"] == 0)]
    non_cancelled = df[df["cancelled"] == 0]

    print("\n" + "=" * 70)
    print("BEFORE / AFTER CLEANING SUMMARY")
    print("=" * 70)
    print(f"Rows before cleaning                 : {stats['raw_rows']:,}")
    print(f"Rows after cleaning                  : {stats['cleaned_rows']:,}")
    print(f"Exact duplicates removed             : {stats['exact_dups_removed']:,}")
    print(f"Logical key duplicates removed       : {stats['key_dups_removed']:,}")
    print(f"Missing code rows removed            : {stats['missing_codes_removed']:,}")
    print(f"Date consistency mismatches          : {stats['date_mismatches']:,}")
    print(f"Unmatched airline/airport codes      : {stats['unmatched_airlines']} / {stats['unmatched_origins']} / {stats['unmatched_dests']}")
    print("-" * 70)
    print("KEY TEST CASES HANDLED:")
    print(f"  [A] Cancelled flights kept         : {stats['cancelled_total']:,}")
    print(f"      - Missing dep_time             : {stats['cancelled_no_dep_time']:,}")
    print(f"      - Partial dep_time nullified   : {stats['cancelled_partial_dep_time']:,}")
    print(f"      - Partial dep_delay nullified  : {stats['cancelled_partial_dep_delay_nullified']:,}")
    print(f"  [B] Negative delays (early) kept   : {stats['early_dep_count']:,} dep / {stats['early_arr_count']:,} arr")
    print(f"  [C] arr_time < dep_time (operated) : {stats['arr_lt_dep_total']:,}")
    print(f"      - True overnight flights       : {stats['true_overnight_count']:,}")
    print(f"      - Westbound timezone shifts    : {stats['timezone_shift_not_overnight']:,}")
    print(f"  [D] 2400 -> 00:00 times fixed      : {stats['count_2400_dep_fixed']} dep / {stats['count_2400_arr_fixed']} arr")
    print(f"      - Extreme delays (>24h) valid  : {stats['extreme_delay_gt_24h']:,} (conflicts: {stats['conflicting_extreme_delays']})")
    print(f"      - Impossible elapsed/distance  : {stats['impossible_elapsed']} / {stats['impossible_distance']}")
    print("-" * 70)
    print("OVERALL KPI SNAPSHOT:")
    print(f"  Total Scheduled Flights            : {len(df):,}")
    print(f"  Operated Flights                   : {len(operated):,}")
    print(f"  Cancelled Flights                  : {stats['cancelled_total']:,} ({stats['cancelled_total']/len(df)*100:.2f}%)")
    print(f"  Diverted Flights                   : {stats['diverted_total']:,} ({stats['diverted_total']/len(df)*100:.2f}%)")
    print(f"  Avg Departure Delay (non-cancelled): {non_cancelled['dep_delay'].mean():.2f} min")
    print(f"  Avg Arrival Delay (operated)       : {operated['arr_delay'].mean():.2f} min")
    otp = (operated["arr_delay"] <= 15).mean() * 100
    print(f"  On-Time Performance (<=15 min)     : {otp:.2f}%")
    print(f"  Delay Rate (>15 min)               : {100 - otp:.2f}%")
    print("=" * 70)


if __name__ == "__main__":
    raw_flights, raw_airlines, raw_airports = load_raw_data()
    cleaned_df, summary_stats = clean_flights_data(raw_flights, raw_airlines, raw_airports)
    save_cleaned_outputs(cleaned_df, raw_airlines, raw_airports)
    generate_eda_charts(cleaned_df)
    print_summary(cleaned_df, summary_stats)
