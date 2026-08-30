"""Deterministic mock/demo data generators used whenever a live API is
unavailable or unconfigured. Seeded by farm_id so results stay stable
across reruns within the same day (nice for demos) while still varying
day to day."""
from __future__ import annotations

import datetime as dt
import hashlib
import random


def _seeded_random(farm_id: str, salt: str = "") -> random.Random:
    key = f"{farm_id}:{salt}:{dt.date.today().isoformat()}"
    seed = int(hashlib.sha256(key.encode()).hexdigest(), 16) % (2**32)
    return random.Random(seed)


def mock_weather(farm_id: str, crop_stage: str = "") -> dict:
    rnd = _seeded_random(farm_id, "weather")
    temp = round(rnd.uniform(24, 38), 1)
    humidity = round(rnd.uniform(45, 90), 1)
    rain_prob = round(rnd.uniform(0, 90), 1)
    rainfall = round(max(0.0, rnd.gauss(rain_prob / 20, 2)), 1)
    wind = round(rnd.uniform(4, 25), 1)
    forecast = []
    for i in range(1, 6):
        day = dt.date.today() + dt.timedelta(days=i)
        forecast.append({
            "date": day.isoformat(),
            "temperature_c": round(temp + rnd.uniform(-3, 3), 1),
            "rain_probability_pct": round(max(0, min(100, rain_prob + rnd.uniform(-20, 20))), 1),
            "condition": rnd.choice(["Sunny", "Partly Cloudy", "Cloudy", "Light Rain", "Thunderstorm"]),
        })
    extreme = ""
    if rain_prob > 80:
        extreme = "Heavy rainfall expected in the next 48 hours."
    elif temp > 36:
        extreme = "Heatwave conditions possible."
    return {
        "source": "mock",
        "temperature_c": temp,
        "humidity_pct": humidity,
        "rainfall_mm": rainfall,
        "rain_probability_pct": rain_prob,
        "wind_kph": wind,
        "forecast": forecast,
        "extreme_weather_alert": extreme,
    }


def mock_ndvi(farm_id: str, crop_stage: str = "") -> dict:
    rnd = _seeded_random(farm_id, "satellite")
    stage_base = {
        "sowing": 0.15, "germination": 0.25, "vegetative": 0.55,
        "flowering": 0.72, "grain filling": 0.68, "maturity": 0.45, "harvest": 0.30,
    }
    base = stage_base.get(crop_stage.lower(), 0.5)
    ndvi = round(max(0.05, min(0.95, base + rnd.uniform(-0.08, 0.08))), 2)
    if ndvi >= 0.6:
        health, trend, stress = "Healthy", "Improving", "low"
    elif ndvi >= 0.4:
        health, trend, stress = "Moderate", "Stable", "medium"
    else:
        health, trend, stress = "Weak", "Declining", "high"
    return {
        "source": "simulated",
        "ndvi": ndvi,
        "vegetation_health": health,
        "growth_trend": trend,
        "crop_stress": stress,
    }


def mock_market(farm_id: str, crop: str) -> dict:
    rnd = _seeded_random(farm_id, f"market:{crop}")
    base_prices = {
        "paddy": 2100, "rice": 2100, "wheat": 2250, "cotton": 6800, "sugarcane": 340,
        "maize": 2050, "groundnut": 5800, "tomato": 1500, "onion": 1800, "banana": 1200,
    }
    base = base_prices.get(crop.lower(), 2000)
    price = round(base * rnd.uniform(0.9, 1.15), 2)
    hist_avg = round(base * rnd.uniform(0.85, 1.05), 2)
    trend_pct = round((price - hist_avg) / hist_avg * 100, 1)
    trend = "rising" if trend_pct > 3 else "falling" if trend_pct < -3 else "stable"
    demand = rnd.choice(["low", "medium", "high"])
    risk = "high" if trend == "falling" and demand == "low" else "low" if trend == "rising" else "medium"
    return {
        "source": "mock",
        "crop": crop,
        "price_per_quintal": price,
        "historical_avg_price": hist_avg,
        "price_trend": trend,
        "trend_pct": trend_pct,
        "demand": demand,
        "market_risk": risk,
    }


def demo_farm_profile() -> dict:
    return {
        "farm_id": "FARM001",
        "farmer_name": "Murugan S.",
        "location": "Thanjavur, Tamil Nadu, India",
        "area_acres": 5.0,
        "crop": "Paddy",
        "crop_variety": "ADT-45",
        "soil_type": "Loamy",
        "sowing_date": (dt.date.today() - dt.timedelta(days=72)).isoformat(),
        "expected_harvest_date": (dt.date.today() + dt.timedelta(days=45)).isoformat(),
        "irrigation_method": "Canal irrigation",
        "previous_crop": "Paddy",
        "previous_yield": "22 quintals/acre",
        "farming_practices": "Conventional tillage, chemical + organic fertilizer mix",
        "preferred_language": "en",
        "crop_stage": "Flowering",
    }
