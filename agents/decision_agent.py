"""Decision Agent: the central reasoning agent. Combines every domain
agent's output, resolves conflicts, prioritizes, and produces the final
explainable recommendation(s) shown to the farmer.
"""
from __future__ import annotations

from digital_twin.farm_model import FarmDigitalTwin
from learning.adaptive_learning import get_weight

_RISK_SCORE = {"low": 0, "medium": 1, "high": 2}
_PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def run(twin: FarmDigitalTwin, agent_outputs: dict) -> dict:
    """`agent_outputs` = {"weather": {...}, "crop": {...}, "soil": {...},
    "pest": {...}, "market": {...}} - the raw dicts returned by each agent.

    Returns {"primary": {...}, "all": [...], "conflicts": [...]} where each
    recommendation item follows the spec's Decision Agent schema.
    """
    candidates = []

    weather = agent_outputs.get("weather", {})
    soil = agent_outputs.get("soil", {})
    crop = agent_outputs.get("crop", {})
    pest = agent_outputs.get("pest", {})
    market = agent_outputs.get("market", {})

    # --- Irrigation candidate (weather + soil) ---
    if soil.get("irrigation_requirement", "").lower().startswith("irrigation") or \
       "irrigate" in soil.get("irrigation_requirement", "").lower():
        candidates.append(_build_candidate(
            rec_type="irrigation", priority="high",
            recommendation="Consider irrigation soon.",
            reason="Estimated soil moisture is declining and rainfall probability is low.",
            risk="Water stress",
            expected_benefit="Reduce water stress and protect yield",
            evidence=["Weather forecast", "Crop stage", "Estimated soil moisture"],
            base_confidence=min(weather.get("confidence", 0.7), soil.get("confidence", 0.6)),
        ))
    elif "monitor" in soil.get("irrigation_requirement", "").lower():
        candidates.append(_build_candidate(
            rec_type="irrigation", priority="medium",
            recommendation="Monitor soil moisture; irrigate if no rain within 2-3 days.",
            reason="Estimated soil moisture is moderate and trending down.",
            risk="Possible future water stress",
            expected_benefit="Avoid unnecessary irrigation while staying ahead of moisture stress",
            evidence=["Weather forecast", "Estimated soil moisture"],
            base_confidence=soil.get("confidence", 0.6),
        ))

    # --- Crop health candidate ---
    if crop.get("crop_health") in ("Moderate", "Weak"):
        candidates.append(_build_candidate(
            rec_type="crop_health", priority="high" if crop.get("crop_health") == "Weak" else "medium",
            recommendation=crop.get("recommendation", "Inspect crop growth closely."),
            reason=f"Vegetation health is '{crop.get('crop_health')}' with {crop.get('stress')} stress detected.",
            risk="Below-target growth / yield loss",
            expected_benefit="Early correction can recover crop growth trajectory",
            evidence=["NDVI (simulated)", "Growth trend", "Crop stage"],
            base_confidence=crop.get("confidence", 0.65),
        ))

    # --- Pest/disease candidate ---
    max_bio_risk = max(pest.get("pest_risk", "low"), pest.get("disease_risk", "low"), key=lambda r: _RISK_SCORE[r])
    if max_bio_risk != "low":
        candidates.append(_build_candidate(
            rec_type="pest_disease", priority="high" if max_bio_risk == "high" else "medium",
            recommendation=pest.get("preventive_action", "Inspect field for pest/disease symptoms."),
            reason=f"Pest risk is {pest.get('pest_risk')}, disease risk is {pest.get('disease_risk')}.",
            risk="Pest/disease damage",
            expected_benefit="Early intervention limits crop loss",
            evidence=["Weather (humidity)", "Crop stage", "Historical pest/disease pattern"],
            base_confidence=pest.get("confidence", 0.55),
            extra_note=pest.get("safety_note"),
        ))

    # --- Market candidate ---
    if market.get("market_trend") in ("rising", "falling"):
        candidates.append(_build_candidate(
            rec_type="market", priority="medium",
            recommendation=market.get("recommendation", "Review current market price before selling."),
            reason=f"Market price trend is currently '{market.get('market_trend')}'.",
            risk=market.get("market_risk", "medium"),
            expected_benefit="Better-timed sale can improve income",
            evidence=["Current price", "Historical average price", "Demand"],
            base_confidence=market.get("confidence", 0.65),
        ))

    if not candidates:
        candidates.append(_build_candidate(
            rec_type="general", priority="low",
            recommendation="No urgent action needed - continue routine monitoring.",
            reason="All monitored risk factors are currently within normal range.",
            risk="None significant",
            expected_benefit="Maintain current healthy trajectory",
            evidence=["Weather", "Crop health", "Soil estimate", "Pest/disease risk", "Market"],
            base_confidence=0.75,
        ))

    candidates.sort(key=lambda c: (_PRIORITY_ORDER[c["priority"]], -c["confidence"]))

    conflicts = _detect_conflicts(candidates)

    return {"primary": candidates[0], "all": candidates, "conflicts": conflicts}


def _build_candidate(*, rec_type, priority, recommendation, reason, risk, expected_benefit, evidence,
                      base_confidence, extra_note=None) -> dict:
    # Adaptive-learning weight is applied later, per-farm, via apply_learning_weights()
    confidence = round(min(0.98, max(0.15, base_confidence)), 2)
    item = {
        "priority": priority,
        "recommendation_type": rec_type,
        "recommendation": recommendation,
        "reason": reason,
        "risk": risk,
        "expected_benefit": expected_benefit,
        "evidence": evidence,
        "confidence": confidence,
    }
    if extra_note:
        item["safety_note"] = extra_note
    return item


def apply_learning_weights(farm_id: str, candidates: list[dict]) -> list[dict]:
    """Applies the adaptively-learned per-type weight to each candidate's
    confidence and re-sorts. Called by the UI/graph layer once farm_id is
    known (kept separate from `run()` so agents stay pure/testable)."""
    for c in candidates:
        w = get_weight(farm_id, None, c["recommendation_type"])
        c["confidence"] = round(min(0.98, max(0.1, c["confidence"] * w)), 2)
        c["learned_weight"] = round(w, 2)
    candidates.sort(key=lambda c: (_PRIORITY_ORDER[c["priority"]], -c["confidence"]))
    return candidates


def _detect_conflicts(candidates: list[dict]) -> list[str]:
    conflicts = []
    types = {c["recommendation_type"] for c in candidates}
    if "irrigation" in types and any(c["recommendation_type"] == "irrigation" and "monitor" in c["recommendation"].lower() for c in candidates):
        pass  # single-type, no cross conflict
    if "market" in types and any(c["risk"] == "high" for c in candidates if c["recommendation_type"] != "market"):
        conflicts.append("Selling decisions may conflict with active agronomic risks - prioritize crop protection first.")
    return conflicts
