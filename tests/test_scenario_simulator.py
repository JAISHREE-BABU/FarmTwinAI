"""Tests: Scenario Simulator (what-if engine)."""
import uuid

from database.database import get_session
from database.models import Farm, Farmer
from digital_twin.twin_updater import build_digital_twin
from simulation.scenario_simulator import SCENARIOS, compare_scenarios, run_scenario


def _twin():
    farm_id = f"FARMSIM{uuid.uuid4().hex[:8]}"
    with get_session() as session:
        farmer = Farmer(name="Sim Farmer", location="Village S", preferred_language="en")
        session.add(farmer)
        session.flush()
        farm = Farm(
            id=farm_id, farmer_id=farmer.id, location="Village S, Tamil Nadu, India", area_acres=2.0,
            crop="Paddy", crop_variety="ADT-45", soil_type="Sandy", sowing_date="2026-06-15",
            previous_yield="19 quintals/acre",
        )
        session.add(farm)
        session.flush()
        session.expunge(farm)
    return build_digital_twin(farm)


def test_all_scenarios_run_without_error():
    twin = _twin()
    for key in SCENARIOS:
        result = run_scenario(twin, key)
        assert result["risk"] in ("low", "medium", "high")
        assert 0 <= result["farm_health_score"] <= 100


def test_irrigate_vs_dont_irrigate_differ():
    twin = _twin()
    irrigate = run_scenario(twin, "irrigate_now")
    dont = run_scenario(twin, "dont_irrigate")
    assert irrigate["estimated_soil_moisture_pct"] > dont["estimated_soil_moisture_pct"]


def test_compare_scenarios_recommends_one_option():
    twin = _twin()
    comparison = compare_scenarios(twin, ["irrigate_now", "dont_irrigate", "pest_outbreak"])
    assert comparison["recommended_scenario"] in comparison["results"]
    assert len(comparison["scores"]) == 3
