import os
import time
import requests
from flask import Flask, jsonify, request, send_from_directory
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__, static_folder="static")

OWM_BASE      = "https://api.openweathermap.org/data/2.5"
API_KEY       = os.environ.get("OWM_API_KEY", "")
CACHE_TTL     = 600   # seconds (10 minutes)
USE_MOCK      = not API_KEY  # automatically use mock data when no key is configured

# ── Mock data ──────────────────────────────────────────────────────────────────

_MOCK_WEATHER = {
    "london": {
        "city": "London", "country": "GB",
        "temp_c": 14.2, "temp_f": 57.6, "feels_like_c": 12.8,
        "humidity": 78, "pressure": 1012, "wind_kph": 19.4,
        "visibility_km": 9.5, "condition": "light rain", "icon": "10d",
    },
    "new york": {
        "city": "New York", "country": "US",
        "temp_c": 22.5, "temp_f": 72.5, "feels_like_c": 21.0,
        "humidity": 55, "pressure": 1018, "wind_kph": 14.8,
        "visibility_km": 10.0, "condition": "clear sky", "icon": "01d",
    },
    "tokyo": {
        "city": "Tokyo", "country": "JP",
        "temp_c": 28.7, "temp_f": 83.7, "feels_like_c": 31.2,
        "humidity": 82, "pressure": 1008, "wind_kph": 10.1,
        "visibility_km": 7.0, "condition": "scattered clouds", "icon": "03d",
    },
    "sydney": {
        "city": "Sydney", "country": "AU",
        "temp_c": 18.3, "temp_f": 64.9, "feels_like_c": 17.1,
        "humidity": 65, "pressure": 1020, "wind_kph": 22.0,
        "visibility_km": 10.0, "condition": "partly cloudy", "icon": "02d",
    },
    "dubai": {
        "city": "Dubai", "country": "AE",
        "temp_c": 38.1, "temp_f": 100.6, "feels_like_c": 42.0,
        "humidity": 40, "pressure": 1000, "wind_kph": 17.3,
        "visibility_km": 8.0, "condition": "sunny", "icon": "01d",
    },
    "paris": {
        "city": "Paris", "country": "FR",
        "temp_c": 19.4, "temp_f": 66.9, "feels_like_c": 18.5,
        "humidity": 60, "pressure": 1015, "wind_kph": 12.6,
        "visibility_km": 10.0, "condition": "few clouds", "icon": "02d",
    },
}

_MOCK_FORECAST_TEMPLATES = [
    {"offset": 1, "high_c": 15.0, "low_c":  9.0, "condition": "overcast clouds",   "icon": "04d"},
    {"offset": 2, "high_c": 17.5, "low_c": 10.5, "condition": "light rain",         "icon": "10d"},
    {"offset": 3, "high_c": 13.0, "low_c":  7.5, "condition": "moderate rain",      "icon": "09d"},
    {"offset": 4, "high_c": 16.0, "low_c":  9.0, "condition": "few clouds",         "icon": "02d"},
    {"offset": 5, "high_c": 18.5, "low_c": 11.0, "condition": "clear sky",          "icon": "01d"},
]


def _mock_weather(city: str):
    key = city.lower()
    base = _MOCK_WEATHER.get(key)
    if not base:
        # Generate plausible generic data for any unknown city
        import hashlib
        h = int(hashlib.md5(key.encode()).hexdigest(), 16)
        temp = round(5 + (h % 30) + (h % 10) * 0.1, 1)
        base = {
            "city": city.title(), "country": "XX",
            "temp_c": temp, "temp_f": round(temp * 9 / 5 + 32, 1),
            "feels_like_c": round(temp - 1.5, 1),
            "humidity": 50 + (h % 40), "pressure": 1010 + (h % 15),
            "wind_kph": round(5 + (h % 25), 1),
            "visibility_km": round(6 + (h % 5), 1),
            "condition": "partly cloudy", "icon": "02d",
        }
    return base


def _mock_forecast(city: str):
    from datetime import date, timedelta
    today = date.today()
    base_temp = _mock_weather(city)["temp_c"]
    days = []
    for t in _MOCK_FORECAST_TEMPLATES:
        day_date = today + timedelta(days=t["offset"])
        days.append({
            "date":      day_date.isoformat(),
            "high_c":    round(base_temp + t["high_c"] - 14, 1),
            "low_c":     round(base_temp + t["low_c"] - 14, 1),
            "condition": t["condition"],
            "icon":      t["icon"],
        })
    return {"city": city.title(), "forecast": days}

# Simple in-memory cache  {cache_key: {"data": ..., "expires": timestamp}}
_cache: dict = {}


# ── Cache helpers ──────────────────────────────────────────────────────────────

def _cache_get(key: str):
    entry = _cache.get(key)
    if entry and entry["expires"] > time.monotonic():
        return entry["data"]
    _cache.pop(key, None)
    return None


