import os
import json
import requests
import pandas as pd
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_dance.contrib.google import make_google_blueprint, google
from forms import LoginForm, RegisterForm
from models import db, User
from werkzeug.security import generate_password_hash, check_password_hash
from top_performers import get_top_performers
from crop_details import get_crop_details
from district_prices import district_prices
from weather import get_weather


app = Flask(__name__)
app.secret_key = 'your_secret_key'

API_KEY = "476c2ca0fa45d8be26f66f8b0b317220"
STATIC_DIR = "static"
PREDICTIONS_JSON_DIR = "predictions_json"

# Database Config
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

with app.app_context():
    db.create_all()

# Google OAuth Config
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'
google_bp = make_google_blueprint(
    client_id="your_google_client_id",
    client_secret="your_google_client_secret",
    redirect_to="google_login_authorized",
    scope=[
        "https://www.googleapis.com/auth/userinfo.email",
        "https://www.googleapis.com/auth/userinfo.profile",
        "openid"
    ]
)
app.register_blueprint(google_bp, url_prefix="/login")

# Login Required Decorator
def login_required(view_func):
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if 'username' not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)
    return wrapper

# Scheme data
categories = [
    {"id": "income", "name": "Income Support", "icon": "💰"},
    {"id": "insurance", "name": "Insurance", "icon": "🌧️"},
    {"id": "marketing", "name": "Marketing", "icon": "🛒"},
    {"id": "infrastructure", "name": "Infrastructure", "icon": "🏗️"},
    {"id": "irrigation", "name": "Irrigation", "icon": "💧"},
    {"id": "rnd", "name": "R&D / Sustainability", "icon": "🧪"},
    {"id": "organic", "name": "Organic Farming", "icon": "🌱"},
    {"id": "digital", "name": "Digital Agriculture", "icon": "💻"}
]

schemes_by_category = {
    "income": [
        {
            "name": "PM-KISAN",
            "benefit": "₹6,000 annually (₹2,000 per installment) for farmers",
            "for": "Small and marginal farmers",
            "link": "https://pmkisan.gov.in"
        },
        {
            "name": "Kisan Credit Card (KCC)",
            "benefit": "Short-term credit for agricultural needs",
            "for": "Farmers, FPOs, and cooperatives",
            "link": "https://pnbindia.in"
        },
        {
            "name": "Interest Subvention Scheme",
            "benefit": "2% interest subsidy + 3% prompt repayment incentive (total 5%) for crop loans",
            "for": "Short-term crop loans up to ₹3 lakhs",
            "link": "https://www.nabard.org"
        }
    ],
    "insurance": [
        {
            "name": "PMFBY",
            "benefit": "Crop insurance against natural calamities, pests, and diseases",
            "for": "Farmers of India",
            "link": "https://pmfby.gov.in"
        },
        {
            "name": "Weather-Based Crop Insurance Scheme",
            "benefit": "Insurance based on weather conditions impacting crops",
            "for": "Farmers in selected regions",
            "link": "https://pmfby.gov.in"
        }
    ],
    "marketing": [
        {
            "name": "Minimum Support Price (MSP)",
            "benefit": "Price support for certain crops",
            "for": "Farmers producing specific crops",
            "link": "https://agricoop.nic.in"
        },
        {
            "name": "PM-AASHA",
            "benefit": "Scheme to ensure fair price for crops through MSP and other interventions",
            "for": "Farmers",
            "link": "https://agricoop.nic.in"
        },
        {
            "name": "Market Intervention Scheme (MIS)",
            "benefit": "Price stabilization through direct market interventions",
            "for": "Farmers in distress situations",
            "link": "#"
        }
    ],
    "infrastructure": [
        {
            "name": "eNAM",
            "benefit": "Online trading platform for agricultural commodities",
            "for": "Farmers, traders, and buyers",
            "link": "https://enam.gov.in"
        },
        {
            "name": "Agriculture Infrastructure Fund",
            "benefit": "Financial assistance for setting up agriculture infrastructure",
            "for": "Farmers, cooperatives, and private players",
            "link": "#"
        },
        {
            "name": "Operation Green",
            "benefit": "Price stabilization for tomatoes, onions, and potatoes",
            "for": "Farmers involved in these crops",
            "link": "#"
        }
    ],
    "irrigation": [
        {
            "name": "PMKSY",
            "benefit": "Promotes irrigation efficiency and watershed development",
            "for": "Farmers with land under irrigation",
            "link": "https://pmksy.gov.in"
        },
        {
            "name": "AIBP",
            "benefit": "Provides assistance for irrigation projects",
            "for": "Farmers and states",
            "link": "#"
        }
    ],
    "rnd": [
        {
            "name": "RKVY-RAFTAAR",
            "benefit": "Financial assistance for agriculture development",
            "for": "States, UTs, and farmers",
            "link": "https://rkvy.nic.in"
        },
        {
            "name": "Soil Health Card Scheme",
            "benefit": "Soil health reports to improve agricultural productivity",
            "for": "Farmers across India",
            "link": "#"
        },
        {
            "name": "National Mission on Sustainable Agriculture (NMSA)",
            "benefit": "Promotes sustainable agricultural practices",
            "for": "Farmers practicing sustainable agriculture",
            "link": "#"
        }
    ],
    "organic": [
        {
            "name": "PKVY",
            "benefit": "Promotion of organic farming and certified produce",
            "for": "Farmers involved in organic agriculture",
            "link": "#"
        },
        {
            "name": "National Bamboo Mission",
            "benefit": "Promotes bamboo cultivation for income generation",
            "for": "Farmers involved in bamboo cultivation",
            "link": "#"
        }
    ],
    "digital": [
        {
            "name": "National e-Governance Plan in Agriculture (NeGPA)",
            "benefit": "Digital transformation of agriculture services",
            "for": "Farmers, governments, and service providers",
            "link": "#"
        },
        {
            "name": "Sub-Mission on Agricultural Mechanization (SMAM)",
            "benefit": "Promotes mechanization to improve productivity",
            "for": "Farmers, FPOs, and cooperatives",
            "link": "#"
        }
    ]
}


