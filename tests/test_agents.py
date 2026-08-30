"""Tests: each domain agent returns the documented output schema."""
import uuid

from agents import crop_agent, decision_agent, market_agent, pest_agent, soil_agent, weather_agent
from data.market import get_market_data
from data.satellite import get_satellite_data
from data.weather import get_weather
from database.database import get_session
from database.models import Farm, Farmer
from digital_twin.twin_updater import build_digital_twin


def _twin():
    farm_id = f"FARMAGENT{uuid.uuid4().hex[:8]}"
    with get_session() as session:
        farmer = Farmer(name="Agent Farmer", location="Village Z", preferred_language="en")
        session.add(farmer)
        session.flush()
        farm = Farm(
            id=farm_id, farmer_id=farmer.id, location="Village Z, Tamil Nadu, India", area_acres=4.0,
            crop="Paddy", crop_variety="ADT-45", soil_type="Clay", sowing_date="2026-05-01",
            previous_yield="18 quintals/acre",
        )
        session.add(farm)
        session.flush()
        session.expunge(farm)
    return build_digital_twin(farm)


def test_weather_agent_schema():
    twin = _twin()
    weather_raw = get_weather(twin.farm_id, twin.location, twin.crop_stage)
    result = weather_agent.run(twin, weather_raw)
    for key in ("risk", "rainfall_prediction", "temperature_risk", "recommendation", "confidence", "evidence"):
        assert key in result
    assert result["risk"] in ("low", "medium", "high")


def test_crop_agent_schema():
    twin = _twin()
    satellite_raw = get_satellite_data(twin.farm_id, twin.crop_stage)
    result = crop_agent.run(twin, satellite_raw)
    for key in ("crop_health", "growth_status", "yield_estimate", "recommendation", "confidence", "evidence"):
        assert key in result


def test_soil_agent_labels_estimates():
    twin = _twin()
    weather_raw = get_weather(twin.farm_id, twin.location, twin.crop_stage)
    result = soil_agent.run(twin, weather_raw)
    assert "estimated" in result["estimated_soil_condition"].lower() or result["data_source"] == "estimated"
    assert result["data_source"] == "estimated"
    assert "sensors" in result["disclaimer"].lower()


def test_pest_agent_never_confirms_diagnosis():
    twin = _twin()
    weather_raw = get_weather(twin.farm_id, twin.location, twin.crop_stage)
    result = pest_agent.run(twin, weather_raw)
    assert "not a confirmed diagnosis" in result["safety_note"].lower()
    assert result["pest_risk"] in ("low", "medium", "high")
    assert result["disease_risk"] in ("low", "medium", "high")


def test_market_agent_schema():
    twin = _twin()
    market_raw = get_market_data(twin.farm_id, twin.crop)
    result = market_agent.run(twin, market_raw)
    assert result["market_trend"] in ("rising", "falling", "stable")
    assert 0.0 <= result["confidence"] <= 1.0


def test_decision_agent_combines_outputs():
    twin = _twin()
    weather_raw = get_weather(twin.farm_id, twin.location, twin.crop_stage)
    satellite_raw = get_satellite_data(twin.farm_id, twin.crop_stage)
    market_raw = get_market_data(twin.farm_id, twin.crop)

    outputs = {
        "weather": weather_agent.run(twin, weather_raw),
        "crop": crop_agent.run(twin, satellite_raw),
        "soil": soil_agent.run(twin, weather_raw),
        "pest": pest_agent.run(twin, weather_raw),
        "market": market_agent.run(twin, market_raw),
    }
    decision = decision_agent.run(twin, outputs)
    assert "primary" in decision and "all" in decision
    assert decision["primary"]["priority"] in ("low", "medium", "high")
    assert len(decision["all"]) >= 1
    for candidate in decision["all"]:
        for key in ("priority", "recommendation", "reason", "risk", "expected_benefit", "evidence", "confidence"):
            assert key in candidate
