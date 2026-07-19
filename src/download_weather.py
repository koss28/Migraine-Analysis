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

hourly = pd.DataFrame(data["hourly"])

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(exist_ok=True)

hourly.to_csv(
    DATA_DIR / "weather_hourly.csv",
    index=False
)

print(BASE_DIR)
print(DATA_DIR)

print("Weather data downloaded and saved to weather_hourly.csv")