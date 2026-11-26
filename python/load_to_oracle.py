"""
load_to_oracle.py — Batch Star Schema Loader for Oracle Database (python-oracledb)
Project No. 17 | Airline Delay and Cancellation Analysis

Loads cleaned dimension and fact CSVs from data/cleaned/ into Oracle XE using
python-oracledb in Thin mode (no Oracle Instant Client required).

Usage:
    # 1. Start Oracle XE via Docker:
    #    docker run -d --name oracle-xe -p 1521:1521 -e ORACLE_PASSWORD=OraclePass123 gvenzl/oracle-xe:21-slim
    #
    # 2. Run DDL + Load + Views:
    #    ./venv/bin/python python/load_to_oracle.py --init-ddl --create-views
    #
    # Optional quick sample load (e.g., 50,000 rows):
    #    ./venv/bin/python python/load_to_oracle.py --init-ddl --create-views --limit 50000
"""

import argparse
import os
from pathlib import Path
import numpy as np
import oracledb
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEANED_DIR = PROJECT_ROOT / "data" / "cleaned"
SQL_DIR = PROJECT_ROOT / "sql"


def split_sql_statements(sql_text: str) -> list[str]:
    """Strip single-line SQL comments and split script into executable statements."""
    lines = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        lines.append(line)
    cleaned_sql = "\n".join(lines)
    return [stmt.strip() for stmt in cleaned_sql.split(";") if stmt.strip()]


def execute_sql_file(cursor: oracledb.Cursor, sql_path: Path, ignore_drop_errors: bool = False):
    """Execute all statements in a .sql file."""
    statements = split_sql_statements(sql_path.read_text(encoding="utf-8"))
    for stmt in statements:
        upper = stmt.upper()
        # Skip standalone verification SELECTs in 02_load.sql during automated load
        if upper.startswith("SELECT ") or upper == "COMMIT":
            continue
        try:
            cursor.execute(stmt)
        except oracledb.DatabaseError as exc:
            if ignore_drop_errors and ("ORA-00942" in str(exc) or "ORA-02289" in str(exc)):
                continue
            raise


def drop_existing_objects(cursor: oracledb.Cursor):
    """Drop existing views and star-schema tables cleanly if resetting."""
    objects = [
        ("VIEW", "vw_cancellations"),
        ("VIEW", "vw_worst_routes"),
        ("VIEW", "vw_monthly_trend"),
        ("VIEW", "vw_airport_delay"),
        ("VIEW", "vw_airline_delay"),
        ("TABLE", "fact_flights"),
        ("TABLE", "dim_cancellation_reason"),
        ("TABLE", "dim_date"),
        ("TABLE", "dim_airport"),
        ("TABLE", "dim_airline"),
    ]
    for obj_type, name in objects:
        suffix = " CASCADE CONSTRAINTS" if obj_type == "TABLE" else ""
        try:
            cursor.execute(f"DROP {obj_type} {name}{suffix}")
        except oracledb.DatabaseError:
            pass


def df_to_oracle_rows(df: pd.DataFrame) -> list[tuple]:
    """Convert DataFrame rows to Python tuples with None for NaN/NaT/pd.NA."""
    clean_df = df.astype(object).where(pd.notna(df), None)
    return [tuple(row) for row in clean_df.itertuples(index=False, name=None)]


def load_dimensions(cursor: oracledb.Cursor, flights_df: pd.DataFrame):
    """Load DIM_AIRLINE, DIM_AIRPORT, DIM_DATE, and DIM_CANCELLATION_REASON."""
    # 1. DIM_AIRLINE
    airlines = pd.read_csv(CLEANED_DIR / "dim_airline.csv")
    airlines["first_flight_date"] = pd.to_datetime(airlines["first_flight_date"]).dt.date
    airlines["last_flight_date"] = pd.to_datetime(airlines["last_flight_date"]).dt.date
    cursor.executemany(
        """
        INSERT INTO dim_airline (
            airline_code, airline_name, total_network_flights,
            on_time_arrival_rate, cancel_rate, first_flight_date, last_flight_date
        ) VALUES (:1, :2, :3, :4, :5, :6, :7)
        """,
        df_to_oracle_rows(airlines),
    )
    print(f"Loaded DIM_AIRLINE: {len(airlines):,} rows")

    # 2. DIM_AIRPORT
    airports = pd.read_csv(CLEANED_DIR / "dim_airport.csv")
    cursor.executemany(
        """
        INSERT INTO dim_airport (
            airport_code, icao_code, airport_name, city, state,
            latitude, longitude, elevation_ft, airport_type
        ) VALUES (:1, :2, :3, :4, :5, :6, :7, :8, :9)
        """,
        df_to_oracle_rows(airports),
    )
    print(f"Loaded DIM_AIRPORT: {len(airports):,} rows")

    # 3. DIM_DATE (built directly from unique flight_date values in FACT_FLIGHTS)
    dates = pd.to_datetime(flights_df["flight_date"].unique()).sort_values()
    dim_date = pd.DataFrame({"full_date": dates})
    dim_date["date_key"] = dim_date["full_date"].dt.strftime("%Y%m%d").astype(int)
    dim_date["year_num"] = dim_date["full_date"].dt.year
    dim_date["quarter_num"] = dim_date["full_date"].dt.quarter
    dim_date["month_num"] = dim_date["full_date"].dt.month
    dim_date["month_name"] = dim_date["full_date"].dt.month_name()
    dim_date["day_of_month"] = dim_date["full_date"].dt.day
    dim_date["day_of_week"] = dim_date["full_date"].dt.dayofweek + 1  # 1=Mon..7=Sun
    dim_date["day_name"] = dim_date["full_date"].dt.day_name()
    dim_date["is_weekend"] = dim_date["day_of_week"].isin([6, 7]).astype(int)
    dim_date["full_date"] = dim_date["full_date"].dt.date

    dim_date = dim_date[
        [
            "date_key", "full_date", "year_num", "quarter_num", "month_num",
            "month_name", "day_of_month", "day_of_week", "day_name", "is_weekend",
        ]
    ]
    cursor.executemany(
        """
        INSERT INTO dim_date (
            date_key, full_date, year_num, quarter_num, month_num,
            month_name, day_of_month, day_of_week, day_name, is_weekend
        ) VALUES (:1, :2, :3, :4, :5, :6, :7, :8, :9, :10)
        """,
        df_to_oracle_rows(dim_date),
    )
    print(f"Loaded DIM_DATE: {len(dim_date):,} rows")

    # 4. DIM_CANCELLATION_REASON (via 02_load.sql MERGE)
    execute_sql_file(cursor, SQL_DIR / "02_load.sql")
    print("Loaded DIM_CANCELLATION_REASON: 5 lookup rows")


