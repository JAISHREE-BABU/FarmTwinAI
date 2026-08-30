"""Weather data provider.

Live path: OpenWeatherMap free tier (https://openweathermap.org/api -
"Current Weather" + "5 day / 3 hour forecast" endpoints are free with an
API key). Free-tier limitation: ~60 calls/minute, 5-day forecast only (no
long-range forecast), no historical data on the free plan.

Fallback: deterministic mock data (data/mock_data.py) when WEATHER_API_KEY
is missing, or when the live call fails/times out for any reason. The app
never crashes because of a missing/invalid key or a network error.
"""
from __future__ import annotations

import requests

import config
from data.mock_data import mock_weather

OWM_CURRENT_URL = "https://api.openweathermap.org/data/2.5/weather"
OWM_FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"


def get_weather(farm_id: str, location: str, crop_stage: str = "") -> dict:
    """Returns a normalized weather dict. Always includes `source` =
    "live" or "mock" so the UI can label it honestly."""
    if config.HAS_WEATHER_KEY:
        try:
            return _fetch_live_weather(location)
        except Exception:
            # Network/API failure -> silently fall back, never crash.
            pass
    data = mock_weather(farm_id, crop_stage)
    return data


def _fetch_live_weather(location: str) -> dict:
    params = {"q": location, "appid": config.WEATHER_API_KEY, "units": "metric"}
    resp = requests.get(OWM_CURRENT_URL, params=params, timeout=config.HTTP_TIMEOUT_SECONDS)
    resp.raise_for_status()
    cur = resp.json()

    fresp = requests.get(OWM_FORECAST_URL, params=params, timeout=config.HTTP_TIMEOUT_SECONDS)
    fresp.raise_for_status()
    fdata = fresp.json()

    forecast = []
    seen_days = set()
    for item in fdata.get("list", []):
        day = item["dt_txt"].split(" ")[0]
        if day in seen_days:
            continue
        seen_days.add(day)
        forecast.append({
            "date": day,
            "temperature_c": item["main"]["temp"],
            "rain_probability_pct": round(item.get("pop", 0) * 100, 1),
            "condition": item["weather"][0]["description"].title() if item.get("weather") else "",
        })
        if len(forecast) >= 5:
            break

    rain_prob = forecast[0]["rain_probability_pct"] if forecast else 0.0
    extreme = ""
    if rain_prob > 80:
        extreme = "Heavy rainfall expected in the next 48 hours."
    elif cur["main"]["temp"] > 38:
        extreme = "Heatwave conditions possible."

    return {
        "source": "live",
        "temperature_c": cur["main"]["temp"],
        "humidity_pct": cur["main"]["humidity"],
        "rainfall_mm": cur.get("rain", {}).get("1h", 0.0),
        "rain_probability_pct": rain_prob,
        "wind_kph": round(cur.get("wind", {}).get("speed", 0) * 3.6, 1),
        "forecast": forecast,
        "extreme_weather_alert": extreme,
    }
