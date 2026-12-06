"""Aggregate hourly weather into one row per day.

Input:  data/weather_hourly.csv, data/weather_daily_api.csv (optional)
Output: data/weather_daily.csv
"""

from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

# A day of daily-mean pressure falling by more than this is flagged
# as a "strong pressure drop" (same threshold as in the analysis notebook).
PRESSURE_DROP_HPA = 5


def prepare() -> pd.DataFrame:
    hourly = pd.read_csv(DATA_DIR / "weather_hourly.csv", parse_dates=["time"])
    hourly["date"] = hourly["time"].dt.normalize()

    # Drop days that are incomplete (e.g. the most recent days of the archive).
    hours_per_day = hourly.dropna(subset=["temperature_2m"]).groupby("date").size()
    complete_days = hours_per_day[hours_per_day == 24].index
    hourly = hourly[hourly["date"].isin(complete_days)]

    daily = hourly.groupby("date").agg(
        temperature_mean=("temperature_2m", "mean"),
        temperature_min=("temperature_2m", "min"),
        temperature_max=("temperature_2m", "max"),
        wind_speed_10m_mean=("wind_speed_10m", "mean"),
        wind_speed_100m_mean=("wind_speed_100m", "mean"),
        pressure_mean=("surface_pressure", "mean"),
        pressure_min=("surface_pressure", "min"),
        pressure_max=("surface_pressure", "max"),
        humidity_mean=("relative_humidity_2m", "mean"),
        precipitation_sum=("precipitation", "sum"),
        wind_gust_max=("wind_gusts_10m", "max"),
        cloud_cover_mean=("cloud_cover", "mean"),
    )

    # Make sure the calendar has no holes before computing day-to-day differences.
    daily = daily.asfreq("D")

    # Change of the *daily mean* pressure versus the previous day(s).
    daily["pressure_change_24h"] = daily["pressure_mean"].diff(1)
    daily["pressure_change_48h"] = daily["pressure_mean"].diff(2)
    daily["temperature_change_24h"] = daily["temperature_mean"].diff(1)
    daily["pressure_drop"] = (daily["pressure_change_24h"] < -PRESSURE_DROP_HPA).astype(int)

    daily = daily.reset_index()

    api_daily_path = DATA_DIR / "weather_daily_api.csv"
    if api_daily_path.exists():
        api_daily = pd.read_csv(api_daily_path, parse_dates=["date"])
        if "sunshine_duration" in api_daily:
            # seconds -> hours
            api_daily["sunshine_hours"] = api_daily.pop("sunshine_duration") / 3600
        daily = daily.merge(api_daily, on="date", how="left")

    numeric = daily.select_dtypes("number").columns
    daily[numeric] = daily[numeric].round(1)
    daily.to_csv(DATA_DIR / "weather_daily.csv", index=False)

    print(
        f"Daily weather: {len(daily)} days "
        f"({daily['date'].min():%Y-%m-%d} .. {daily['date'].max():%Y-%m-%d})"
    )
    return daily


if __name__ == "__main__":
    prepare()
