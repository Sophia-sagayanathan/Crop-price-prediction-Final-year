import pandas as pd
import os

# Folder containing all forecast CSVs
forecast_dir = "forecast_outputs"  # Change if needed

# List to track invalid files
invalid_files = []

# Expected suffixes
suffixes = [
    "_forecast.csv",
    "_arima_forecast.csv",
    "_sarima_forecast.csv",
    "_xgboost_forecast.csv"
]

# Loop through all files in the directory
for filename in os.listdir(forecast_dir):
    if any(filename.endswith(suffix) for suffix in suffixes):
        file_path = os.path.join(forecast_dir, filename)
        try:
            df = pd.read_csv(file_path)
            if df.empty or not all(col in df.columns for col in ['date', 'WPI']):
                invalid_files.append(filename)
        except Exception as e:
            invalid_files.append(filename)

# Print result
if invalid_files:
    print("⚠️ Invalid or empty forecast files found:")
    for f in invalid_files:
        print("-", f)
else:
    print("✅ All forecast files are valid and correctly formatted.")
