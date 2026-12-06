"""Download historical hourly and daily weather for Dole (France) from Open-Meteo.

Output:
    data/weather_hourly.csv  - hourly observations
    data/weather_daily_api.csv - daily values provided directly by the API
                                 (sunshine duration, shortwave radiation)
"""

from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

LATITUDE = 47.08
LONGITUDE = 5.47
TIMEZONE = "Europe/Berlin"
START_DATE = "2024-12-01"

# The Open-Meteo archive (ERA5) lags real time by ~5 days; asking for more
# recent dates returns empty values, so stop a week before today.
ARCHIVE_LAG_DAYS = 7

HOURLY_VARIABLES = [
    "temperature_2m",
    "wind_speed_10m",
    "wind_speed_100m",
    "surface_pressure",
    "relative_humidity_2m",
    "precipitation",
    "wind_gusts_10m",
    "cloud_cover",
]
DAILY_VARIABLES = ["sunshine_duration", "shortwave_radiation_sum"]

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

# Pin the reanalysis model. The API default ("best_match") blends several
# models and is re-tuned over time, so the same request could return different
# numbers later. ERA5 is a fixed reanalysis, which keeps results reproducible.
WEATHER_MODEL = "era5"


def download(start_date: str = START_DATE, end_date: str | None = None) -> None:
    if end_date is None:
        end_date = (date.today() - timedelta(days=ARCHIVE_LAG_DAYS)).isoformat()

    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "start_date": start_date,
        "end_date": end_date,
        "hourly": ",".join(HOURLY_VARIABLES),
        "daily": ",".join(DAILY_VARIABLES),
        "timezone": TIMEZONE,
        "models": WEATHER_MODEL,
    }

    response = requests.get(ARCHIVE_URL, params=params, timeout=60)
    response.raise_for_status()
    data = response.json()

    DATA_DIR.mkdir(exist_ok=True)

    hourly = pd.DataFrame(data["hourly"])
    hourly.to_csv(DATA_DIR / "weather_hourly.csv", index=False)

    daily = pd.DataFrame(data["daily"]).rename(columns={"time": "date"})
    daily.to_csv(DATA_DIR / "weather_daily_api.csv", index=False)

    print(
        f"Weather {start_date} .. {end_date}: "
        f"{len(hourly)} hourly rows, {len(daily)} daily rows -> {DATA_DIR}"
    )


if __name__ == "__main__":
    download()
