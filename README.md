# Migraine Analysis

## Project Objective

To organize and visualize migraine attacks in order to provide physicians with clearer and more structured data, evaluate treatment effectiveness, and investigate possible associations between migraine attacks and environmental factors.

## Dataset Description

This study is based on self-recorded migraine attacks collected between **01/12/2024 and 18/07/2026** (approximately 1.5 years).

The dataset includes:

- Attack timing:
  - date;
  - weekday or weekend;
  - nighttime, morning, daytime-evening.

- Pain intensity:
  - mild (0–3);
  - moderate (4–7);
  - severe (7–10).

*Migraine attacks classified as "mild" were successfully relieved by taking 0.25 g of sumatriptan, whereas moderate and severe attacks required additional treatment.*

---

## Technologies Used

- **Python** — primary programming language for data analysis.
- **Pandas** — data cleaning, processing, and merging.
- **NumPy** — mathematical operations and numerical computations.
- **Matplotlib / Seaborn** — data visualization.
- **SciPy / Statsmodels** — statistical analysis and hypothesis testing.
- **Open-Meteo API** — historical weather data.
- **Excel** — initial migraine diary data collection.
- **Jupyter Notebook** — research workflow and documentation.
- **Git / GitHub** — version control and source code management.

---

## Research Workflow

### 1. Data Collection

- Daily migraine diary recorded in Excel.
- Recording attack timing, severity, and duration.
- Downloading historical weather data for Dole, France.

### 2. Data Preparation

- Checking missing values.
- Converting date formats.
- Merging migraine and weather datasets.
- Creating additional features:
  - atmospheric pressure change;
  - temperature;
  - humidity;
  - weekday;
  - season.

### 3. Exploratory Data Analysis (EDA)

Analysis included:

- monthly migraine frequency;
- attack distribution by time of day;
- migraine severity;
- weekday versus weekend comparison;
- seasonal patterns.

Visualizations created:

- time-series plots;
- calendar heatmap;
- attack distribution charts;
- moving average.

### 4. Hypothesis Testing

Research questions:

- Does atmospheric pressure influence migraine occurrence?
- Does a rapid pressure drop increase migraine risk?
- Did migraine frequency change after treatment modification?
- Are there statistically significant differences between different periods?

Methods used:

- descriptive statistics;
- correlation analysis;
- Fisher's exact test;
- odds ratio;
- streak analysis.

### 5. Automation

Automated workflow:

**Excel → Python → Data Cleaning → Analysis → Visualizations → PDF Report**

After adding new diary entries to the Excel file, running the script automatically generates an updated quarterly report.

### 6. Results

The final report includes:

- descriptive statistics;
- identified patterns;
- study limitations;
- recommendations for future data collection.

---

## Key Visualizations

### Monthly migraine frequency

![Monthly migraine frequency](images/monthly_migraine_rate.png)

### Attack distribution by time of day

![Attack time distribution](images/attack_time_distribution.png)

### Migraine severity distribution

![Severity distribution](images/severity_distribution.png)

### Calendar heatmap

![Calendar heatmap](images/calendar_heatmap.png)

---

## Main Findings

- Nighttime migraine attacks were associated with significantly greater severity compared with non-nighttime attacks.
- Moderate or severe attacks occurred in **52.2%** of nighttime episodes compared with **6.9%** of non-nighttime episodes.
- Fisher's exact test confirmed a statistically significant association between attack timing and migraine severity (**p < 0.001**).
- An **Odds Ratio of 14.67** indicates a strong association between nighttime attacks and increased migraine severity. Nighttime attacks had approximately **14.7 times higher odds** of being moderate or severe.

Average atmospheric pressure change over 24 hours showed no meaningful association with migraine occurrence.

The correlation between absolute pressure change and migraine occurrence was close to zero.

A strong pressure drop (**>5 hPa within 24 hours**) did not increase migraine frequency.

The combination of strong wind and rapid pressure changes also did not increase migraine probability, and no measurable association between wind conditions and migraine occurrence was observed.

Temperature showed the strongest environmental signal.

Migraine frequency by temperature range:

- **<0°C:** 64.5%
- **0–10°C:** 41.1%
- **10–20°C:** 38.0%
- **20–30°C:** 38.9%
- **>30°C:** 25.0%

Cold days were associated with a substantially higher migraine frequency.

Hot weather did not increase migraine risk; however, the number of observations in this category was too small to draw reliable conclusions.

Within this dataset:

- Temperature (particularly cold weather) showed the strongest association with migraine occurrence.
- Atmospheric pressure changes did not support the initial hypothesis.
- Wind conditions showed no measurable influence.

To validate these findings, additional data and further statistical analyses are required, including:

- seasonality;
- humidity;
- sunlight exposure;
- sleep.

---

## Future Development

Continue collecting longitudinal migraine data.

Integrate physiological data from a Garmin smartwatch.

Additional variables:

- sleep duration and quality;
- heart rate variability (HRV);
- resting heart rate;
- stress level;
- training load.

### Objective

Identify physiological changes occurring **24–72 hours before migraine attacks**.