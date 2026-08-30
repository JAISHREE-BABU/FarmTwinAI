"""Weather Agent: analyzes current weather, forecast, rainfall and crop
stage to assess weather-driven risk."""
from __future__ import annotations

from digital_twin.farm_model import FarmDigitalTwin
from services.llm_service import get_llm_service


def run(twin: FarmDigitalTwin, weather_raw: dict) -> dict:
    rain_prob = weather_raw.get("rain_probability_pct", 0.0)
    temp = weather_raw.get("temperature_c", 30.0)
    extreme = weather_raw.get("extreme_weather_alert", "")

    evidence = [
        f"Current temperature {temp}°C, humidity {weather_raw.get('humidity_pct', 0)}%",
        f"Rain probability {rain_prob}% (next forecast window)",
        f"Crop stage: {twin.crop_stage}",
    ]

    if extreme:
        risk = "high"
        evidence.append(extreme)
    elif rain_prob > 65 or temp > 37:
        risk = "medium"
    else:
        risk = "low"

    rainfall_prediction = (
        "Heavy rain likely" if rain_prob > 70 else
        "Light to moderate rain possible" if rain_prob > 35 else
        "Dry conditions expected"
    )
    temperature_risk = "High heat stress risk" if temp > 36 else "Normal temperature range"

    mock_reco = (
        "Delay irrigation - rain expected soon." if rain_prob > 60 else
        "Monitor forecast; irrigation may be needed if dry conditions continue." if rain_prob > 30 else
        "Low rainfall expected - plan irrigation to avoid moisture stress."
    )
    recommendation = get_llm_service().generate(
        system_prompt="You are an agronomy weather advisor. Reply in one short, plain sentence.",
        user_prompt=f"Crop: {twin.crop}, stage: {twin.crop_stage}, rain probability: {rain_prob}%, "
                    f"temperature: {temp}C. Give one irrigation-relevant recommendation.",
        mock_fallback=mock_reco,
    )

    confidence = 0.85 if weather_raw.get("source") == "live" else 0.7

    return {
        "risk": risk,
        "rainfall_prediction": rainfall_prediction,
        "temperature_risk": temperature_risk,
        "recommendation": recommendation,
        "confidence": confidence,
        "evidence": evidence,
        "data_source": weather_raw.get("source", "mock"),
    }
