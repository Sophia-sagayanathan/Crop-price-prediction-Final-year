#generate_json.py

import os
import pandas as pd
import json
from datetime import datetime

# Directory paths
FORECAST_DIR = "forecast_outputs"               # Where *_forecast.csv files are stored
OUTPUT_JSON_DIR = "predictions_json"            # Where JSONs will be saved
os.makedirs(OUTPUT_JSON_DIR, exist_ok=True)

# Starting date for filtering forecast
START_DATE = datetime(2025, 4, 1)

# Loop through the forecast files and generate JSON
for file in os.listdir(FORECAST_DIR):
    # Only process hybrid forecast files
    if file.endswith("_forecast.csv") and "hybrid" in file:
        crop_name = file.replace("_forecast.csv", "")
        file_path = os.path.join(FORECAST_DIR, file)

        # Read the CSV file
        df = pd.read_csv(file_path)

        # DEBUG: Print column names to understand the format
        print(f"\nReading {file_path}")
        print("Columns in CSV:", df.columns.tolist())

        # Detect the date column
        if 'Date' in df.columns:
            date_column = 'Date'
        elif 'date' in df.columns:
            date_column = 'date'
        else:
            print(f"⚠️ Skipping {file} — no 'Date' column found.")
            continue

        # Convert to datetime and filter
        df[date_column] = pd.to_datetime(df[date_column])
        df = df[df[date_column] >= START_DATE]

        # Prepare the data for JSON output
        crop_forecast = {
            "crop_name": crop_name,
            "arima": [],
            "sarima": [],
            "xgboost": [],
            "hybrid": []
        }

        # Loop through rows and collect forecast values
        for index, row in df.iterrows():
            date_str = row[date_column].strftime('%Y-%m-%d')

            def get_value(col_name):
                return row[col_name] if col_name in df.columns else None

            crop_forecast["arima"].append({
                "date": date_str,
                "WPI": get_value('arima_WPI'),
                "estimated_price": get_value('arima_price')
            })
            crop_forecast["sarima"].append({
                "date": date_str,
                "WPI": get_value('sarima_WPI'),
                "estimated_price": get_value('sarima_price')
            })
            crop_forecast["xgboost"].append({
                "date": date_str,
                "WPI": get_value('xgboost_WPI'),
                "estimated_price": get_value('xgboost_price')
            })
            crop_forecast["hybrid"].append({
                "date": date_str,
                "WPI": get_value('hybrid_WPI'),
                "estimated_price": get_value('hybrid_price')
            })

        # Save to JSON
        output_json_path = os.path.join(OUTPUT_JSON_DIR, f"{crop_name}_forecast.json")
        with open(output_json_path, 'w') as json_file:
            json.dump(crop_forecast, json_file, indent=4)

        print(f"✅ Generated JSON for {crop_name}")
