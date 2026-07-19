import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"

hourly = pd.read_csv(DATA_DIR / "weather_hourly.csv")

hourly["time"] = pd.to_datetime(hourly["time"])

hourly["date"] = hourly["time"].dt.date

# date first 

hourly = hourly[['date', 'time', 'temperature_2m', 'wind_speed_10m', 'wind_speed_100m',
       'surface_pressure', 'relative_humidity_2m', 'precipitation',
       'wind_gusts_10m', 'cloud_cover']]

# create daily weather data by aggregating hourly data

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

daily_weather.columns = [
    'date',
    'temperature_mean',
    'wind_speed_10m_mean',
    'wind_speed_100m_mean',
    'pressure_mean',
    'pressure_min',
    'pressure_max',
    'humidity_mean',
    'precipitation_sum',
    'wind_gust_max',
    'cloud_cover_mean'
]

daily_weather['pressure_change_24h'] = (
    daily_weather['pressure_mean'] - 
    daily_weather['pressure_mean'].shift(1)
)

daily_weather['pressure_change_48h'] = (
    daily_weather['pressure_mean'] - 
    daily_weather['pressure_mean'].shift(2)
)

daily_weather["pressure_drop"] = (
    daily_weather["pressure_change_24h"] < -8
).astype(int)



daily_weather = daily_weather.round(1)
daily_weather.to_csv(
    DATA_DIR / "weather_daily.csv", index=False)


print(hourly.head())
print(daily_weather.head())

print("Weather prepared")