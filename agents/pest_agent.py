"""Pest & Disease Agent: analyzes crop, stage, weather and historical
agronomy patterns (plus an optional uploaded crop image, noted but not
diagnostically analyzed in this MVP) to assess pest/disease RISK.

IMPORTANT SAFETY RULE: this agent never claims a confirmed diagnosis. It
only reports elevated risk + preventive guidance, and always recommends
expert/agronomist verification for high-risk cases.
"""
from __future__ import annotations

from data.agriculture_knowledge import get_pest_disease_knowledge
from digital_twin.farm_model import FarmDigitalTwin
from services.llm_service import get_llm_service


def run(twin: FarmDigitalTwin, weather_raw: dict, has_crop_image: bool = False) -> dict:
    kb = get_pest_disease_knowledge(twin.crop, twin.crop_stage)
    humidity = weather_raw.get("humidity_pct", 60)

    evidence = [
        f"Crop: {twin.crop}, stage: {twin.crop_stage}",
        f"Humidity: {humidity}% (high humidity favors fungal disease)",
        f"Historical risk pattern for {twin.crop} at {twin.crop_stage} stage",
    ]
    if has_crop_image:
        evidence.append("Farmer-uploaded crop image noted (visual review recommended - not auto-diagnosed in this prototype)")

    pest_risk = twin.pest_risk
    disease_risk = twin.disease_risk

    causes = []
    if humidity > 75:
        causes.append("High humidity favors fungal disease spread")
    if twin.crop_stress in ("medium", "high"):
        causes.append("Crop stress can increase pest vulnerability")
    if not causes:
        causes.append("Conditions currently within normal range")

    preventive = (
        "Scout the field for early symptoms and consult a local agronomist before applying any chemical treatment."
        if max(pest_risk, disease_risk, key=lambda r: {"low": 0, "medium": 1, "high": 2}[r]) != "low"
        else "Continue routine field monitoring; no urgent action needed."
    )

    mock_reco = (
        f"Possible pests to watch: {', '.join(kb['pests'])}. "
        f"Possible diseases to watch: {', '.join(kb['diseases'])}. {preventive}"
    )
    recommendation = get_llm_service().generate(
        system_prompt="You are a crop-protection advisor. Never confirm a diagnosis - only flag risk and "
                      "recommend field inspection or expert consultation. Reply in one short sentence.",
        user_prompt=f"Crop: {twin.crop}, stage: {twin.crop_stage}, pest risk: {pest_risk}, "
                    f"disease risk: {disease_risk}. Give one preventive recommendation.",
        mock_fallback=mock_reco,
    )

    return {
        "pest_risk": pest_risk,
        "disease_risk": disease_risk,
        "possible_pests": kb["pests"],
        "possible_diseases": kb["diseases"],
        "possible_causes": causes,
        "preventive_action": preventive,
        "recommendation": recommendation,
        "confidence": 0.55,  # never overconfident on health/diagnosis matters
        "evidence": evidence,
        "safety_note": "This is a risk estimate, NOT a confirmed diagnosis. Consult an agricultural expert before treatment.",
        "data_source": "estimated",  # rule-based knowledge, no diagnostic sensor/imagery model
    }