def _cache_set(key: str, data: dict) -> None:
    _cache[key] = {"data": data, "expires": time.monotonic() + CACHE_TTL}


# ── OWM helpers ────────────────────────────────────────────────────────────────

def _owm_get(endpoint: str, params: dict) -> tuple[dict | None, str | None, int]:
    """
    Call the OWM API.
    Returns (data, error_message, http_status).
    """
    if not API_KEY:
        return None, "Server is missing the OWM_API_KEY configuration.", 500

    params["appid"] = API_KEY
    params["units"] = "metric"

    try:
        resp = requests.get(
            f"{OWM_BASE}/{endpoint}",
            params=params,
            timeout=8,
        )
    except requests.exceptions.Timeout:
        return None, "Weather service timed out. Please try again.", 502
    except requests.exceptions.ConnectionError:
        return None, "Could not reach the weather service. Please try again.", 502

    if resp.status_code == 401:
        return None, "Invalid API key.", 500
    if resp.status_code == 404:
        return None, "City not found.", 404
    if not resp.ok:
        return None, f"Weather service error ({resp.status_code}).", 502

    return resp.json(), None, 200


# ── Input validation ───────────────────────────────────────────────────────────

def _validate_city(raw: str | None) -> tuple[str | None, str | None]:
    """Return (clean_city, error_msg)."""
    if not raw or not raw.strip():
        return None, "Query parameter 'city' is required."
    city = raw.strip()[:100]
    # Allow letters, spaces, hyphens, apostrophes, and Unicode letters
    allowed = set(" -'")
    if not all(c.isalpha() or c in allowed for c in city):
        return None, "City name contains invalid characters."
    return city, None


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/weather")
def weather():
    city, err = _validate_city(request.args.get("city"))
    if err:
        return jsonify({"error": err}), 400

    cache_key = f"weather:{city.lower()}"
    cached = _cache_get(cache_key)
    if cached:
        return jsonify(cached)

    if USE_MOCK:
        data = _mock_weather(city)
        _cache_set(cache_key, data)
        return jsonify(data)

    raw, err, status = _owm_get("weather", {"q": city})
    if err:
        return jsonify({"error": err}), status

    data = {
        "city":          raw["name"],
        "country":       raw["sys"]["country"],
        "temp_c":        round(raw["main"]["temp"], 1),
        "temp_f":        round(raw["main"]["temp"] * 9 / 5 + 32, 1),
        "feels_like_c":  round(raw["main"]["feels_like"], 1),
        "humidity":      raw["main"]["humidity"],
        "pressure":      raw["main"]["pressure"],
        "wind_kph":      round(raw["wind"]["speed"] * 3.6, 1),
        "visibility_km": round(raw.get("visibility", 0) / 1000, 1),
        "condition":     raw["weather"][0]["description"],
        "icon":          raw["weather"][0]["icon"],
    }

    _cache_set(cache_key, data)
    return jsonify(data)


@app.route("/forecast")
def forecast():
    city, err = _validate_city(request.args.get("city"))
    if err:
        return jsonify({"error": err}), 400

    cache_key = f"forecast:{city.lower()}"
    cached = _cache_get(cache_key)
    if cached:
        return jsonify(cached)

    if USE_MOCK:
        data = _mock_forecast(city)
        _cache_set(cache_key, data)
        return jsonify(data)

    raw, err, status = _owm_get("forecast", {"q": city, "cnt": 40})
    if err:
        return jsonify({"error": err}), status

    # OWM /forecast returns 3-hour slots; pick the midday slot for each day
    seen_dates: set = set()
    days = []

    for slot in raw["list"]:
        date_str = slot["dt_txt"][:10]          # "YYYY-MM-DD"
        hour     = int(slot["dt_txt"][11:13])   # 0-23

        if date_str in seen_dates:
            continue
        if hour not in (11, 12, 13, 14):        # prefer midday readings
            continue

        seen_dates.add(date_str)
        days.append({
            "date":      date_str,
            "high_c":    round(slot["main"]["temp_max"], 1),
            "low_c":     round(slot["main"]["temp_min"], 1),
            "condition": slot["weather"][0]["description"],
            "icon":      slot["weather"][0]["icon"],
        })

        if len(days) == 5:
            break

    data = {"city": raw["city"]["name"], "forecast": days}
    _cache_set(cache_key, data)
    return jsonify(data)


# ── Error handlers ─────────────────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Endpoint not found."}), 404


@app.errorhandler(405)
def method_not_allowed(e):
    return jsonify({"error": "Method not allowed."}), 405


@app.errorhandler(500)
def internal_error(e):
    return jsonify({"error": "Internal server error."}), 500


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if USE_MOCK:
        print("INFO: Running in MOCK mode — no OWM_API_KEY set. Try cities: London, New York, Tokyo, Sydney, Dubai, Paris")
    app.run(debug=True)
