import json
import os
import pandas as pd
from crop_details import get_crop_details  # You already have this
from datetime import datetime

PREDICTIONS_DIR = 'predictions_json'
STATIC_DIR = 'static'

def enrich_ui_json_with_estimated_prices():
    for file in os.listdir(PREDICTIONS_DIR):
        if file.endswith(".json") and not file.endswith("_predictions.json"):
            crop = file.replace(".json", "")
            path = os.path.join(PREDICTIONS_DIR, file)

            # Load UI-format WPI forecast
            with open(path, 'r') as f:
                forecast_data = json.load(f)

            # Load reference price and latest WPI
            crop_details = get_crop_details(crop)
            reference_price = crop_details.get("price")

            # Load latest actual WPI from crop CSV
            crop_csv = os.path.join(STATIC_DIR, f"{crop}.csv")
            if not os.path.exists(crop_csv):
                print(f"⚠️ Skipping {crop}, CSV not found.")
                continue

            df = pd.read_csv(crop_csv)
            df["date"] = pd.to_datetime(df[["Year", "Month"]].assign(DAY=1), errors="coerce")
            df = df.dropna(subset=["WPI", "date"])
            latest_actual_wpi = df.sort_values("date")["WPI"].iloc[-1]

            if not reference_price or not latest_actual_wpi:
                print(f"⚠️ Skipping {crop}, missing reference data.")
                continue

            # Add estimated_price to each forecast entry
            for entry in forecast_data:
                wpi = entry.get("price")
                if wpi:
                    estimated_price = round((wpi / latest_actual_wpi) * reference_price, 2)
                    entry["estimated_price"] = estimated_price

            # Save back the enriched file
            with open(path, 'w') as f:
                json.dump(forecast_data, f, indent=2)

            print(f"✅ {crop} updated with estimated_price.")

if __name__ == "__main__":
    enrich_ui_json_with_estimated_prices()
