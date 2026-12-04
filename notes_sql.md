**Exercise 1**
**Which hour has the highest average us_aqi? Compare it with the hour that has the highest pm2_5.**
**SQL QUERY:**

SELECT
    substr(time, 12, 2) AS hour,
    ROUND(AVG(us_aqi), 2) AS avg_aqi,
    ROUND(AVG(pm2_5), 2) AS avg_pm25
FROM raw_air_quality
GROUP BY hour
ORDER BY avg_aqi DESC;

**Answer:**
- Highest average US AQI: 225.29 at 23:00 (11 PM).
- Highest average PM2.5: 201.75 at 08:00 (8 AM).
- Both pollutants peak at different hours.

**Exercise 2**
**How many hours had pm2_5 above 150? Above 250?**
**SQL QUERY**

SELECT
    SUM(CASE WHEN pm2_5 > 150 THEN 1 ELSE 0 END) AS above_150,
    SUM(CASE WHEN pm2_5 > 250 THEN 1 ELSE 0 END) AS above_250
FROM raw_air_quality;

**Answer:**
- PM2.5 above 150: 108 records.
- PM2.5 above 250: 1 record.

**Exercise 3**
**What was the maximum wind_speed_10m, and what was the pm2_5 value at that hour?**
**SQL QUERY**

SELECT
    a.time,
    w.wind_speed_10m,
    a.pm2_5
FROM raw_air_quality a
JOIN raw_weather w
    ON a.city_id = w.city_id
    AND a.time = w.time
ORDER BY w.wind_speed_10m DESC
LIMIT 1;

**Answer:**
- City: Delhi
- Time: 2026-11-26 08:00
- Maximum wind speed: 6.1
- PM2.5: 157.9

**Exercise 4**
**What was Delhi's temperature at the hour of the lowest PM2.5?**
**SQL QUERY**

SELECT
    a.time,
    a.pm2_5,
    w.temperature_2m
FROM raw_air_quality a
JOIN raw_weather w
    ON a.city_id = w.city_id
    AND a.time = w.time
JOIN dim_city c
    ON a.city_id = c.city_id
WHERE c.name = 'Delhi'
ORDER BY a.pm2_5 ASC
LIMIT 1;

**Answer:**
- City: Delhi
- Time: 2026-11-26 15:00
- Lowest PM2.5: 46.8
- Temperature: 24.2°C