# India Air Quality Pipeline

A small data pipeline I'm building to collect hourly air quality and weather data for 8 Indian cities, store it in SQLite, clean it, and answer one question: **when and where is it unsafe to be outside?**

Status: work in progress.

## How it works

```
Open-Meteo API -> extract (Python) -> load (SQLite) -> clean (SQL) -> analyze + dashboard -> small API (later)
```

Cities: Delhi, Mumbai, Bengaluru, Chennai, Kolkata, Hyderabad, Pune, Ahmedabad.

## About the data

Air quality values come from a global atmospheric model (CAMS) through Open-Meteo. They are modelled estimates, not readings from ground sensors, and the resolution is coarse outside Europe. So they are good for city-level patterns, not street-level claims.

Air quality and weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0).

## What I've found so far

This is a first look at about 8 days of Delhi data (Nov 25 – Dec 2), so treat it as a hint and not a result.

- PM2.5 has a clear daily cycle: on average it's lowest in the afternoon (around 15:00) and highest in the morning (08:00). An earlier 3-day sample said 22:00, which showed me how much small samples can mislead.
- The `us_aqi` column from the API doesn't follow hourly `pm2_5` (the correlation was close to 0 in my sample), so I use `pm2_5` for hour-of-day analysis.
- The air quality and weather APIs return slightly different grid points for the same city (about 3 km apart for Delhi), so I join them on city and timestamp, never on coordinates.

## Setup

I use Git Bash on Windows.

```
python -m venv venv
source venv/Scripts/activate
pip install -r requirements.txt
```

pandas is pinned to 2.2.3 because Windows Application Control blocked the newest version on my laptop. The pipeline itself only needs `requests` and Python's built-in `sqlite3`.

## Files

```
explore_api.py          calls the two APIs once and shows what comes back
look_at_data.py         quick look at the sample data (pandas)
look_at_data_plain.py   the same quick look without pandas
schema.sql              database tables
load_delhi.py           creates the database and loads Delhi (first    version)
pipeline.py             loads all 8 cities(python pipeline.py past-days 92)
query.py                run any SQL against the database
DECISIONS.md            why I made each choice
```

## Progress

- [x] explored the API
- [x] database design and loading
- [x] all 8 cities, safe to re-run, with retries and logging
- [ ] data quality checks
- [ ] SQL analysis and dashboard
- [ ] small API and Docker
