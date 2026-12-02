import json
import pandas as pd

aq = json.load(open("sample_air_quality.json"))
wx = json.load(open("sample_weather.json"))

# the 'hourly' dictionary of lists becomes a table: one row per hour
a = pd.DataFrame(aq["hourly"])
b = pd.DataFrame(wx["hourly"])
df = a.merge(b, on="time")            # join on the timestamp
df["time"] = pd.to_datetime(df["time"])
df["hour"] = df["time"].dt.hour

print(df.head())
print(df[["pm2_5", "pm10", "us_aqi"]].describe().round(1))
print(df.groupby("hour")["pm2_5"].mean().round(1))
print(df[["pm2_5", "us_aqi", "temperature_2m", "wind_speed_10m"]].corr().round(2))