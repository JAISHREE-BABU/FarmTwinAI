"""Builds/refreshes a FarmDigitalTwin from the farm profile + the data
layer (weather, satellite, market, agriculture knowledge), and persists a
snapshot to the database. This is the "DATA COLLECTION -> FARM DIGITAL
TWIN" step of the core workflow.
"""
from __future__ import annotations

import datetime as dt

from data.agriculture_knowledge import (
    get_soil_holding_factor,
    get_water_need,
    infer_crop_stage,
)
from data.market import get_market_data
from data.satellite import get_satellite_data
from data.weather import get_weather
from database.database import get_session, to_json
from database.models import Alert, DigitalTwinState, Farm, MarketData, SatelliteData, WeatherData
from digital_twin.farm_model import FarmDigitalTwin


def build_digital_twin(farm: Farm) -> FarmDigitalTwin:
    """Pulls fresh data from every provider and assembles a complete
    FarmDigitalTwin (persists a snapshot + raw provider readings)."""
    twin, _weather, _satellite, _market = build_digital_twin_with_raw(farm)
    return twin


def build_digital_twin_with_raw(farm: Farm) -> tuple[FarmDigitalTwin, dict, dict, dict]:
    """Same as build_digital_twin() but also returns the raw
    weather/satellite/market provider dicts, e.g. for alert generation."""
    stage = infer_crop_stage(farm.crop, farm.sowing_date, dt.date.today())

    weather = get_weather(farm.id, farm.location, stage)
    satellite = get_satellite_data(farm.id, stage)
    market = get_market_data(farm.id, farm.crop)

    # --- Estimate soil moisture (NO sensors - transparent heuristic) ---
    holding = get_soil_holding_factor(farm.soil_type)
    rain_prob = weather["rain_probability_pct"]
    # crude water-balance heuristic: recent rainfall + holding capacity
    # minus evapotranspiration proxy (temperature).
    moisture = 40 + weather["rainfall_mm"] * 3 + holding * 20 - max(0, weather["temperature_c"] - 28) * 1.5
    moisture = round(max(5.0, min(95.0, moisture)), 1)

    daily_need = get_water_need(farm.crop)
    if moisture < 30:
        water_requirement = f"High - approx. {daily_need} mm/day recommended soon"
        nutrient_risk = "medium"
    elif moisture < 55:
        water_requirement = f"Moderate - approx. {daily_need * 0.6:.1f} mm/day"
        nutrient_risk = "low"
    else:
        water_requirement = "Low - soil moisture currently adequate"
        nutrient_risk = "low"

    pest_risk = "medium" if satellite["crop_stress"] in ("medium", "high") else "low"
    if rain_prob > 70 and weather["humidity_pct"] > 75:
        pest_risk = "high"
    disease_risk = "high" if (weather["humidity_pct"] > 80 and satellite["crop_stress"] != "low") else (
        "medium" if weather["humidity_pct"] > 65 else "low")

    predicted_yield = _estimate_yield(farm.crop, satellite["ndvi"], satellite["crop_stress"])

    health_score = _compute_farm_health_score(
        ndvi=satellite["ndvi"], crop_stress=satellite["crop_stress"],
        pest_risk=pest_risk, disease_risk=disease_risk,
        moisture=moisture, market_risk=market["market_risk"],
    )

    source_flags = {
        "estimated_soil_moisture_pct": "estimated",
        "estimated_nutrient_status": "estimated",
        "estimated_water_requirement": "estimated",
        "weather_state": weather["source"],
        "ndvi": satellite["source"],
        "vegetation_health": satellite["source"],
        "market_status": market["source"],
        "predicted_yield": "estimated",
        "farm_health_score": "estimated",
    }

    twin = FarmDigitalTwin(
        farm_id=farm.id,
        farmer_id=farm.farmer_id,
        location=farm.location,
        area_acres=farm.area_acres,
        crop=farm.crop,
        crop_variety=farm.crop_variety,
        soil_type=farm.soil_type,
        sowing_date=farm.sowing_date,
        crop_stage=stage.title(),
        estimated_soil_moisture_pct=moisture,
        estimated_nutrient_status="Adequate" if nutrient_risk == "low" else "Watch - possible deficiency",
        estimated_water_requirement=water_requirement,
        weather_state=f"{weather['temperature_c']}°C, {weather['humidity_pct']}% humidity",
        rainfall_mm=weather["rainfall_mm"],
        vegetation_health=satellite["vegetation_health"],
        ndvi=satellite["ndvi"],
        crop_stress=satellite["crop_stress"],
        pest_risk=pest_risk,
        disease_risk=disease_risk,
        nutrient_risk=nutrient_risk,
        historical_yield=farm.previous_yield or "n/a",
        predicted_yield=predicted_yield,
        market_status=f"₹{market['price_per_quintal']:.0f}/quintal ({market['price_trend']})",
        farm_health_score=health_score,
        data_source_flags=source_flags,
    )

    _persist_snapshot(farm.id, twin, weather, satellite, market)
    return twin, weather, satellite, market


