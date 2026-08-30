"""Adaptive learning: a lightweight, transparent reward-based mechanism
(prototype, not production RL).

    Recommendation -> Farmer Action -> Outcome -> Reward ->
    Update Recommendation Weight -> Improve Future Recommendation

Weights are tracked per (farm, crop, recommendation_type) and persisted in
learning_history. A recommendation type that farmers consistently found
useful/improved gets a higher weight (boosted priority/confidence); one
that was unhelpful/worse gets down-weighted over time.
"""
from __future__ import annotations

from sqlalchemy import select

from database.database import get_session
from database.models import Feedback, LearningHistory, Recommendation

OUTCOME_REWARD = {"improved": 1.0, "no_change": 0.0, "worse": -1.0}
USEFUL_REWARD_BONUS = 0.5

MIN_WEIGHT = 0.4
MAX_WEIGHT = 1.8
LEARNING_RATE = 0.15


def record_feedback_and_learn(farm_id: str, recommendation_id: int, useful: bool, followed: bool, outcome: str) -> float:
    """Stores feedback, computes a reward, updates the rolling weight for
    this (farm, crop, recommendation_type), and returns the new weight."""
    with get_session() as session:
        reco = session.get(Recommendation, recommendation_id)
        if reco is None:
            return 1.0

        session.add(Feedback(
            farm_id=farm_id, recommendation_id=recommendation_id,
            useful=useful, followed=followed, outcome=outcome,
        ))

        reward = OUTCOME_REWARD.get(outcome, 0.0)
        if useful:
            reward += USEFUL_REWARD_BONUS
        else:
            reward -= USEFUL_REWARD_BONUS
        if not followed:
            reward *= 0.3  # can't learn much if advice wasn't tried

        current_weight = get_weight(farm_id, None, reco.recommendation_type, _session=session)
        new_weight = current_weight + LEARNING_RATE * reward
        new_weight = max(MIN_WEIGHT, min(MAX_WEIGHT, new_weight))

        session.add(LearningHistory(
            farm_id=farm_id, crop=_farm_crop(farm_id, session), recommendation_type=reco.recommendation_type,
            reward=reward, new_weight=new_weight,
        ))
        reco.weight = new_weight
        return new_weight


def get_weight(farm_id: str, crop: str | None, recommendation_type: str, _session=None) -> float:
    """Returns the current learned weight (default 1.0) for this
    (farm, recommendation_type) pair, based on the most recent learning
    history entry."""
    def _query(session):
        stmt = (
            select(LearningHistory)
            .where(LearningHistory.farm_id == farm_id, LearningHistory.recommendation_type == recommendation_type)
            .order_by(LearningHistory.created_at.desc())
            .limit(1)
        )
        row = session.execute(stmt).scalar_one_or_none()
        return row.new_weight if row else 1.0

    if _session is not None:
        return _query(_session)
    with get_session() as session:
        return _query(session)


def get_learning_summary(farm_id: str) -> list[dict]:
    """Aggregated view for the Feedback & Learning UI page."""
    with get_session() as session:
        stmt = select(LearningHistory).where(LearningHistory.farm_id == farm_id).order_by(LearningHistory.created_at.desc())
        rows = session.execute(stmt).scalars().all()
        return [
            {
                "recommendation_type": r.recommendation_type,
                "crop": r.crop,
                "reward": r.reward,
                "new_weight": r.new_weight,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]


def _farm_crop(farm_id: str, session) -> str:
    from database.models import Farm
    farm = session.get(Farm, farm_id)
    return farm.crop if farm else ""
