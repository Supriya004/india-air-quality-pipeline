"""Same quick look as look_at_data.py, but with plain Python (no pandas)."""
import json
from statistics import mean

with open("sample_air_quality.json") as f:
    aq = json.load(f)
h = aq["hourly"]

# zip() turns the parallel lists into rows: (time, pm2_5, pm10, us_aqi)
rows = list(zip(h["time"], h["pm2_5"], h["pm10"], h["us_aqi"]))
print("number of rows:", len(rows))
print("first row:", rows[0])

pm = h["pm2_5"]
print("pm2_5 min", min(pm), "| max", max(pm), "| mean", round(mean(pm), 1))

# group by hour of day: "2026-11-29T15:00" -> characters 11 and 12 are the hour
by_hour = {}
for t, v in zip(h["time"], pm):
    by_hour.setdefault(int(t[11:13]), []).append(v)

print("\nhour  mean pm2_5")
for hour in sorted(by_hour):
    print(f"{hour:>4}  {mean(by_hour[hour]):6.1f}")

best = min(by_hour, key=lambda k: mean(by_hour[k]))
worst = max(by_hour, key=lambda k: mean(by_hour[k]))
print("\nlowest hour:", best, "| highest hour:", worst)
