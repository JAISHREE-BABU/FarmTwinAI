"""Crop Agent: analyzes crop, stage, NDVI, vegetation health and historical
growth to assess crop health and estimate yield."""
from __future__ import annotations

from digital_twin.farm_model import FarmDigitalTwin
from services.llm_service import get_llm_service


def run(twin: FarmDigitalTwin, satellite_raw: dict) -> dict:
    ndvi = satellite_raw.get("ndvi", twin.ndvi)
    health = satellite_raw.get("vegetation_health", twin.vegetation_health)
    trend = satellite_raw.get("growth_trend", "Stable")
    stress = satellite_raw.get("crop_stress", twin.crop_stress)

    evidence = [
        f"NDVI (simulated) = {ndvi}",
        f"Vegetation health: {health}",
        f"Growth trend: {trend}",
        f"Crop stage: {twin.crop_stage}",
    ]

    growth_status = (
        "On track" if health == "Healthy" else
        "Below expected level" if health == "Moderate" else
        "Significantly below expected level"
    )

    mock_reco = {
        "Healthy": "Crop is progressing well - maintain current practices.",
        "Moderate": "Growth is moderate - check nutrient and water status closely.",
        "Weak": "Growth is weak - inspect field for stress causes (water, nutrient, pest) soon.",
    }.get(health, "Continue monitoring crop growth.")

    recommendation = get_llm_service().generate(
        system_prompt="You are a crop-growth advisor. Reply in one short, plain sentence.",
        user_prompt=f"Crop: {twin.crop}, stage: {twin.crop_stage}, NDVI: {ndvi}, health: {health}, "
                    f"stress: {stress}. Give one growth-management recommendation.",
        mock_fallback=mock_reco,
    )

    confidence = 0.65 if satellite_raw.get("source") == "simulated" else 0.9

    return {
        "crop_health": health,
        "growth_status": growth_status,
        "stress": stress,
        "yield_estimate": twin.predicted_yield,
        "recommendation": recommendation,
        "confidence": confidence,
        "evidence": evidence,
        "data_source": satellite_raw.get("source", "simulated"),
    }
