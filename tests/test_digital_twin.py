"""Tests: FarmDigitalTwin construction and estimate labeling."""
from database.database import get_session
from database.models import Farm, Farmer
from digital_twin.twin_updater import build_digital_twin


def _make_farm(farm_id: str = "FARMTWIN01") -> Farm:
    with get_session() as session:
        farmer = Farmer(name="Twin Farmer", location="Village Y", preferred_language="en")
        session.add(farmer)
        session.flush()
        farm = Farm(
            id=farm_id, farmer_id=farmer.id, location="Village Y, Tamil Nadu, India", area_acres=5.0,
            crop="Paddy", crop_variety="ADT-45", soil_type="Loamy", sowing_date="2026-06-01",
            previous_yield="20 quintals/acre",
        )
        session.add(farm)
        session.flush()
        session.expunge(farm)
        return farm


def test_build_digital_twin_has_estimated_fields():
    farm = _make_farm("FARMTWIN01")
    twin = build_digital_twin(farm)

    assert twin.farm_id == "FARMTWIN01"
    assert twin.crop == "Paddy"
    assert 0 <= twin.estimated_soil_moisture_pct <= 100
    assert twin.data_source_flags["estimated_soil_moisture_pct"] == "estimated"
    assert twin.data_source_flags["ndvi"] == "simulated"


def test_farm_health_score_in_range():
    farm = _make_farm("FARMTWIN02")
    twin = build_digital_twin(farm)
    assert 0 <= twin.farm_health_score <= 100
