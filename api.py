"""
A small API that answers questions from my database (not the live Open-Meteo API).

Run:   python -m uvicorn api:app --reload
Open:  http://127.0.0.1:8000/docs   (FastAPI makes this test page for free)

It only READS the "hourly" table that pipeline.py builds, so run the pipeline first.
"""
import sqlite3

from fastapi import FastAPI, HTTPException, Query

DB_FILE = "air_quality.db"
CREDIT = "Air quality and weather data by Open-Meteo.com (CC BY 4.0). Model estimates."

app = FastAPI(
    title="India Air Quality API",
    description="When and where is it unsafe to be outside? 8 Indian cities, hourly. "
                + CREDIT,
)


def run_query(sql, params=()):
    """Run a SELECT and return a list of dicts (one per row).
    mode=ro opens the database read-only, so the API can never change my data."""
    conn = sqlite3.connect(f"file:{DB_FILE}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row          # rows behave like dicts
    try:
        return [dict(row) for row in conn.execute(sql, params)]
    finally:
        conn.close()


def find_city(name):
    """Turn 'delhi' or 'DELHI' into 'Delhi'. 404 if it's not one of my cities."""
    rows = run_query("SELECT name FROM dim_city WHERE LOWER(name) = LOWER(?)",
                     (name,))
    if not rows:
        raise HTTPException(status_code=404, detail=f"No city called '{name}'")
    return rows[0]["name"]


@app.get("/")
def home():
    """What this API is and what you can ask it."""
    return {
        "question": "When and where is it unsafe to be outside?",
        "try": ["/cities", "/cities/Delhi", "/cities/Delhi/hours",
                "/cities/Delhi/worst-hours?limit=5"],
        "credit": CREDIT,
    }


@app.get("/cities")
def all_cities():
    """Every city, worst first: % of unhealthy hours (US AQI > 150) and averages."""
    return run_query("""
        SELECT city,
               ROUND(100.0 * SUM(is_unhealthy) / COUNT(*), 1) AS pct_unhealthy_hours,
               ROUND(AVG(pm2_5), 1)  AS avg_pm2_5,
               ROUND(AVG(ozone), 1)  AS avg_ozone,
               COUNT(*)              AS hours,
               MIN(time)             AS first_hour,
               MAX(time)             AS last_hour
        FROM hourly
        GROUP BY city
        ORDER BY pct_unhealthy_hours DESC
    """)


@app.get("/cities/{city}")
def one_city(city: str):
    """Summary for one city."""
    name = find_city(city)
    return run_query("""
        SELECT city,
               ROUND(100.0 * SUM(is_unhealthy) / COUNT(*), 1) AS pct_unhealthy_hours,
               ROUND(AVG(pm2_5), 1)  AS avg_pm2_5,
               ROUND(MAX(pm2_5), 1)  AS max_pm2_5,
               ROUND(AVG(ozone), 1)  AS avg_ozone,
               ROUND(MAX(ozone), 1)  AS max_ozone,
               COUNT(*)              AS hours
        FROM hourly
        WHERE city = ?
    """, (name,))[0]


@app.get("/cities/{city}/hours")
def by_hour(city: str):
    """The 'when' answer: for each hour of the day (0-23), how often it was
    unhealthy and the average PM2.5 and ozone."""
    name = find_city(city)
    return run_query("""
        SELECT hour,
               ROUND(100.0 * SUM(is_unhealthy) / COUNT(*), 1) AS pct_unhealthy_hours,
               ROUND(AVG(pm2_5), 1) AS avg_pm2_5,
               ROUND(AVG(ozone), 1) AS avg_ozone
        FROM hourly
        WHERE city = ?
        GROUP BY hour
        ORDER BY hour
    """, (name,))


@app.get("/cities/{city}/worst-hours")
def worst_hours(city: str, limit: int = Query(10, ge=1, le=100)):
    """The single worst hours on record for a city, by US AQI."""
    name = find_city(city)
    return run_query("""
        SELECT time, us_aqi, aqi_category, pm2_5, ozone, temperature_2m, wind_speed_10m
        FROM hourly
        WHERE city = ?
        ORDER BY us_aqi DESC, time
        LIMIT ?
    """, (name, limit))
