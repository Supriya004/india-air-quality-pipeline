"""
Day 2: create the SQLite database and load ONE city (Delhi) into it.

Run:   python load_delhi.py
Needs: requests (pip install requests). sqlite3 comes with Python.
Run it twice: the row counts must stay the same (no duplicates).
"""
import sqlite3
from datetime import datetime

import requests

DB_FILE = "air_quality.db"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

CITIES = [  # name, latitude, longitude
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
PAST_DAYS = 7


def fetch(url, latitude, longitude, variables):
    """EXTRACT: ask the API and return its 'hourly' part (a dict of lists)."""
    response = requests.get(url, params={
        "latitude": latitude,
        "longitude": longitude,
        "hourly": ",".join(variables),
        "past_days": PAST_DAYS,
        "forecast_days": 1,
        "timezone": "Asia/Kolkata",
    }, timeout=30)
    response.raise_for_status()
    return response.json()["hourly"]


def to_rows(city_id, hourly, variables, fetched_at, last_hour):
    """TRANSFORM: turn the dict of lists into one row (tuple) per hour.

    Hours later than 'last_hour' have not happened yet (they are forecasts),
    so they are left out. This is a decision recorded in DECISIONS.md.
    """
    rows = []
    for i, time in enumerate(hourly["time"]):
        if time > last_hour:          # ISO timestamps compare correctly as text
            continue
        values = [hourly[v][i] for v in variables]
        rows.append((city_id, time, *values, fetched_at))
    return rows


def load_rows(conn, table, columns, rows):
    """LOAD: INSERT OR REPLACE = add the row, or overwrite the row with the
    same primary key. Running twice therefore gives the same table."""
    placeholders = ", ".join("?" for _ in columns)
    sql = (f"INSERT OR REPLACE INTO {table} ({', '.join(columns)}) "
           f"VALUES ({placeholders})")
    conn.executemany(sql, rows)


def main():
    conn = sqlite3.connect(DB_FILE)

    with open("schema.sql") as f:
        conn.executescript(f.read())               # create the tables

    conn.executemany(                              # cities: add if missing
        "INSERT OR IGNORE INTO dim_city (name, latitude, longitude) VALUES (?, ?, ?)",
        CITIES)

    name = "Delhi"
    city_id, lat, lon = conn.execute(
        "SELECT city_id, latitude, longitude FROM dim_city WHERE name = ?",
        (name,)).fetchone()

    fetched_at = datetime.now().isoformat(timespec="seconds")
    last_hour = datetime.now().strftime("%Y-%m-%dT%H:00")  # this PC is on IST

    air = fetch(AIR_QUALITY_URL, lat, lon, AIR_VARS)
    weather = fetch(WEATHER_URL, lat, lon, WEATHER_VARS)

    air_rows = to_rows(city_id, air, AIR_VARS, fetched_at, last_hour)
    weather_rows = to_rows(city_id, weather, WEATHER_VARS, fetched_at, last_hour)

    load_rows(conn, "raw_air_quality",
              ["city_id", "time", *AIR_VARS, "fetched_at"], air_rows)
    load_rows(conn, "raw_weather",
              ["city_id", "time", *WEATHER_VARS, "fetched_at"], weather_rows)
    conn.commit()

    for table in ("dim_city", "raw_air_quality", "raw_weather"):
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"{table}: {count} rows")
    conn.close()


if __name__ == "__main__":
    main()
