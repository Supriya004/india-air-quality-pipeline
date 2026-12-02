# Decisions

Why I made each choice. I add to this as I go.

## Data

- **Source: Open-Meteo.** Free, no API key, and it has both air quality and weather.
- **Air quality values are model estimates (CAMS), not sensor readings.** The resolution is coarse outside Europe, so I only make city-level claims.
- **Cities: 8 large Indian cities.** Enough to compare, small enough to explain.
- **Time zone:** I ask for `Asia/Kolkata`, so timestamps are Indian local time. The timestamp strings have no offset in them, so I store them as text in that zone.
- **Join key:** the two APIs return slightly different grid points for the same city (about 3 km apart for Delhi), so I join air quality and weather on city and timestamp, never on coordinates.
- **`us_aqi` looks smoothed or driven by another pollutant:** in my sample it stayed between 226 and 251 while `pm2_5` ranged from 64 to 228 (correlation close to 0). I use `pm2_5` for hour-of-day analysis.
- **Forecast hours:** the API also returns hours that haven't happened yet. I drop hours later than the current hour before loading.

## Database

- **SQLite.** One file, no server. Postgres would be the upgrade if several people needed to use it.
- **Primary key `(city_id, time)` on both raw tables.** There is one reading per city per hour. Loading uses `INSERT OR REPLACE`, so the loader is idempotent: running it twice gives the same table, with no duplicates.
- **`raw_` tables store the data exactly as received.** Cleaning builds separate tables later, so I can always go back to the original.

## Tools

- **pandas pinned to 2.2.3.** Windows Application Control blocked the compiled files of pandas 3.1.2 on my laptop. The pipeline only needs `requests` and `sqlite3`.

## Open questions

- How does Open-Meteo calculate `us_aqi`? (Check the docs before using it for anything.)
- How far back does the air quality history go, and can I backfill more than 92 days?
- Do values for past hours get revised later?
