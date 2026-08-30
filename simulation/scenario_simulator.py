"""Future Scenario Simulator ("what-if" engine).

    Scenario -> Modify Variables -> Run Simulation -> Predict Future State
             -> Compare Scenarios -> Recommend Best Option

Uses transparent, explainable prototype models (simple deterministic
formulas over the digital twin's current state) rather than a black-box
predictor - every number can be traced back to an input variable, which
matters for an explainable-AI hackathon demo.
"""
from __future__ import annotations

import copy
from dataclasses import replace

from data.agriculture_knowledge import get_water_need
from digital_twin.farm_model import FarmDigitalTwin

SCENARIOS = {
    "irrigate_now": "Irrigate now",
    "dont_irrigate": "Don't irrigate",
    "rainfall_decrease": "Rainfall decreases 50%",
    "rainfall_increase": "Rainfall increases 50%",
    "temperature_increase": "Temperature increases 3°C",
    "pest_outbreak": "Pest outbreak occurs",
    "delayed_harvest": "Harvest delayed by 2 weeks",
    "price_increase": "Market price increases 15%",
    "price_decrease": "Market price decreases 15%",
}


def run_scenario(twin: FarmDigitalTwin, scenario_key: str) -> dict:
    """Returns a predicted future FarmDigitalTwin-like state + a
    cost/benefit/risk summary for a single scenario."""
    future = copy.deepcopy(twin)
    cost = 0.0
    benefit_note = ""
    water_need = get_water_need(twin.crop)

    if scenario_key == "irrigate_now":
        future.estimated_soil_moisture_pct = min(95.0, future.estimated_soil_moisture_pct + 25)
        future.crop_stress = "low"
        cost = round(water_need * twin.area_acres * 8, 0)  # rough water-cost proxy (₹)
        benefit_note = "Reduces water stress; supports yield stability."

    elif scenario_key == "dont_irrigate":
        future.estimated_soil_moisture_pct = max(5.0, future.estimated_soil_moisture_pct - 20)
        future.crop_stress = "high" if future.estimated_soil_moisture_pct < 30 else "medium"
        cost = 0.0
        benefit_note = "Saves water cost now, but raises water-stress risk."

    elif scenario_key == "rainfall_decrease":
        future.rainfall_mm = round(future.rainfall_mm * 0.5, 1)
        future.estimated_soil_moisture_pct = max(5.0, future.estimated_soil_moisture_pct - 15)
        future.crop_stress = "high" if future.estimated_soil_moisture_pct < 30 else "medium"
        benefit_note = "Elevated water-stress risk; irrigation likely needed."

    elif scenario_key == "rainfall_increase":
        future.rainfall_mm = round(future.rainfall_mm * 1.5, 1)
        future.estimated_soil_moisture_pct = min(95.0, future.estimated_soil_moisture_pct + 15)
        future.crop_stress = "low"
        benefit_note = "Reduced irrigation need; watch for waterlogging on heavy soils."

    elif scenario_key == "temperature_increase":
        future.estimated_soil_moisture_pct = max(5.0, future.estimated_soil_moisture_pct - 10)
        future.crop_stress = "high"
        future.disease_risk = "low" if future.disease_risk == "high" else future.disease_risk
        benefit_note = "Higher heat stress and evapotranspiration; irrigation frequency should increase."

    elif scenario_key == "pest_outbreak":
        future.pest_risk = "high"
        future.disease_risk = "high" if future.disease_risk != "low" else future.disease_risk
        cost = round(twin.area_acres * 1500, 0)  # rough treatment-cost proxy
        benefit_note = "Significant yield-loss risk without timely intervention."

    elif scenario_key == "delayed_harvest":
        future.crop_stage = "Over-mature"
        cost = round(twin.area_acres * 800, 0)
        benefit_note = "Risk of grain shattering / quality loss / weather exposure."

    elif scenario_key == "price_increase":
        benefit_note = "Higher revenue if sold during this window."

    elif scenario_key == "price_decrease":
        benefit_note = "Lower revenue - consider holding stock if storage allows."

    predicted_yield = _adjust_yield(twin.predicted_yield, future.crop_stress, future.pest_risk)
    water_requirement = (
        "High" if future.estimated_soil_moisture_pct < 30 else
        "Moderate" if future.estimated_soil_moisture_pct < 55 else "Low"
    )
    risk = _overall_risk(future)

    return {
        "scenario_key": scenario_key,
        "scenario_name": SCENARIOS.get(scenario_key, scenario_key),
        "crop_health": future.vegetation_health,
        "crop_stress": future.crop_stress,
        "estimated_soil_moisture_pct": future.estimated_soil_moisture_pct,
        "estimated_yield": predicted_yield,
        "water_requirement": water_requirement,
        "pest_risk": future.pest_risk,
        "risk": risk,
        "estimated_cost_inr": cost,
        "benefit_note": benefit_note,
        "farm_health_score": _score(future),
    }


def compare_scenarios(twin: FarmDigitalTwin, scenario_keys: list[str]) -> dict:
    """Runs multiple scenarios and recommends the best option by a simple
    transparent scoring rule: health score minus a cost/risk penalty."""
    results = {key: run_scenario(twin, key) for key in scenario_keys}

    def score(res: dict) -> float:
        risk_penalty = {"low": 0, "medium": 10, "high": 25}[res["risk"]]
        cost_penalty = res["estimated_cost_inr"] / 1000.0
        return res["farm_health_score"] - risk_penalty - cost_penalty

    best_key = max(results, key=lambda k: score(results[k]))
    return {
        "results": results,
        "recommended_scenario": best_key,
        "recommended_scenario_name": SCENARIOS.get(best_key, best_key),
        "scores": {k: round(score(v), 1) for k, v in results.items()},
    }


def _adjust_yield(base_yield_text: str, stress: str, pest_risk: str) -> str:
    import re
    match = re.search(r"([\d.]+)", base_yield_text)
    if not match:
        return base_yield_text
    base = float(match.group(1))
    factor = {"low": 1.0, "medium": 0.9, "high": 0.75}[stress]
    factor *= {"low": 1.0, "medium": 0.93, "high": 0.8}[pest_risk]
    return f"~{round(base * factor, 1)} quintals/acre (estimated)"


def _overall_risk(future: FarmDigitalTwin) -> str:
    scores = [{"low": 0, "medium": 1, "high": 2}[future.crop_stress],
              {"low": 0, "medium": 1, "high": 2}[future.pest_risk],
              {"low": 0, "medium": 1, "high": 2}[future.disease_risk]]
    avg = sum(scores) / len(scores)
    return "high" if avg >= 1.3 else "medium" if avg >= 0.6 else "low"


def _score(future: FarmDigitalTwin) -> int:
    score = 50
    score -= {"low": 0, "medium": 10, "high": 22}[future.crop_stress]
    score -= {"low": 0, "medium": 8, "high": 18}[future.pest_risk]
    score += (future.estimated_soil_moisture_pct - 50) * 0.3
    return int(max(0, min(100, round(score))))
