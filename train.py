import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

df = pd.read_csv("data/raw/energy_hourly.csv", parse_dates=["timestamp"])
df = df.sort_values("timestamp").reset_index(drop=True)
df["hour"] = df["timestamp"].dt.hour
df["dayofweek"] = df["timestamp"].dt.dayofweek
df["is_weekend"] = (df["dayofweek"] >= 5).astype(int)

# Sirf asli drivers. Lag values nahi (wo user se manually nahi daali jaati)
FEATURES = ["temperature", "occupancy", "hour", "dayofweek", "is_weekend"]
TARGET = "kwh"

n = len(df)
train = df.iloc[: int(n * 0.70)]
val = df.iloc[int(n * 0.70): int(n * 0.85)]
test = df.iloc[int(n * 0.85):]

model = HistGradientBoostingRegressor(max_iter=400, learning_rate=0.05, random_state=42)
model.fit(train[FEATURES], train[TARGET])

def evaluate(name, part):
    pred = model.predict(part[FEATURES])
    mae = mean_absolute_error(part[TARGET], pred)
    rmse = mean_squared_error(part[TARGET], pred) ** 0.5
    r2 = r2_score(part[TARGET], pred)
    print(f"{name}: MAE={mae:.2f}  RMSE={rmse:.2f}  R2={r2:.3f}")
    return pred

val_pred = evaluate("Validation", val)
threshold = float(3 * (val[TARGET].values - val_pred).std())
print(f"Anomaly threshold (kWh): {threshold:.2f}")
test_pred = evaluate("Test", test)

flagged = np.abs(test[TARGET].values - test_pred) > threshold
truth = test["is_injected"].values.astype(bool)
tp = int((flagged & truth).sum())
fp = int((flagged & ~truth).sum())
fn = int((~flagged & truth).sum())
precision = tp / (tp + fp) if tp + fp else 0
recall = tp / (tp + fn) if tp + fn else 0
print(f"Anomaly detection (test): precision={precision:.2f}  recall={recall:.2f}  TP={tp} FP={fp} FN={fn}")

def predict_one(temp, occ, hour, dow):
    row = pd.DataFrame([{"temperature": temp, "occupancy": occ, "hour": hour,
                         "dayofweek": dow, "is_weekend": int(dow >= 5)}])[FEATURES]
    return float(model.predict(row)[0])

print("Sensitivity check (Wednesday 11:00):")
print(f"  occupancy 10 -> {predict_one(30, 10, 11, 2):.1f} kWh")
print(f"  occupancy 90 -> {predict_one(30, 90, 11, 2):.1f} kWh")
print(f"  temperature 15 -> {predict_one(15, 55, 11, 2):.1f} kWh")
print(f"  temperature 40 -> {predict_one(40, 55, 11, 2):.1f} kWh")

joblib.dump({"model": model, "features": FEATURES, "threshold": threshold},
            "models/energy_model.joblib")
print("Saved: models/energy_model.joblib")