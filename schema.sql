-- Day 2: the database design.
-- "raw_" tables keep the data exactly as the API gave it. Cleaning comes later.

-- One row per city. The coordinates are the ones I ask the API for.
CREATE TABLE IF NOT EXISTS dim_city (
    city_id   INTEGER PRIMARY KEY,
    name      TEXT NOT NULL UNIQUE,
    latitude  REAL NOT NULL,
    longitude REAL NOT NULL
);

-- One row per city per hour.
-- PRIMARY KEY (city_id, time) means the same city and hour can only exist
-- once, so loading the same data twice never creates duplicates.
CREATE TABLE IF NOT EXISTS raw_air_quality (
    city_id    INTEGER NOT NULL REFERENCES dim_city (city_id),
    time       TEXT NOT NULL,      -- local time (Asia/Kolkata), e.g. 2026-11-30T15:00
    pm2_5      REAL,
    pm10       REAL,
    us_aqi     INTEGER,
    ozone      REAL,               -- added later: drives Mumbai's afternoon AQI
    fetched_at TEXT NOT NULL,      -- when my script downloaded this row
    PRIMARY KEY (city_id, time)
);

CREATE TABLE IF NOT EXISTS raw_weather (
    city_id              INTEGER NOT NULL REFERENCES dim_city (city_id),
    time                 TEXT NOT NULL,
    temperature_2m       REAL,
    relative_humidity_2m REAL,
    precipitation        REAL,
    wind_speed_10m       REAL,
    fetched_at           TEXT NOT NULL,
    PRIMARY KEY (city_id, time)
);