@app.route('/')
def home():
    return redirect(url_for('dashboard') if 'username' in session else 'login')

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password, form.password.data):
            session['username'] = user.email
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid credentials.', 'danger')
    return render_template('login.html', form=form)

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        hashed_pw = generate_password_hash(form.password.data)
        new_user = User(email=form.email.data, password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        flash('Successfully registered! Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route("/login/google/authorized")
def google_login_authorized():
    if not google.authorized:
        flash("Authorization failed or cancelled.", "danger")
        return redirect(url_for("login"))

    resp = google.get("/oauth2/v2/userinfo")
    if not resp.ok:
        flash("Failed to fetch user info.", "danger")
        return redirect(url_for("login"))

    user_info = resp.json()
    user = User.query.filter_by(email=user_info["email"]).first()
    if not user:
        user = User(email=user_info["email"])
        db.session.add(user)
        db.session.commit()

    session['username'] = user.email
    flash("Logged in successfully with Google!", "success")
    return redirect(url_for("dashboard"))

@app.route('/logout')
def logout():
    session.pop('username', None)
    flash("Logged out successfully.", "info")
    return redirect(url_for("login"))

@app.route('/dashboard')
@login_required
def dashboard():
    crops = sorted([f.replace(".csv", "") for f in os.listdir(STATIC_DIR) if f.endswith(".csv")])
    return render_template("dashboard.html", commodities=crops)


@app.route('/weather', methods=['GET', 'POST'])
def weather():
    weather_data = None
    if request.method == 'POST':
        city = request.form['city']
        weather_data = get_weather(city, API_KEY)
    return render_template('weather.html', weather=weather_data)


@app.route("/schemes")
def view_all_schemes():
    return render_template("schemes_all.html", schemes_by_category=schemes_by_category)

@app.route('/scheme_categories')
@login_required
def scheme_categories():
    enriched_categories = []
    for cat in categories:
        cat_id = cat["id"]
        cat_schemes = schemes_by_category.get(cat_id, [])
        enriched_categories.append({
            "id": cat_id,
            "name": cat["name"],
            "icon": cat["icon"],
            "schemes": cat_schemes
        })
    return render_template('scheme_categories.html', categories=enriched_categories)



@app.route('/schemes/<category_id>')
@login_required
def view_schemes_by_category(category_id):
    title = next((cat['name'] for cat in categories if cat['id'] == category_id), 'Schemes')
    schemes = schemes_by_category.get(category_id, [])
    return render_template('schemes_list.html', title=title, schemes=schemes)


@app.route('/view_crops')
@login_required
def view_crops():
    crops = sorted([f.replace(".csv", "") for f in os.listdir(STATIC_DIR) if f.endswith(".csv")])
    return render_template("view_crops.html", crops=crops)

@app.route('/map/<commodity>')
def map_view(commodity):
    crop_details = get_crop_details(commodity)
    return render_template(
        'map_view.html',
        crop=commodity,
        locations=crop_details.get("locations", []),
        prices_by_state=crop_details.get("prices_by_state", {})
    )

@app.route('/forecast/<commodity>')
@login_required
def forecast(commodity):
    crop_path = os.path.join(STATIC_DIR, f"{commodity}.csv")
    if not os.path.exists(crop_path):
        return render_template("error.html", message="Crop data not found.")

    actual_df = pd.read_csv(crop_path)
    actual_df["date"] = pd.to_datetime(actual_df[["Year", "Month"]].assign(DAY=1))
    actual_df = actual_df.dropna(subset=["WPI"]).sort_values("date")

    actual_data = actual_df[["date", "WPI"]].to_dict(orient="records")
    for row in actual_data:
        row["date"] = row["date"].strftime('%Y-%m-%d')

    crop_details = get_crop_details(commodity)
    reference_price = crop_details.get("price")
    latest_actual_wpi = actual_df["WPI"].iloc[-1] if not actual_df.empty else None

    def load_forecast(suffix, model_type):
        if model_type == "hybrid":
            path_json = os.path.join(PREDICTIONS_JSON_DIR, f"{commodity}.json")
            if os.path.exists(path_json):
                with open(path_json, 'r') as f:
                    data = json.load(f)
                previous_price = None
                for d in data:
                    d["month"] = d.get("month") or "Unknown"
                    current = d.get("estimated_price")
                    if previous_price and current:
                        d["percent_change"] = round(((current - previous_price) / previous_price) * 100, 2)
                    else:
                        d["percent_change"] = 0.0
                    previous_price = current
                return data
        else:
            path_csv = os.path.join("static_files", f"{commodity.lower()}{suffix}.csv")
            if os.path.exists(path_csv):
                df = pd.read_csv(path_csv)
                df["date"] = pd.to_datetime(df["date"], errors="coerce")
                df = df.dropna(subset=["date", "WPI"])
                return [{
                    "date": row["date"].strftime('%Y-%m-%d'),
                    "WPI": row["WPI"],
                    "estimated_price": round((row["WPI"] / latest_actual_wpi) * reference_price, 2)
                } for _, row in df.iterrows()]
        return []

    forecasts = {
        "arima": load_forecast("_arima_forecast", "arima"),
        "sarima": load_forecast("_sarima_forecast", "sarima"),
        "xgboost": load_forecast("_xgboost_forecast", "xgboost"),
        "hybrid": load_forecast("", "hybrid")
    }

    actual_monthly = {pd.to_datetime(r["date"]).strftime("%b %Y"): r["WPI"] for r in actual_data}
    hybrid_months, hybrid_forecast_prices, actual_wpi_for_hybrid = [], [], []

    for item in forecasts["hybrid"]:
        month = item.get("month")
        hybrid_months.append(month)
        hybrid_forecast_prices.append(item.get("estimated_price"))
        actual_wpi_for_hybrid.append(actual_monthly.get(month))

    return render_template("forecast.html",
                           commodity=commodity.capitalize(),
                           actuals=actual_data,
                           forecasts=forecasts,
                           crop_details=crop_details,
                           forecast_start_date=hybrid_months[0] if hybrid_months else "N/A",
                           hybrid_months=hybrid_months,
                           hybrid_forecast_prices=hybrid_forecast_prices,
                           actual_wpi_for_hybrid=actual_wpi_for_hybrid,
                           district_prices=crop_details.get("prices_by_district", {}))

@app.route('/district_prices/<commodity>')
def show_district_prices(commodity):
    data = district_prices.get(commodity.lower())
    if not data:
        return "Commodity not found", 404
    # Lowercase keys for consistent matching with GeoJSON
    data = {k.lower(): v for k, v in data.items()}
    return render_template('district_prices.html', commodity=commodity.title(), prices=data)


@app.route("/top-performers")
@login_required
def top_performers():
    try:
        timeframe = request.args.get("timeframe", "3 Months")
        days_map = {"3 Months": 90, "6 Months": 180, "12 Months": 365}
        start_date = datetime(2025, 4, 1)
        gainers, losers = get_top_performers(start_date, days_map.get(timeframe, 90))

        if not gainers and not losers:
            raise ValueError("No gainers or losers data available.")
        return render_template("top_performers.html", gainers=gainers, losers=losers, timeframe=timeframe)
    except Exception as e:
        return render_template("error.html", message=f"Oops! Something went wrong: {e}")

if __name__ == "__main__":
    app.run(debug=True)
