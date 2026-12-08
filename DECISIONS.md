# Decisions

Why I did things the way I did. I keep adding to this as I go.

## The data

**Why Open-Meteo:** it's free for personal projects, doesn't need an API key, and has both air quality and weather. The limit is 10,000 calls a day and one full run of my pipeline uses 16, so I'm nowhere near it. The data is CC BY 4.0, so I credit Open-Meteo in the README and on the dashboard.

**The numbers are estimates, not sensor readings.** They come from a model called CAMS, which isn't very detailed outside Europe. That's why I only make city-level claims.

**Why 8 cities:** enough to compare, small enough that I can explain every result.

**Time zone:** I ask the API for `Asia/Kolkata`, so all times are Indian time. The timestamps don't include an offset, so I store them as plain text like `2026-11-30T15:00`.

**Joining air quality and weather:** the two APIs use slightly different grid points for the same city (about 3 km apart for Delhi). So I join them on city and time, never on latitude and longitude.

**`us_aqi` moves slowly, and that's expected.** At first it looked broken because it had nothing to do with hourly PM2.5. Then I found in the Open-Meteo docs that AQI is the highest of six pollutant scores, and that PM2.5 and PM10 use a 24-hour rolling average. My own test on the data matched this. So for "which hour is worst" questions, I use `pm2_5` and `ozone` directly.

**I added ozone later.** Mumbai's AQI sat at exactly 300 for 34 hours, even though its PM2.5 was low. I asked the API for each pollutant's AQI separately, and ozone matched the AQI hour by hour. Ozone builds up in sunlight, so it peaks in the afternoon. Without it, Mumbai would have looked almost clean. It also looks like the ozone score stops at 300. I think that's because the US 8-hour ozone scale ends there, but I haven't confirmed it.

**I drop future hours.** The API also sends forecast hours that haven't happened yet. I throw away anything later than the current hour.

**The weather gap.** The normal weather API gave me empty rows for everything older than about 68 days (3 Sep to 27 Sep, 583 hours, same in every city). I found it with a NULL check. To fix it, I added `--history`, which gets weather from Open-Meteo's Historical Forecast API. It uses the same models, it just keeps older data. Normal daily runs still use the regular API. One thing to be honest about: those historical values are archived forecasts, not measurements.

## The database

**SQLite:** one file, no server, nothing to set up. If several people needed to use it at once, I'd move to Postgres.

**Primary key on (city_id, time):** there can only be one row per city per hour. I load with `INSERT OR REPLACE`, so running the pipeline twice gives the same table. I tested this by running it twice and checking the row counts didn't change.

**Raw tables stay untouched.** `raw_air_quality` and `raw_weather` keep the data exactly as the API sent it. All the cleaning happens in `clean.sql`, which builds a separate `hourly` table. If I make a mistake in cleaning, I can just rebuild it.

**The `hourly` table is rebuilt every run.** It's deleted and created again from the raw tables each time. That way it can never get out of sync with them.

**Adding a column later:** `schema.sql` only creates tables that don't exist yet, so it can't change my existing database. For ozone I ran `ALTER TABLE raw_air_quality ADD COLUMN ozone REAL` once, then reloaded 92 days.

## The pipeline

**Retries:** every API call gets 3 tries, waiting 2 seconds and then 4 seconds in between. Free APIs are sometimes slow or briefly down.

**1 second pause between calls,** so I'm not hammering a free service.

**One city failing doesn't stop the rest.** Each city runs inside its own try/except. If one fails, it gets logged and the script moves on. At the end it exits with an error code so I notice.

**Both APIs first, then save.** For each city I download air quality and weather first, then save both in one transaction. So a city can never end up with air quality but no weather. Either both are saved or neither is.

**Logging:** everything goes to `pipeline.log` as well as the screen, so I can check what happened in older runs. The log isn't committed to git.

**India time is fixed in the code (UTC+5:30),** so "the current hour" is right even if my laptop's clock is set to another time zone.

**CSV for Power BI:** Power BI can't open SQLite without installing an extra driver, and Windows already blocked one package on my laptop. Saving the clean table as `hourly.csv` was the simplest option.

## The dashboard

**"Unhealthy" means US AQI above 150.** That's where the US EPA scale goes from "Unhealthy for sensitive groups" to "Unhealthy" for everyone.

**The city bar chart ignores the city picker.** Its whole point is to compare cities, so it always shows all 8. Everything else filters to the picked city.

## The API

**It reads my database, not the live API.** That way it's fast, it keeps working if Open-Meteo is down, and lots of requests don't turn into lots of Open-Meteo calls. The pipeline collects the data and the API only serves it.

**Read-only connection.** The API opens the database with `mode=ro`, so it can never change or delete anything, even by mistake.

**City names aren't case-sensitive.** `delhi`, `Delhi` and `DELHI` all work. An unknown city gives a proper 404 error instead of an empty answer.

**Docker is for later.** Docker isn't installed on my laptop yet, so I haven't packaged the API in a container.

## Tools

**pandas is pinned to 2.2.3.** Windows Application Control blocked pandas 3.1.2 on my laptop. The pipeline doesn't actually need pandas, only `requests` and `sqlite3`.

**`python -m pip` instead of `pip`.** Windows blocked `pip.exe` on my laptop because it couldn't confirm who published it. Running pip through Python (`python -m pip install ...`) works fine. Same for uvicorn: I start it with `python -m uvicorn`.

## Still open

- Do values for past hours change later? I could check by comparing the same hour from two runs a few days apart.
