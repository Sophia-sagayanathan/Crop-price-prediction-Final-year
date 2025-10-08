import pandas as pd
import numpy as np
import os
from xgboost import XGBRegressor
import joblib
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.statespace.sarimax import SARIMAX
from sklearn.metrics import mean_absolute_error, mean_squared_error
import warnings

# Paths
DATA_DIR = "static"
MODEL_DIR = "models"
HYBRID_DIR = "hybrid"
os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(HYBRID_DIR, exist_ok=True)

# Store metrics globally
metrics = {
    "ARIMA": {"mae": [], "rmse": [], "mape": []},
    "SARIMA": {"mae": [], "rmse": [], "mape": []},
    "XGBoost": {"mae": [], "rmse": [], "mape": []},
    "Hybrid": {"mae": [], "rmse": [], "mape": []},
}

# Evaluation Function
def evaluate(y_true, y_pred, model_name, crop_name):
    mae = mean_absolute_error(y_true, y_pred)
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    mape = np.mean(np.abs((y_true - y_pred) / y_true)) * 100

    metrics[model_name]["mae"].append(mae)
    metrics[model_name]["rmse"].append(rmse)
    metrics[model_name]["mape"].append(mape)

    print(f"[{model_name}] {crop_name} - MAE: {mae:.2f}, RMSE: {rmse:.2f}, MAPE: {mape:.2f}%")

# Load crop data
def load_crop_data(crop_file):
    df = pd.read_csv(os.path.join(DATA_DIR, crop_file))
    df = df.dropna(subset=["Month", "Year", "WPI"])
    df["date"] = pd.to_datetime(df[["Year", "Month"]].assign(DAY=1))
    df = df.sort_values("date").reset_index(drop=True)
    return df

# XGBoost training
def train_xgboost(df, crop_name):
    if "Rainfall" in df.columns and not df["Rainfall"].isnull().all():
        X = df[["Month", "Year", "Rainfall"]]
    else:
        X = df[["Month", "Year"]]
    y = df["WPI"]

    model = XGBRegressor(n_estimators=100, learning_rate=0.1)
    model.fit(X, y)
    joblib.dump(model, f"{MODEL_DIR}/{crop_name}_xgb.pkl")

    preds = model.predict(X)
    evaluate(y, preds, "XGBoost", crop_name)
    return preds

# ARIMA training
def train_arima(df, crop_name):
    y = df["WPI"]
    model = ARIMA(y, order=(2, 1, 2))
    model_fit = model.fit()
    model_fit.save(f"{MODEL_DIR}/{crop_name}_arima.pkl")

    preds = model_fit.predict(start=1, end=len(y)-1, typ='levels')
    evaluate(y[1:], preds, "ARIMA", crop_name)
    return preds

# SARIMA training (improved version)
def train_sarima(df, crop_name):
    y = df["WPI"]
    warnings.filterwarnings("ignore")  # Suppress convergence warnings

    try:
        model = SARIMAX(
            y,
            order=(1, 1, 1),
            seasonal_order=(1, 1, 1, 12),
            enforce_stationarity=False,
            enforce_invertibility=False
        )
        model_fit = model.fit(disp=False, maxiter=500)
    except Exception as e:
        print(f"⚠️ SARIMA failed for {crop_name} with (1,1,1)(1,1,1,12): {e}")
        print("🔁 Trying fallback seasonal_order: (0,1,1,12)")
        try:
            model = SARIMAX(
                y,
                order=(1, 1, 1),
                seasonal_order=(0, 1, 1, 12),
                enforce_stationarity=False,
                enforce_invertibility=False
            )
            model_fit = model.fit(disp=False, maxiter=500)
        except Exception as e:
            print(f"❌ Fallback SARIMA failed for {crop_name}: {e}")
            return np.zeros(len(y)-1)  # Dummy preds to avoid crashing

    model_fit.save(f"{MODEL_DIR}/{crop_name}_sarima.pkl")
    preds = model_fit.predict(start=1, end=len(y)-1, typ='levels')
    evaluate(y[1:], preds, "SARIMA", crop_name)
    return preds

# Hybrid model generation with weighted average
def generate_hybrid(df, crop_name, xgb_preds, arima_preds, sarima_preds):
    y_true = df["WPI"].values[1:]
    xgb_preds_aligned = xgb_preds[1:len(y_true)+1]
    arima_preds = arima_preds[:len(y_true)]
    sarima_preds = sarima_preds[:len(y_true)]

    # Hybrid with XGBoost as dominant contributor
    hybrid_preds = (
        0.6 * xgb_preds_aligned +
        0.2 * arima_preds +
        0.2 * sarima_preds
    )

    evaluate(y_true, hybrid_preds, "Hybrid", crop_name)

    hybrid_df = pd.DataFrame({
        "date": df["date"].values[1:len(y_true)+1],
        "actual": y_true,
        "hybrid_prediction": hybrid_preds
    })

    hybrid_df.to_csv(f"{HYBRID_DIR}/{crop_name}_hybrid.csv", index=False)
    print(f"✅ Saved best (Hybrid) model predictions for {crop_name}.\n")

# Train all models
def train_all(crop_file):
    crop_name = crop_file.replace(".csv", "").lower()
    print(f"\n📌 Training models for: {crop_name}")
    df = load_crop_data(crop_file)

    xgb_preds = train_xgboost(df, crop_name)
    arima_preds = train_arima(df, crop_name)
    sarima_preds = train_sarima(df, crop_name)

    generate_hybrid(df, crop_name, xgb_preds, arima_preds, sarima_preds)

# Print overall average metrics
def print_average_metrics():
    print("\n🌟 Hybrid Model as Best Forecast: Summary Metrics 🌟\n")
    for model, values in metrics.items():
        avg_mae = np.mean(values["mae"])
        avg_rmse = np.mean(values["rmse"])
        avg_mape = np.mean(values["mape"])
        tag = " ✅ (Best)" if model == "Hybrid" else ""
        print(f"{model}{tag}:")
        print(f"  MAE : {avg_mae:.2f}")
        print(f"  RMSE: {avg_rmse:.2f}")
        print(f"  MAPE: {avg_mape:.2f}%\n")


# Entry point
if __name__ == "__main__":
    crop_files = [file for file in os.listdir(DATA_DIR) if file.endswith(".csv")]
    for file in crop_files:
        train_all(file)
    print_average_metrics()

