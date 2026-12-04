"""
Day 3: load all 8 cities into the database.

Run:      python pipeline.py                  (last 3 days, the normal daily run)
Backfill: python pipeline.py --past-days 92   (as far back as the API allows)

Needs: requests (pip install requests). sqlite3 comes with Python.
Safe to re-run: INSERT OR REPLACE means the same city + hour is never stored twice.
Log: everything is also written to pipeline.log.
"""
import argparse
import logging
import sqlite3
import sys
import time
from datetime import datetime, timedelta, timezone

import requests

DB_FILE = "air_quality.db"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

CITIES = [  # name, latitude, longitude (same list as load_delhi.py)
    ("Delhi", 28.6139, 77.2090),
    ("Mumbai", 19.0760, 72.8777),
    ("Bengaluru", 12.9716, 77.5946),
    ("Chennai", 13.0827, 80.2707),
    ("Kolkata", 22.5726, 88.3639),
    ("Hyderabad", 17.3850, 78.4867),
    ("Pune", 18.5204, 73.8567),
    ("Ahmedabad", 23.0225, 72.5714),
]
AIR_VARS = ["pm2_5", "pm10", "us_aqi"]
WEATHER_VARS = ["temperature_2m", "relative_humidity_2m", "precipitation",
                "wind_speed_10m"]

RETRY_WAITS = [2, 4]      # seconds to wait before the 2nd and 3rd attempt
PAUSE_BETWEEN_CALLS = 1   # seconds, to be polite to the free API
IST = timezone(timedelta(hours=5, minutes=30))  # India time, no tzdata needed

log = logging.getLogger("pipeline")


def setup_logging():
    """Write log lines to the screen AND to pipeline.log."""
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s",
                            datefmt="%Y-%m-%d %H:%M:%S")
    log.setLevel(logging.INFO)
    for handler in (logging.StreamHandler(sys.stdout),
                    logging.FileHandler("pipeline.log", encoding="utf-8")):
        handler.setFormatter(fmt)
        log.addHandler(handler)


def fetch(url, latitude, longitude, variables, past_days):
    """EXTRACT: call the API, retrying after 2 s and 4 s if it fails.

    Returns the 'hourly' part of the answer (a dict of parallel lists).
    If all 3 attempts fail, the last error is raised to the caller.
    """
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": ",".join(variables),
        "past_days": past_days,
        "forecast_days": 1,
        "timezone": "Asia/Kolkata",
    }
    for attempt in range(1, len(RETRY_WAITS) + 2):     # attempts 1, 2, 3
        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()                 # 4xx/5xx -> error
            return response.json()["hourly"]
        except (requests.RequestException, KeyError, ValueError) as err:
            if attempt > len(RETRY_WAITS):
                raise                                   # out of attempts
            wait = RETRY_WAITS[attempt - 1]
            log.warning("attempt %d failed (%s), retrying in %d s",
                        attempt, err, wait)
            time.sleep(wait)


def to_rows(city_id, hourly, variables, fetched_at, last_hour):
    """TRANSFORM: dict of lists -> one tuple per hour, forecasts dropped."""
    times = hourly["time"]
    for v in variables:                     # every list must match "time"
        if len(hourly[v]) != len(times):
            raise ValueError(f"{v} has {len(hourly[v])} values "
                             f"but there are {len(times)} timestamps")
    rows = []
    for i, t in enumerate(times):
        if t > last_hour:                   # ISO text compares correctly
            continue
        rows.append((city_id, t, *[hourly[v][i] for v in variables],
                     fetched_at))
    return rows


def load_rows(conn, table, variables, rows):
    """LOAD: add the row, or overwrite the row with the same primary key."""
    columns = ["city_id", "time", *variables, "fetched_at"]
    placeholders = ", ".join("?" for _ in columns)
    conn.executemany(f"INSERT OR REPLACE INTO {table} ({', '.join(columns)}) "
                     f"VALUES ({placeholders})", rows)


def run_city(conn, city_id, name, lat, lon, past_days):
    """Fetch BOTH APIs first, then write both tables in ONE transaction.
    If anything fails, nothing is written for this city."""
    fetched_at = datetime.now(IST).strftime("%Y-%m-%dT%H:%M:%S")
    last_hour = datetime.now(IST).strftime("%Y-%m-%dT%H:00")

    air = fetch(AIR_QUALITY_URL, lat, lon, AIR_VARS, past_days)
    time.sleep(PAUSE_BETWEEN_CALLS)
    weather = fetch(WEATHER_URL, lat, lon, WEATHER_VARS, past_days)
    time.sleep(PAUSE_BETWEEN_CALLS)

    air_rows = to_rows(city_id, air, AIR_VARS, fetched_at, last_hour)
    weather_rows = to_rows(city_id, weather, WEATHER_VARS, fetched_at,
                           last_hour)

    with conn:      # one transaction: commits at the end, rolls back on error
        load_rows(conn, "raw_air_quality", AIR_VARS, air_rows)
        load_rows(conn, "raw_weather", WEATHER_VARS, weather_rows)
    log.info("%s: received %d air quality rows, %d weather rows",
             name, len(air_rows), len(weather_rows))


def print_counts(conn):
    """Rows per city now in the database (after this run)."""
    print("\ncity        air_rows  weather_rows  first_hour        last_hour")
    sql = """
        SELECT c.name,
               (SELECT COUNT(*) FROM raw_air_quality a WHERE a.city_id = c.city_id),
               (SELECT COUNT(*) FROM raw_weather w WHERE w.city_id = c.city_id),
               (SELECT MIN(time) FROM raw_air_quality a WHERE a.city_id = c.city_id),
               (SELECT MAX(time) FROM raw_air_quality a WHERE a.city_id = c.city_id)
        FROM dim_city c ORDER BY c.city_id
    """
    for name, n_air, n_wx, first, last in conn.execute(sql):
        print(f"{name:<11} {n_air:>8}  {n_wx:>12}  {first or '-':<16}  {last or '-'}")


def main():
    parser = argparse.ArgumentParser(description="Load 8 Indian cities.")
    parser.add_argument("--past-days", type=int, default=3,
                        help="how many past days to ask for (0-92)")
    args = parser.parse_args()
    if not 0 <= args.past_days <= 92:
        parser.error("--past-days must be between 0 and 92")

    setup_logging()
    log.info("run started, past_days=%d", args.past_days)

    conn = sqlite3.connect(DB_FILE)
    with open("schema.sql") as f:
        conn.executescript(f.read())
    with conn:
        conn.executemany("INSERT OR IGNORE INTO dim_city (name, latitude, "
                         "longitude) VALUES (?, ?, ?)", CITIES)

    failed = []
    for city_id, name, lat, lon in conn.execute(
            "SELECT city_id, name, latitude, longitude FROM dim_city "
            "ORDER BY city_id").fetchall():
        try:
            run_city(conn, city_id, name, lat, lon, args.past_days)
        except Exception as err:            # one bad city must not stop the rest
            log.error("%s FAILED, nothing written: %s", name, err)
            failed.append(name)

    print_counts(conn)
    conn.close()

    if failed:
        log.error("run finished with failures: %s", ", ".join(failed))
        sys.exit(1)
    log.info("run finished, all %d cities OK", len(CITIES))


if __name__ == "__main__":
    main()
