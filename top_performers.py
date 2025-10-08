import os
import json
from datetime import datetime
from dateutil.relativedelta import relativedelta
from typing import List, Tuple

PREDICTIONS_JSON_DIR = "predictions_json"
WPI_TO_PRICE_FACTOR = 10  # Not needed anymore since price is already in ₹

def parse_month_string(month_str: str) -> datetime:
    return datetime.strptime(month_str, "%b %Y")

def get_top_performers(start_date: datetime, months: int) -> Tuple[List[dict], List[dict]]:
    percent_changes = []
    end_date = start_date + relativedelta(months=months)

    for file in os.listdir(PREDICTIONS_JSON_DIR):
        if file.endswith(".json"):
            try:
                with open(os.path.join(PREDICTIONS_JSON_DIR, file), "r") as f:
                    data = json.load(f)
                    crop_name = file.replace(".json", "")

                    forecast_data = [
                        {
                            "date": parse_month_string(entry["month"]),
                            "price": entry["estimated_price"]
                        }
                        for entry in data if entry.get("estimated_price") is not None
                    ]

                    # Filter forecast within start_date to end_date
                    filtered = [entry for entry in forecast_data if start_date <= entry["date"] <= end_date]
                    if len(filtered) < 2:
                        print(f"⏭️ Skipping {crop_name}: not enough data in timeframe.")
                        continue

                    start_price = filtered[0]["price"]
                    end_price = filtered[-1]["price"]
                    change = ((end_price - start_price) / start_price) * 100

                    percent_changes.append({
                        "commodity": crop_name,
                        "start_price": round(start_price, 2),
                        "end_price": round(end_price, 2),
                        "percent_change": round(change, 2),
                        "current_price": round(start_price, 2),
                        "estimated_price": round(end_price, 2)
                    })

            except Exception as e:
                print(f"[Error] {file}: {e}")
                continue

    gainers = sorted(
        [c for c in percent_changes if c['percent_change'] > 0],
        key=lambda x: x['percent_change'],
        reverse=True
    )
    losers = sorted(
        [c for c in percent_changes if c['percent_change'] < 0],
        key=lambda x: x['percent_change']
    )

    return gainers[:5], losers[:5]


# Test block
if __name__ == "__main__":
    timeframes = {
        "3 Months": 3,
        "6 Months": 6,
        "12 Months": 12
    }

    start_date = datetime(2025, 4, 1)
    losers_dict = {}

    for label, months in timeframes.items():
        gainers, losers = get_top_performers(start_date=start_date, months=months)

        losers_dict[label] = [l["commodity"] for l in losers]

        print(f"\n🌾 Top Gainers ({label}):")
        for g in gainers:
            print(f"{g['commodity'].capitalize()} ↑ {g['percent_change']}% (₹{g['start_price']} → ₹{g['end_price']})")

        print(f"\n❄️ Top Losers ({label}):")
        for l in losers:
            print(f"{l['commodity'].capitalize()} ↓ {l['percent_change']}% (₹{l['start_price']} → ₹{l['end_price']})")

    print("\n🔍 Comparison of Loser Lists:")
    keys = list(losers_dict.keys())
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            k1, k2 = keys[i], keys[j]
            same = losers_dict[k1] == losers_dict[k2]
            print(f"👉 {k1} vs {k2}: {'✅ Same' if same else '❌ Different'}")