def generate_alerts(twin: FarmDigitalTwin, weather_raw: dict, market_raw: dict) -> list[dict]:
    """Proactively generates prioritized alerts from the current twin
    state and persists genuinely new ones (de-duplicated per day+category)."""
    candidates = []

    if weather_raw.get("extreme_weather_alert"):
        candidates.append(("high", "weather", f"⚠️ {weather_raw['extreme_weather_alert']}"))
    if twin.crop_stress == "high":
        candidates.append(("high", "crop", "🌱 Crop growth appears below expected level."))
    elif twin.crop_stress == "medium":
        candidates.append(("medium", "crop", "🌱 Crop growth is slightly below expected level."))
    if twin.pest_risk == "high":
        candidates.append(("high", "pest", "🐛 Pest risk is increasing."))
    elif twin.pest_risk == "medium":
        candidates.append(("medium", "pest", "🐛 Pest risk is moderate - keep monitoring."))
    if twin.disease_risk == "high":
        candidates.append(("high", "disease", "🦠 Disease risk is elevated for current weather conditions."))
    if market_raw.get("price_trend") == "rising":
        candidates.append(("medium", "market", "💰 Market price has increased."))
    elif market_raw.get("price_trend") == "falling":
        candidates.append(("medium", "market", "💰 Market price has decreased."))
    if twin.estimated_soil_moisture_pct < 25:
        candidates.append(("high", "irrigation", "💧 Estimated soil moisture is very low - irrigation may be urgent."))

    with get_session() as session:
        today = dt.date.today().isoformat()
        existing = {
            (a.category, a.message)
            for a in session.query(Alert).filter(Alert.farm_id == twin.farm_id).all()
            if a.created_at.date().isoformat() == today
        }
        created = []
        for priority, category, message in candidates:
            if (category, message) in existing:
                continue
            alert = Alert(farm_id=twin.farm_id, priority=priority, category=category, message=message)
            session.add(alert)
            created.append({"priority": priority, "category": category, "message": message})
        return created


def _estimate_yield(crop: str, ndvi: float, stress: str) -> str:
    base_yield = {"paddy": 24, "rice": 24, "wheat": 20, "cotton": 8, "maize": 26,
                  "groundnut": 12, "tomato": 180, "onion": 140}.get(crop.lower(), 20)
    factor = 0.7 + ndvi * 0.5
    if stress == "high":
        factor *= 0.85
    est = round(base_yield * factor, 1)
    return f"~{est} quintals/acre (estimated)"


def _compute_farm_health_score(*, ndvi, crop_stress, pest_risk, disease_risk, moisture, market_risk) -> int:
    score = 50
    score += (ndvi - 0.5) * 60
    score -= {"low": 0, "medium": 8, "high": 18}[crop_stress]
    score -= {"low": 0, "medium": 6, "high": 14}[pest_risk]
    score -= {"low": 0, "medium": 6, "high": 14}[disease_risk]
    score += (moisture - 50) * 0.2
    score -= {"low": 0, "medium": 4, "high": 8}[market_risk]
    return int(max(0, min(100, round(score))))


def _persist_snapshot(farm_id: str, twin: FarmDigitalTwin, weather: dict, satellite: dict, market: dict) -> None:
    with get_session() as session:
        session.add(DigitalTwinState(
            farm_id=farm_id, crop_stage=twin.crop_stage,
            estimated_soil_moisture_pct=twin.estimated_soil_moisture_pct,
            weather_state=twin.weather_state, rainfall_mm=twin.rainfall_mm,
            vegetation_health=twin.vegetation_health, ndvi=twin.ndvi, crop_stress=twin.crop_stress,
            pest_risk=twin.pest_risk, disease_risk=twin.disease_risk, nutrient_risk=twin.nutrient_risk,
            water_requirement=twin.estimated_water_requirement,
            historical_yield=twin.historical_yield, predicted_yield=twin.predicted_yield,
            market_status=twin.market_status, farm_health_score=twin.farm_health_score,
            data_source_flags=to_json(twin.data_source_flags),
        ))
        session.add(WeatherData(
            farm_id=farm_id, source=weather["source"], temperature_c=weather["temperature_c"],
            humidity_pct=weather["humidity_pct"], rainfall_mm=weather["rainfall_mm"],
            rain_probability_pct=weather["rain_probability_pct"], wind_kph=weather["wind_kph"],
            forecast_json=to_json(weather["forecast"]), extreme_weather_alert=weather["extreme_weather_alert"],
        ))
        session.add(SatelliteData(
            farm_id=farm_id, source=satellite["source"], ndvi=satellite["ndvi"],
            vegetation_health=satellite["vegetation_health"], growth_trend=satellite["growth_trend"],
            crop_stress=satellite["crop_stress"],
        ))
        session.add(MarketData(
            farm_id=farm_id, source=market["source"], crop=market["crop"],
            price_per_quintal=market["price_per_quintal"], historical_avg_price=market["historical_avg_price"],
            price_trend=market["price_trend"], demand=market["demand"], market_risk=market["market_risk"],
        ))
