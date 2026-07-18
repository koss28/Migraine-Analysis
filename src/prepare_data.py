import pandas as pd

migraine = pd.read_excel("data/Migraines.xlsx")


migraine = migraine.rename(columns={
    "Date": "date"
})

migraine["date"] = pd.to_datetime(migraine["date"])


weather = pd.read_csv("data/weather_daily.csv")
weather["date"] = pd.to_datetime(weather["date"])\

calendar = pd.DataFrame({
    "date": pd.date_range(
        start=migraine["date"].min(),
        end=migraine["date"].max()
    )
})

df = pd.merge(
    calendar,
    migraine,
    on="date",
    how="left"
)

df = pd.merge(
    df,
    weather,
    on="date",
    how="left"
)

df["record_available"] = df["мигрень"].notna().astype(int)



print(df.shape)

df["year_month"] = df["date"].dt.to_period("M")

print(
    df.groupby("year_month").size()
)

# Проверка отображения недостающих данных 
print(df[
    (df["date"] >= "2025-07-20") &
        (df["date"] <= "2025-09-25")
    ][["date", "мигрень", "record_available"]]
)
weather_columns = [
    "temperature_mean",
    "wind_speed_10m_mean",
    "wind_speed_100m_mean",
    "pressure_mean",
    "pressure_min",
    "pressure_max",
    "humidity_mean",
    "precipitation_sum",
    "wind_gust_max",
    "cloud_cover_mean"
]

df[weather_columns] = df[weather_columns].apply(
    pd.to_numeric,
    errors="coerce"
)

df = df.drop(columns=["year_month"])

df = df.rename(columns={
    "с ночи": "night",
    "утр": "morning",
    "веч": "evening",
    "мигрень": "migraine",
    "moyenne": "medium",
    "FORT": "strong",
    "normal": "normal",
    "cб": "saturday",
    "вс": "sunday"
})

df.to_csv("data/migraine_weather_dataset.csv", index=False)

print(df.info())
print(df.isna().sum())
print(df["temperature_2m"].head())