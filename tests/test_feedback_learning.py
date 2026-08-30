"""Tests: Feedback storage and Adaptive Learning weight updates."""
import uuid

from database.database import get_session
from database.models import Farm, Farmer, Recommendation
from learning.adaptive_learning import get_weight, record_feedback_and_learn


def _farm_and_recommendation():
    farm_id = f"FARMLEARN{uuid.uuid4().hex[:8]}"
    with get_session() as session:
        farmer = Farmer(name="Learn Farmer", location="Village L", preferred_language="en")
        session.add(farmer)
        session.flush()
        farm = Farm(
            id=farm_id, farmer_id=farmer.id, location="Village L", area_acres=3.0,
            crop="Paddy", crop_variety="", soil_type="Loamy", sowing_date="2026-06-01",
        )
        session.add(farm)
        session.flush()

        reco = Recommendation(
            farm_id=farm.id, priority="high", recommendation_type="irrigation",
            recommendation_text="Consider irrigation soon.", reason="Test reason", risk="Water stress",
            expected_benefit="Reduce stress", evidence_json="[]", confidence=0.8,
        )
        session.add(reco)
        session.flush()
        return farm.id, reco.id


def test_default_weight_is_one():
    weight = get_weight("FARM_NOHISTORY", None, "irrigation")
    assert weight == 1.0


def test_positive_feedback_increases_weight():
    farm_id, reco_id = _farm_and_recommendation()
    before = get_weight(farm_id, None, "irrigation")
    new_weight = record_feedback_and_learn(farm_id, reco_id, useful=True, followed=True, outcome="improved")
    assert new_weight > before


def test_negative_feedback_decreases_weight():
    farm_id, reco_id = _farm_and_recommendation()
    record_feedback_and_learn(farm_id, reco_id, useful=True, followed=True, outcome="improved")
    weight_after_positive = get_weight(farm_id, None, "irrigation")
    new_weight = record_feedback_and_learn(farm_id, reco_id, useful=False, followed=True, outcome="worse")
    assert new_weight < weight_after_positive


def test_feedback_is_persisted():
    from database.models import Feedback
    from sqlalchemy import select

    farm_id, reco_id = _farm_and_recommendation()
    record_feedback_and_learn(farm_id, reco_id, useful=True, followed=False, outcome="no_change")
    with get_session() as session:
        rows = session.execute(select(Feedback).where(Feedback.farm_id == farm_id)).scalars().all()
        assert len(rows) == 1
        assert rows[0].outcome == "no_change"
