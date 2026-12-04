-- Builds the clean table "hourly" from the raw_ tables.
-- One row per city per hour: air quality + weather together, plus handy columns.
-- pipeline.py runs this after every load, so "hourly" is always up to date.
-- The raw_ tables are never changed; this table is thrown away and rebuilt.

DROP TABLE IF EXISTS hourly;

CREATE TABLE hourly (
    city_id              INTEGER NOT NULL,
    city                 TEXT    NOT NULL,
    time                 TEXT    NOT NULL,   -- India local time, e.g. 2026-11-30T15:00
    date                 TEXT    NOT NULL,   -- 2026-11-30
    month                TEXT    NOT NULL,   -- 2026-11
    hour                 INTEGER NOT NULL,   -- 0 to 23
    pm2_5                REAL,               -- µg/m³, hourly
    pm10                 REAL,               -- µg/m³, hourly
    ozone                REAL,               -- µg/m³, hourly
    us_aqi               INTEGER,            -- US AQI (PM uses a 24-hour average)
    aqi_category         TEXT,               -- US EPA name for the us_aqi band
    is_unhealthy         INTEGER,            -- 1 if us_aqi > 150 ("Unhealthy" or worse)
    pm25_above_60        INTEGER,            -- 1 if this hour's PM2.5 > 60 (India's daily limit)
    temperature_2m       REAL,               -- °C
    relative_humidity_2m REAL,               -- %
    precipitation        REAL,               -- mm
    wind_speed_10m       REAL,               -- km/h
    PRIMARY KEY (city_id, time)
);

INSERT INTO hourly
SELECT
    a.city_id,
    c.name,
    a.time,
    substr(a.time, 1, 10),
    substr(a.time, 1, 7),
    CAST(substr(a.time, 12, 2) AS INTEGER),
    a.pm2_5,
    a.pm10,
    a.ozone,
    a.us_aqi,
    CASE
        WHEN a.us_aqi IS NULL THEN NULL
        WHEN a.us_aqi <= 50  THEN 'Good'
        WHEN a.us_aqi <= 100 THEN 'Moderate'
        WHEN a.us_aqi <= 150 THEN 'Unhealthy for sensitive groups'
        WHEN a.us_aqi <= 200 THEN 'Unhealthy'
        WHEN a.us_aqi <= 300 THEN 'Very unhealthy'
        ELSE 'Hazardous'
    END,
    CASE WHEN a.us_aqi > 150 THEN 1 ELSE 0 END,
    CASE WHEN a.pm2_5 > 60 THEN 1 ELSE 0 END,
    w.temperature_2m,
    w.relative_humidity_2m,
    w.precipitation,
    w.wind_speed_10m
FROM raw_air_quality a
JOIN raw_weather w ON a.city_id = w.city_id AND a.time = w.time   -- never on coordinates
JOIN dim_city c    ON a.city_id = c.city_id;
