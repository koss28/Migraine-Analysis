"""Merge the migraine diary with daily weather into one analysis dataset.

Input:  data/Migraines.xlsx (private diary, not in git), data/weather_daily.csv
Output: data/migraine_weather_dataset.csv

Diary conventions
-----------------
* One row per calendar day.
* Since October 2025 days without a migraine are left blank instead of being
  marked with 0, so a blank "migraine" cell means "no migraine".
* Time-of-day and severity flags are only filled on migraine days; blanks
  there also mean 0. A day can have more than one time-of-day flag
  (long attack or two attacks), but exactly one severity.
* The weekend columns of the diary are incomplete, so the weekend flag is
  derived from the date.
"""

from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

DIARY_COLUMNS = {
    "Date": "date",
    "с ночи": "night",
    "утр": "morning",
    "веч": "evening",
    "мигрень": "migraine",
    "normal": "mild",
    "moyenne": "moderate",
    "FORT": "severe",
}

TIME_COLUMNS = ["night", "morning", "evening"]
SEVERITY_COLUMNS = ["mild", "moderate", "severe"]
FLAG_COLUMNS = ["migraine", *TIME_COLUMNS, *SEVERITY_COLUMNS]


def load_diary() -> pd.DataFrame:
    diary = pd.read_excel(DATA_DIR / "Migraines.xlsx")
    diary = diary.rename(columns=DIARY_COLUMNS)[list(DIARY_COLUMNS.values())]
    diary["date"] = pd.to_datetime(diary["date"]).dt.normalize()
    diary[FLAG_COLUMNS] = diary[FLAG_COLUMNS].fillna(0).astype(int)
    return diary


def validate(diary: pd.DataFrame) -> None:
    dates = diary["date"]
    assert dates.is_unique, "duplicate dates in the diary"
    assert (dates.diff().dropna() == pd.Timedelta(days=1)).all(), "gaps in the diary dates"

    migraine_day = diary["migraine"] == 1
    severity_count = diary[SEVERITY_COLUMNS].sum(axis=1)
    assert (severity_count[migraine_day] == 1).all(), "migraine day without exactly one severity"

    flags_on_free_days = diary.loc[~migraine_day, TIME_COLUMNS + SEVERITY_COLUMNS].sum().sum()
    assert flags_on_free_days == 0, "time/severity flags on a day without migraine"

    no_time = (diary.loc[migraine_day, TIME_COLUMNS].sum(axis=1) == 0).sum()
    if no_time:
        print(f"Note: {no_time} migraine day(s) without a time-of-day flag")


def build() -> pd.DataFrame:
    diary = load_diary()
    validate(diary)

    diary["weekday"] = diary["date"].dt.dayofweek  # Monday = 0
    diary["weekend"] = (diary["weekday"] >= 5).astype(int)
    diary["month"] = diary["date"].dt.month
    diary["season"] = diary["month"].map(
        {12: "winter", 1: "winter", 2: "winter",
         3: "spring", 4: "spring", 5: "spring",
         6: "summer", 7: "summer", 8: "summer",
         9: "autumn", 10: "autumn", 11: "autumn"}
    )

    weather = pd.read_csv(DATA_DIR / "weather_daily.csv", parse_dates=["date"])
    df = diary.merge(weather, on="date", how="left")

    missing_weather = df["temperature_mean"].isna().sum()
    if missing_weather:
        print(f"Note: {missing_weather} diary day(s) without weather data")

    df.to_csv(DATA_DIR / "migraine_weather_dataset.csv", index=False)

    print(
        f"Dataset: {len(df)} days "
        f"({df['date'].min():%Y-%m-%d} .. {df['date'].max():%Y-%m-%d}), "
        f"{df['migraine'].sum()} migraine days"
    )
    return df


if __name__ == "__main__":
    build()
