# India Air Quality Pipeline

I wanted to answer one simple question: **when and where is it actually unsafe to be outside in Indian cities?**

So I built a small data pipeline. It pulls hourly air quality and weather data for 8 cities, saves it in a SQLite database, cleans it with SQL, and shows the results in a Power BI dashboard.

Cities: Delhi, Mumbai, Bengaluru, Chennai, Kolkata, Hyderabad, Pune, Ahmedabad.

![Dashboard](dashboard.png)

## How it works

```
Open-Meteo API -> pipeline.py -> SQLite (raw tables) -> clean.sql -> hourly table -> hourly.csv -> Power BI
```

`pipeline.py` calls the air quality and weather APIs for each city and saves the data into two raw tables, exactly as it comes in. Then it runs `clean.sql`, which joins the two into one clean table called `hourly`, with extra columns like hour, month and an "unhealthy" flag. Finally it saves that table as `hourly.csv`, because Power BI can't read SQLite directly.

You can run it as many times as you want. It never creates duplicate rows.

## About the data

The air quality numbers come from a global model (CAMS) through Open-Meteo. They are estimates, not readings from real sensors, and the model is not very detailed outside Europe. So I only talk about city-level patterns, not specific streets or areas.

The numbers below come from 3 Sep to 4 Dec 2026 (about 2,200 hours per city), so they cover autumn and the start of winter, not a full year. The database keeps growing every time I run the pipeline, so newer runs may give slightly different numbers.

Air quality and weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0).

## What I found

**Where:** share of hours where the US AQI was above 150 ("Unhealthy" or worse)

| City | Unhealthy hours |
|---|---|
| Delhi | 78% |
| Kolkata | 54% |
| Mumbai | 53% |
| Chennai | 8% |
| Pune | 8% |
| Ahmedabad | 7% |
| Bengaluru | 2% |
| Hyderabad | 2% |

Delhi is bad most of the time. Bengaluru and Hyderabad are clean most of the time.

**When:** this depends on which pollutant you look at, and it surprised me.

- PM2.5 (tiny particles) is worst at night. In Delhi it averages 107 µg/m³ at 22:00-23:00 and drops to 55 at 14:00-15:00.
- Ozone is the opposite. Sunlight creates it, so it peaks around midday (Delhi average 186 µg/m³ at 13:00).
- Put together, the overall AQI is worst in the late afternoon and evening (16:00-19:00) in Delhi, Mumbai and Kolkata.

**Mumbai's problem is mostly ozone, not particles.** If I had only looked at PM2.5, Mumbai would have looked almost clean.

**Small samples lie.** With 3 days, 8 days and 92 days of data, I got three different answers for Delhi's worst PM2.5 hour.

## Problems I ran into

**A quarter of the weather was missing.** The weather API returned empty values for everything before 27 Sep (583 of about 2,200 hours, the same in every city). I only noticed because a query showed `None` for temperature. I fixed it by adding a `--history` option that gets old weather from Open-Meteo's historical API instead.

**`us_aqi` didn't match PM2.5.** Hour by hour, they had almost no relation. It turns out the API calculates AQI from a 24-hour average of PM2.5, not the hourly value, so it moves very slowly. I confirmed this in the Open-Meteo docs.

**Mumbai's AQI was stuck at exactly 300 for 34 hours.** This made no sense because its PM2.5 was low. I asked the API for each pollutant's AQI separately and found ozone was causing it. So I added ozone to the pipeline and reloaded everything.

## The API

I also made a small API with FastAPI. It reads from my local database, not from Open-Meteo, so it's fast, works offline and never uses up the free API's limits.

```
python -m uvicorn api:app --reload
```

Then open http://127.0.0.1:8000/docs to try it in the browser.

| Address | What it gives you |
|---|---|
| `/cities` | all 8 cities, worst first |
| `/cities/Delhi` | summary for one city |
| `/cities/Delhi/hours` | how bad each hour of the day is |
| `/cities/Delhi/worst-hours?limit=5` | the worst hours on record |

## Run it yourself

I use Git Bash on Windows.

```
python -m venv venv
source venv/Scripts/activate
python -m pip install -r requirements.txt

python pipeline.py --past-days 92 --history   # first time: load 92 days
python pipeline.py                            # after that: just the last 3 days
python query.py "SELECT * FROM hourly LIMIT 5"
```

After running the pipeline, open the dashboard and click **Refresh** in Power BI to load the new data.

pandas is pinned to 2.2.3 because Windows blocked the newest version on my laptop. The pipeline itself only needs `requests` and Python's built-in `sqlite3`. Windows also blocks `pip.exe` on my laptop, so I use `python -m pip` instead.

## Files

```
pipeline.py                  downloads, loads and cleans everything
schema.sql                   the raw database tables
clean.sql                    builds the clean "hourly" table
query.py                     run any SQL from the terminal
api.py                       small read-only API (FastAPI)
air_quality_dashboard.pbix   Power BI dashboard (reads hourly.csv)
dashboard.png                screenshot of the dashboard
notes_sql.md                 my SQL practice and answers
DECISIONS.md                 why I did things the way I did
explore_api.py               my first look at the API
look_at_data.py              quick look at sample data (pandas)
look_at_data_plain.py        same, without pandas
load_delhi.py                my first loader, Delhi only
```

## Progress

- [x] explore the API
- [x] database design and loading
- [x] all 8 cities, safe to re-run, with retries and logging
- [x] data quality checks
- [x] clean table and first analysis
- [x] Power BI dashboard
- [x] small API (FastAPI)
- [ ] Docker
- [ ] run the pipeline automatically every day
