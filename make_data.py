import os
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
os.makedirs("data/raw", exist_ok=True)

ts = pd.date_range("2025-01-01", periods=24 * 365, freq="h")
hour = ts.hour.values
weekend = ts.day_of_week.values >= 5
doy = ts.day_of_year.values

temperature = (25 + 10 * np.sin((doy - 100) / 365 * 2 * np.pi)
               + 4 * np.sin((hour - 14) / 24 * 2 * np.pi)
               + rng.normal(0, 1.5, len(ts)))

working = (hour >= 8) & (hour <= 18) & (~weekend)
occupancy = np.clip(np.where(working, 60, 10) + rng.normal(0, 8, len(ts)), 0, 100).round()

kwh = (30 + 0.4 * occupancy + 1.5 * np.maximum(temperature - 24, 0)
       + rng.normal(0, 3, len(ts)))

is_injected = rng.random(len(ts)) < 0.01
kwh = np.where(is_injected, kwh * rng.uniform(1.5, 1.8, len(ts)), kwh)

df = pd.DataFrame({
    "timestamp": ts,
    "temperature": temperature.round(2),
    "occupancy": occupancy,
    "kwh": kwh.round(2),
    "is_injected": is_injected.astype(int),
})
df.to_csv("data/raw/energy_hourly.csv", index=False)
print("Rows:", len(df), "| injected anomalies:", int(is_injected.sum()))