def load_fact_flights(cursor: oracledb.Cursor, flights_df: pd.DataFrame, batch_size: int = 10000):
    """Batch-insert FACT_FLIGHTS into Oracle."""
    df = flights_df.copy()
    df["date_key"] = pd.to_datetime(df["flight_date"]).dt.strftime("%Y%m%d").astype(int)
    df["actual_dep_date"] = pd.to_datetime(df["actual_dep_date"], errors="coerce").dt.date
    df["arrival_date"] = pd.to_datetime(df["arrival_date"], errors="coerce").dt.date

    fact_cols = [
        "flight_id", "date_key", "airline_code", "origin", "dest",
        "cancellation_code", "tail_number", "flight_number", "route",
        "sched_dep_time_str", "dep_time_str", "dep_delay", "dep_del15",
        "sched_arr_time_str", "arr_time_str", "arr_delay", "arr_del15",
        "cancelled", "diverted", "sched_elapsed_time", "actual_elapsed_time",
        "duration_min", "air_time", "distance", "carrier_delay",
        "weather_delay", "nas_delay", "security_delay", "late_aircraft_delay",
        "is_early_dep", "is_early_arr", "is_early", "is_overnight",
        "actual_dep_date", "arrival_date", "delay_category",
    ]
    df = df[fact_cols]

    insert_sql = """
        INSERT INTO fact_flights (
            flight_id, date_key, airline_code, origin_airport, dest_airport,
            cancellation_code, tail_number, flight_number, route,
            sched_dep_time_str, dep_time_str, dep_delay, dep_del15,
            sched_arr_time_str, arr_time_str, arr_delay, arr_del15,
            cancelled, diverted, sched_elapsed_time, actual_elapsed_time,
            duration_min, air_time, distance, carrier_delay,
            weather_delay, nas_delay, security_delay, late_aircraft_delay,
            is_early_dep, is_early_arr, is_early, is_overnight,
            actual_dep_date, arrival_date, delay_category
        ) VALUES (
            :1, :2, :3, :4, :5, :6, :7, :8, :9,
            :10, :11, :12, :13, :14, :15, :16, :17,
            :18, :19, :20, :21, :22, :23, :24, :25,
            :26, :27, :28, :29, :30, :31, :32, :33,
            :34, :35, :36
        )
    """

    total = len(df)
    for start in range(0, total, batch_size):
        chunk = df.iloc[start : start + batch_size]
        cursor.executemany(insert_sql, df_to_oracle_rows(chunk))
        print(f"  Inserted FACT_FLIGHTS rows {start + 1:,} – {min(start + batch_size, total):,}")


def main():
    parser = argparse.ArgumentParser(description="Load cleaned flight data into Oracle XE.")
    parser.add_argument("--user", default=os.getenv("ORACLE_USER", "system"))
    parser.add_argument("--password", default=os.getenv("ORACLE_PASSWORD", "OraclePass123"))
    parser.add_argument("--dsn", default=os.getenv("ORACLE_DSN", "localhost:1521/XEPDB1"))
    parser.add_argument("--limit", type=int, default=None, help="Optional row limit (e.g., 50000)")
    parser.add_argument("--batch-size", type=int, default=10000)
    parser.add_argument("--init-ddl", action="store_true", help="Drop & recreate star schema tables")
    parser.add_argument("--create-views", action="store_true", help="Create Power BI views from 04_views.sql")
    args = parser.parse_args()

    flights_df = pd.read_csv(CLEANED_DIR / "flights_cleaned.csv", nrows=args.limit, low_memory=False)
    print(f"Read {len(flights_df):,} rows from flights_cleaned.csv")

    with oracledb.connect(user=args.user, password=args.password, dsn=args.dsn) as conn:
        with conn.cursor() as cursor:
            if args.init_ddl:
                print("Initializing Star Schema DDL (01_ddl.sql)...")
                drop_existing_objects(cursor)
                execute_sql_file(cursor, SQL_DIR / "01_ddl.sql")

            load_dimensions(cursor, flights_df)
            load_fact_flights(cursor, flights_df, batch_size=args.batch_size)
            conn.commit()

            if args.create_views:
                print("Creating Power BI reporting views (04_views.sql)...")
                execute_sql_file(cursor, SQL_DIR / "04_views.sql")
                conn.commit()

    print("Oracle load completed successfully.")


if __name__ == "__main__":
    main()
