"""Tests: Farmer creation, Farm creation."""
from database.database import get_session
from database.models import Farm, Farmer


def test_create_farmer():
    with get_session() as session:
        farmer = Farmer(name="Test Farmer", location="Test Village", preferred_language="en")
        session.add(farmer)
        session.flush()
        farmer_id = farmer.id

    with get_session() as session:
        fetched = session.get(Farmer, farmer_id)
        assert fetched is not None
        assert fetched.name == "Test Farmer"


def test_create_farm_linked_to_farmer():
    with get_session() as session:
        farmer = Farmer(name="Farm Owner", location="Village X", preferred_language="ta")
        session.add(farmer)
        session.flush()
        farm = Farm(
            id="FARMTEST01", farmer_id=farmer.id, location="Village X", area_acres=3.5,
            crop="Wheat", crop_variety="HD-2967", soil_type="Loamy", sowing_date="2026-07-01",
        )
        session.add(farm)
        session.flush()
        farmer_id = farmer.id

    with get_session() as session:
        farm = session.get(Farm, "FARMTEST01")
        assert farm is not None
        assert farm.farmer_id == farmer_id
        assert farm.crop == "Wheat"
