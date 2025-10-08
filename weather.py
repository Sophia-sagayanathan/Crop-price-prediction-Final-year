import requests

def get_weather(city_name, api_key):
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {
        "q": city_name,
        "appid": api_key,
        "units": "metric"
    }

    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        
        weather = {
            "city": data["name"],
            "temperature": data["main"]["temp"],
            "humidity": data["main"]["humidity"],
            "description": data["weather"][0]["description"],
            "icon": data["weather"][0]["icon"]  # Optional: for weather icons
        }
        return weather

    except requests.RequestException as e:
        print(f"Error fetching weather: {e}")
        return {"error": "Failed to fetch weather data"}
