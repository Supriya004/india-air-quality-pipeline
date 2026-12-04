# SQL notes

Data: hourly air quality and weather for 8 Indian cities from Open-Meteo.
Exercise 1 used the first Delhi load (25 Nov – 2 Dec, about 8 days).
Exercises 2–4 use the full backfill (3 Sep – 4 Dec 2026, 2,220 hours per city).

## Exercise 1
**Which hour has the highest average us_aqi? Compare it with the hour that has the highest pm2_5.**

```sql
SELECT
    substr(time, 12, 2) AS hour,
    ROUND(AVG(us_aqi), 2) AS avg_aqi,
    ROUND(AVG(pm2_5), 2) AS avg_pm25
FROM raw_air_quality
GROUP BY hour
ORDER BY avg_aqi DESC;
```

**Answer (Delhi, 8 days):**
- Highest average US AQI: 225.29 at 23:00.
- Highest average PM2.5: 201.75 at 08:00.
- They peak at different hours. us_aqi seems to follow a 24-hour average, not the hourly value, so I use pm2_5 for hour-of-day questions.

## Exercise 2
**How many hours had pm2_5 above 150? Above 250? (as a % of all hours, per city)**

```sql
SELECT
    c.name,
    COUNT(*) AS hours,
    SUM(CASE WHEN a.pm2_5 > 150 THEN 1 ELSE 0 END) AS above_150,
    ROUND(100.0 * SUM(CASE WHEN a.pm2_5 > 150 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_above_150,
    SUM(CASE WHEN a.pm2_5 > 250 THEN 1 ELSE 0 END) AS above_250,
    ROUND(100.0 * SUM(CASE WHEN a.pm2_5 > 250 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_above_250
FROM raw_air_quality a
JOIN dim_city c USING (city_id)
GROUP BY c.name
ORDER BY pct_above_150 DESC;
```

**Answer (92 days):**

| City | Hours | > 150 | % > 150 | > 250 | % > 250 |
|---|---|---|---|---|---|
| Delhi | 2220 | 259 | 11.7 | 9 | 0.4 |
| Kolkata | 2220 | 110 | 5.0 | 8 | 0.4 |
| Mumbai | 2220 | 5 | 0.2 | 0 | 0.0 |
| Ahmedabad, Bengaluru, Chennai, Hyderabad, Pune | 2220 | 0 | 0.0 | 0 | 0.0 |

- Delhi is worst: about 1 hour in 9 is above 150.
- Kolkata is above 150 less often than Delhi, but has almost as many extreme hours above 250 (8 vs 9).
- 150 is a high bar. India's daily PM2.5 standard is 60, so "0 hours above 150" does not mean clean air. To do: rerun with > 60, and split by month.

## Exercise 3
**What was the maximum wind_speed_10m in Delhi, and what was pm2_5 at that hour?**

```sql
SELECT a.time, w.wind_speed_10m, a.pm2_5
FROM raw_air_quality a
JOIN raw_weather w ON a.city_id = w.city_id AND a.time = w.time
WHERE a.city_id = 1
  AND w.wind_speed_10m = (SELECT MAX(wind_speed_10m) FROM raw_weather WHERE city_id = 1);
```

**Answer:** 18.9 km/h at 2026-09-27 16:00, PM2.5 17.1 (very low).
- Strong wind, clean air: fits the idea that wind spreads pollution. One hour is not proof, so I'll test windy vs calm hours later.
- Caveat: weather is missing before 27 Sep 07:00 (see below), so this is really the max since 27 Sep.

## Exercise 4
**What was Delhi's temperature at the hour of the lowest PM2.5?**

```sql
SELECT a.time, a.pm2_5, w.temperature_2m
FROM raw_air_quality a
JOIN raw_weather w ON a.city_id = w.city_id AND a.time = w.time
JOIN dim_city c ON a.city_id = c.city_id
WHERE c.name = 'Delhi'
  AND a.pm2_5 = (SELECT MIN(pm2_5) FROM raw_air_quality WHERE city_id = 1);
```

**Answer:** 2026-09-03 05:00, PM2.5 12.0, temperature **missing (NULL)**. It falls inside the weather gap.

## Data problem found: weather gap
- Every weather column is NULL from 2026-09-03 00:00 to 2026-09-27 06:00.
- That's 583 hours, the same for all 8 cities. So it's the API, not my pipeline.
- Weather covers 1,637 of 2,220 hours (about 74%). Air quality has no missing values.
- Decide on Day 4: start the analysis at 27 Sep, or fill the gap from Open-Meteo's historical API.

## What I learned
- **Ties:** `ORDER BY ... LIMIT 1` shows only one row and hides ties. `WHERE value = (SELECT MAX(...))` shows every tied row.
- **Percentages:** counts mean more as a % of total hours. Use `100.0`, not