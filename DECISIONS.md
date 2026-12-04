# Decisions

Why I made each choice. I add to this as I go.

## Data

- **Source: Open-Meteo.** Free for non-commercial use, no API key, and it has both air quality and weather. Limits: under 10,000 calls a day; I use 16 per run. Data is CC BY 4.0, so I credit Open-Meteo.
- **Air quality values are model estimates (CAMS), not sensor readings.** The resolution is coarse outside Europe, so I only make city-level claims.
- **Cities: 8 large Indian cities.** Enough to compare, small enough to explain.
- **Time zone:** I ask for `Asia/Kolkata`, so timestamps are Indian local time. The strings have no offset in them, so I store them as text in that zone.
- **Join key:** the two APIs return slightly different grid points for the same city (about 3 km apart for Delhi), so I join on city and timestamp, never on coordinates.
- **`us_aqi` is a 24-hour average, confirmed.** Open-Meteo's docs say `us_aqi` is the highest of six pollutant sub-indices, and PM2.5 and PM10 use a rolling 24-hour average. That's why it barely moves hour to hour. I use `pm2_5` for hour-of-day questions.
- **Forecast hours:** the API also returns hours that haven't happened yet. I drop hours later than the current hour before loading.
- **Weather gap and how I fixed it:** the normal weather API returned empty rows for hours older than about 68 days (3 Sep 00:00 to 27 Sep 06:00, 583 hours, the same for all 8 cities). I found it with a NULL check. Fix: `--history` gets weather from Open-Meteo's Historical Forecast API, which uses the same models and keeps older hours. Normal daily runs still use the regular API. After the fix: 0 missing hours.

## Database

- **SQLite.** One file, no server. Postgres would be the upgrade if several people needed to use it.
- **Primary key `(city_id, time)` on both raw tables.** One reading per city per hour. Loading uses `INSERT OR REPLACE`, so re-running gives the same table with no duplicates. I tested this by running twice and checking that the counts stayed the same.
- **`raw_` tables store the data exactly as received.** Cleaning builds separate tables later, so I can always go back to the original.

## Pipeline (`pipeline.py`)

- **Retries:** each API call gets 3 tries, waiting 2 s and then 4 s. A free API can be briefly slow or down.
- **1 s pause between calls,** to be polite to a free service.
- **One city failing doesn't stop the rest.** Each city runs inside its own `try/except`. The failure is logged, and the script exits with code 1 so I notice.
- **Fetch both APIs first, then write both tables in one transaction.** So a city never ends up with air quality but no weather. Either both are saved or neither is.
- **Logging to `pipeline.log`** (ignored by git), so I can see what happened in past runs.
- **India time fixed at UTC+5:30 in the code,** so "the current hour" is right even if the laptop's clock is set to another zone.

## Tools

- **pandas pinned to 2.2.3.** Windows Application Control blocked pandas 3.1.2 on my laptop. The pipeline itself only needs `requests` and `sqlite3`.

## Open questions

- Do values for past hours get revised later? (I could compare the same hour from two runs a few days apart.)
- The historical weather is archived forecasts, not measurements. Fine for this project, but worth saying.