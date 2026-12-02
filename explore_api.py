"""
Day 1: look at what the Open-Meteo APIs actually return.

Run:   python explore_api.py
Needs: pip install requests

Prints the structure of the answer and saves the raw JSON, so you can open
sample_air_quality.json and sample_weather.json in VS Code and read them.
"""
import json

import requests

AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

# Delhi
LATITUDE = 28.6139
LONGITUDE = 77.2090


def call_api(url, params):
    """Call an API and return the answer as a Python dictionary."""
    response = requests.get(url, params=params, timeout=30)
    print(f"  status code: {response.status_code}")
    response.raise_for_status()  # stops with an error if the call failed
    return response.json()


def describe(name, data, variables):
    """Print the shape of the answer."""
    print(f"\n=== {name} ===")
    print("top-level keys:", list(data.keys()))
    print("units:", data["hourly_units"])
    times = data["hourly"]["time"]
    print("number of hours:", len(times))
    print("first timestamp:", times[0], "| last timestamp:", times[-1])
    for v in variables:
        values = data["hourly"][v]
        missing = sum(1 for x in values if x is None)
        print(f"  {v}: first 3 values {values[:3]}, missing values: {missing}")


# 1. Air quality (modelled estimates, see README of your project for the caveat)
print("Calling the air quality API...")
air_vars = ["pm2_5", "pm10", "us_aqi"]
air = call_api(AIR_QUALITY_URL, {
    "latitude": LATITUDE,
    "longitude": LONGITUDE,
    "hourly": ",".join(air_vars),
    "past_days": 2,
    "forecast_days": 1,
    "timezone": "Asia/Kolkata",
})
describe("Air quality", air, air_vars)
with open("sample_air_quality.json", "w") as f:
    json.dump(air, f, indent=2)

# 2. Weather
print("\nCalling the weather API...")
weather_vars = ["temperature_2m", "relative_humidity_2m", "precipitation",
                "wind_speed_10m"]
weather = call_api(WEATHER_URL, {
    "latitude": LATITUDE,
    "longitude": LONGITUDE,
    "hourly": ",".join(weather_vars),
    "past_days": 2,
    "forecast_days": 1,
    "timezone": "Asia/Kolkata",
})
describe("Weather", weather, weather_vars)
with open("sample_weather.json", "w") as f:
    json.dump(weather, f, indent=2)

print("\nSaved sample_air_quality.json and sample_weather.json")
