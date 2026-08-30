"""Soil Agent: there are NO physical soil sensors in this system. Soil
condition is ESTIMATED from farmer input, soil type, crop water needs,
rainfall/weather, and public agronomy reference data. Every output is
clearly labeled as an estimate."""
from __future__ import annotations

from digital_twin.farm_model import FarmDigitalTwin
from services.llm_service import get_llm_service


def run(twin: FarmDigitalTwin, weather_raw: dict) -> dict:
    moisture = twin.estimated_soil_moisture_pct
    evidence = [
        f"Soil type: {twin.soil_type} (farmer-provided)",
        f"Recent rainfall: {weather_raw.get('rainfall_mm', 0)} mm",
        f"Estimated soil moisture: {moisture}% (model estimate, not sensor-measured)",
        f"Crop water requirement reference for {twin.crop}",
    ]

    if moisture < 30:
        condition = "Dry - estimated moisture deficit"
        irrigation_req = "Irrigation recommended soon"
    elif moisture < 55:
        condition = "Adequate but declining"
        irrigation_req = "Monitor; irrigate if no rain in 2-3 days"
    else:
        condition = "Adequate moisture"
        irrigation_req = "No immediate irrigation needed"

    nutrient_risk = twin.nutrient_risk

    mock_reco = {
        "Dry - estimated moisture deficit": "Estimated soil moisture is low - plan irrigation within 1-2 days.",
        "Adequate but declining": "Soil moisture is trending down - keep monitoring rainfall and irrigate if needed.",
        "Adequate moisture": "Estimated soil moisture is currently sufficient.",
    }[condition]

    recommendation = get_llm_service().generate(
        system_prompt="You are a soil/irrigation advisor working from ESTIMATED (non-sensor) soil data. "
                      "Reply in one short, plain sentence and do not claim certainty.",
        user_prompt=f"Estimated soil moisture: {moisture}%, soil type: {twin.soil_type}, crop: {twin.crop}. "
                    f"Give one irrigation recommendation.",
        mock_fallback=mock_reco,
    )

    return {
        "estimated_soil_condition": condition,
        "estimated_moisture_pct": moisture,
        "nutrient_risk": nutrient_risk,
        "irrigation_requirement": irrigation_req,
        "recommendation": recommendation,
        "confidence": 0.6,  # inherently lower - no sensor ground truth
        "evidence": evidence,
        "data_source": "estimated",
        "disclaimer": "No physical soil sensors are used. All values are software-estimated.",
    }
