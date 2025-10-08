#generate_forecast.py

import os
import pandas as pd
import joblib
import numpy as np
import warnings
import json
from xgboost import XGBRegressor
from statsmodels.tsa.arima.model import ARIMAResults
from statsmodels.tsa.statespace.sarimax import SARIMAXResults
from datetime import datetime

warnings.filterwarnings("ignore")

DATA_DIR = "static"
MODEL_DIR = "models"
FORECAST_DIR = "forecast_outputs"
HYBRID_JSON_DIR = os.path.join("static", "forecast_jsons")

os.makedirs(FORECAST_DIR, exist_ok=True)
os.makedirs(HYBRID_JSON_DIR, exist_ok=True)  # for saving hybrid forecasts in JSON

def generate_future_dates(df, periods=12, start_from=datetime(2025, 4, 1)):
    future_dates = pd.date_range(start=start_from.replace(day=1), periods=periods, freq='MS')
    return pd.DataFrame({
        "Year": future_dates.year,
        "Month": future_dates.month,
        "date": future_dates.normalize()
    })

def forecast_xgboost(df, crop_name):
    model_path = os.path.join(MODEL_DIR, f"{crop_name}_xgb.pkl")
    if not os.path.exists(model_path): return None
    model: XGBRegressor = joblib.load(model_path)

    future = generate_future_dates(df)
    if "Rainfall" in df.columns:
        avg_rainfall = df.groupby("Month")["Rainfall"].mean()
        future["Rainfall"] = future["Month"].map(avg_rainfall)
        features = ["Month", "Year", "Rainfall"]
    else:
        features = ["Month", "Year"]

    preds = model.predict(future[features])
    return pd.DataFrame({
        "date": future["date"],
        "WPI": preds,
        "model": "xgboost",
        "type": "forecast"
    })

def forecast_arima(df, crop_name):
    model_path = os.path.join(MODEL_DIR, f"{crop_name}_arima.pkl")
    if not os.path.exists(model_path): return None
    model = ARIMAResults.load(model_path)
    preds = model.forecast(steps=12)
    future = generate_future_dates(df)
    return pd.DataFrame({
        "date": future["date"],
        "WPI": preds.values,
        "model": "arima",
        "type": "forecast"
    })

def forecast_sarima(df, crop_name):
    model_path = os.path.join(MODEL_DIR, f"{crop_name}_sarima.pkl")
    if not os.path.exists(model_path): return None
    model = SARIMAXResults.load(model_path)
    preds = model.forecast(steps=12)
    future = generate_future_dates(df)
    return pd.DataFrame({
        "date": future["date"],
        "WPI": preds.values,
        "model": "sarima",
        "type": "forecast"
    })

def generate_all_forecasts():
    for file in os.listdir(DATA_DIR):
        if file.endswith(".csv"):
            crop_name = file.replace(".csv", "").lower()
            print(f"\n🔮 Forecasting for: {crop_name}")

            df = pd.read_csv(os.path.join(DATA_DIR, file))
            df.dropna(subset=["Month", "Year"], inplace=True)
            df["WPI"] = pd.to_numeric(df["WPI"], errors="coerce")
            df["date"] = pd.to_datetime(df[["Year", "Month"]].assign(DAY=1))
            df.sort_values("date", inplace=True)
            df.reset_index(drop=True, inplace=True)

            if df.empty:
                print(f"❌ Skipping {crop_name} — no valid data.")
                continue

            # Forecast
            xgb = forecast_xgboost(df, crop_name)
            arima = forecast_arima(df, crop_name)
            sarima = forecast_sarima(df, crop_name)

            # Hybrid model = mean of all
            hybrid = None
            if xgb is not None and arima is not None and sarima is not None:
                hybrid = pd.DataFrame({
                    "date": xgb["date"],
                    "WPI": np.mean([xgb["WPI"], arima["WPI"], sarima["WPI"]], axis=0),
                    "model": "hybrid",
                    "type": "forecast"
                })

            forecasts = {
                "xgboost": xgb,
                "arima": arima,
                "sarima": sarima,
                "hybrid": hybrid
            }

            # Save forecasts to CSV
            for model_name, forecast_df in forecasts.items():
                if forecast_df is not None:
                    forecast_df.to_csv(
                        os.path.join(FORECAST_DIR, f"{crop_name}_{model_name}_forecast.csv"),
                        index=False
                    )
                    print(f"✅ Saved {model_name} forecast for {crop_name}")

            # Save hybrid forecast as JSON
            if hybrid is not None:
                hybrid_json = [
                    {"date": row["date"].strftime("%Y-%m-%d"), "estimated_price": round(row["WPI"], 2)}
                    for _, row in hybrid.iterrows()
                ]
                json_path = os.path.join(HYBRID_JSON_DIR, f"{crop_name}_hybrid_forecast.json")
                with open(json_path, "w") as json_file:
                    json.dump(hybrid_json, json_file, indent=4)
                print(f"🧪 Hybrid JSON saved: {json_path}")

            # Save combined forecast + actual
            actuals = df[["date", "WPI"]].copy()
            actuals["model"] = "actual"
            actuals["type"] = "actual"
            final_df = pd.concat([actuals] + [f for f in forecasts.values() if f is not None], ignore_index=True)
            final_df.to_csv(os.path.join(FORECAST_DIR, f"{crop_name}_forecast.csv"), index=False)
            print(f"📦 Combined forecast saved for {crop_name}")

if __name__ == "__main__":
    generate_all_forecasts()
