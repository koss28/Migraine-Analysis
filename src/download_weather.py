from datetime import date
import requests
import pandas as pd
from pathlib import Path

latitude = 47.08
longitude = 5.47

start_date = "2024-12-01"
end_date = date.today().strftime("%Y-%m-%d")

url = (
    "https://archive-api.open-meteo.com/v1/archive?"
    f"latitude={latitude}"
    f"&longitude={longitude}"
    f"&start_date={start_date}"
    f"&end_date={end_date}"
    "&daily=shortwave_radiation_sum"
    "&hourly=temperature_2m,wind_speed_10m,wind_speed_100m,"
    "surface_pressure,relative_humidity_2m,precipitation,"
    "wind_gusts_10m,cloud_cover"
    "&timezone=Europe%2FBerlin"
)

response = requests.get(url)

data = response.json()

print(data.keys())

hourly = pd.DataFrame(data["hourly"])

hourly["time"] = pd.to_datetime(hourly["time"])

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(exist_ok=True)

hourly.to_csv(
    DATA_DIR / "weather_hourly.csv",
    index=False
)

hourly["date"] = hourly["time"].dt.date


hourly = hourly[['date', 'time', 'temperature_2m', 'wind_speed_10m', 'wind_speed_100m',
       'surface_pressure', 'relative_humidity_2m', 'precipitation',
       'wind_gusts_10m', 'cloud_cover']]

daily_weather = hourly.groupby('date').agg({
    'temperature_2m': 'mean',
    'wind_speed_10m': 'mean',
    'wind_speed_100m': 'mean',
    'surface_pressure': [
        'mean',
        'min',
        'max' ], 
    'relative_humidity_2m': 'mean',
    'precipitation': 'sum',
    'wind_gusts_10m': 'max',
    'cloud_cover': 'mean'
}).reset_index()

daily_weather['pressure_change_24h'] = (
    daily_weather['surface_pressure']['mean'] - 
    daily_weather['surface_pressure']['mean'].shift(1)
)

daily_weather['pressure_change_48h'] = (
    daily_weather['surface_pressure']['mean'] - 
    daily_weather['surface_pressure']['mean'].shift(2)
)

daily_weather["pressure_drop"] = (
    daily_weather["pressure_change_24h"] < -8
).astype(int)

daily_weather = daily_weather.round(1)
daily_weather.to_csv(
    DATA_DIR / "weather_daily.csv", index=False)


print(hourly.head())
print(daily_weather.head())

