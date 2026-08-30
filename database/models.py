"""SQLAlchemy ORM models for every persisted entity in FarmTwin AI.

All "estimated" / "simulated" fields are named explicitly so the UI can
label them honestly (this system has NO physical sensors).
"""
from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def _uid() -> str:
    return uuid.uuid4().hex[:12]


class Base(DeclarativeBase):
    pass


class Farmer(Base):
    __tablename__ = "farmers"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uid)
    name: Mapped[str] = mapped_column(String(120))
    location: Mapped[str] = mapped_column(String(200))
    preferred_language: Mapped[str] = mapped_column(String(8), default="en")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)

    farms: Mapped[list["Farm"]] = relationship(back_populates="farmer", cascade="all, delete-orphan")


class Farm(Base):
    __tablename__ = "farms"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)  # e.g. FARM001
    farmer_id: Mapped[str] = mapped_column(ForeignKey("farmers.id"))
    location: Mapped[str] = mapped_column(String(200))
    area_acres: Mapped[float] = mapped_column(Float)
    crop: Mapped[str] = mapped_column(String(80))
    crop_variety: Mapped[str] = mapped_column(String(120), default="")
    soil_type: Mapped[str] = mapped_column(String(80))
    sowing_date: Mapped[str] = mapped_column(String(20))
    expected_harvest_date: Mapped[str] = mapped_column(String(20), default="")
    irrigation_method: Mapped[str] = mapped_column(String(80), default="")
    previous_crop: Mapped[str] = mapped_column(String(80), default="")
    previous_yield: Mapped[str] = mapped_column(String(80), default="")
    farming_practices: Mapped[str] = mapped_column(Text, default="")
    crop_image_path: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)

    farmer: Mapped["Farmer"] = relationship(back_populates="farms")


class DigitalTwinState(Base):
    """A time-stamped snapshot of the FarmDigitalTwin. Estimated / simulated
    fields are explicitly flagged via *_is_estimated booleans."""

    __tablename__ = "digital_twin_states"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farm_id: Mapped[str] = mapped_column(ForeignKey("farms.id"))

    crop_stage: Mapped[str] = mapped_column(String(60), default="")
    estimated_soil_moisture_pct: Mapped[float] = mapped_column(Float, default=0.0)
    weather_state: Mapped[str] = mapped_column(String(60), default="")
    rainfall_mm: Mapped[float] = mapped_column(Float, default=0.0)
    vegetation_health: Mapped[str] = mapped_column(String(40), default="")
    ndvi: Mapped[float] = mapped_column(Float, default=0.0)
    crop_stress: Mapped[str] = mapped_column(String(40), default="low")
    pest_risk: Mapped[str] = mapped_column(String(20), default="low")
    disease_risk: Mapped[str] = mapped_column(String(20), default="low")
    nutrient_risk: Mapped[str] = mapped_column(String(20), default="low")
    water_requirement: Mapped[str] = mapped_column(String(40), default="")
    historical_yield: Mapped[str] = mapped_column(String(80), default="")
    predicted_yield: Mapped[str] = mapped_column(String(80), default="")
    market_status: Mapped[str] = mapped_column(String(120), default="")
    farm_health_score: Mapped[int] = mapped_column(Integer, default=0)

    data_source_flags: Mapped[str] = mapped_column(Text, default="{}")  # JSON: field -> real/estimated/simulated
    last_updated: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)


class WeatherData(Base):
    __tablename__ = "weather_data"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farm_id: Mapped[str] = mapped_column(ForeignKey("farms.id"))
    source: Mapped[str] = mapped_column(String(20), default="mock")  # live | mock
    temperature_c: Mapped[float] = mapped_column(Float, default=0.0)
    humidity_pct: Mapped[float] = mapped_column(Float, default=0.0)
    rainfall_mm: Mapped[float] = mapped_column(Float, default=0.0)
    rain_probability_pct: Mapped[float] = mapped_column(Float, default=0.0)
    wind_kph: Mapped[float] = mapped_column(Float, default=0.0)
    forecast_json: Mapped[str] = mapped_column(Text, default="[]")
    extreme_weather_alert: Mapped[str] = mapped_column(String(200), default="")
    fetched_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)


class SatelliteData(Base):
    __tablename__ = "satellite_data"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farm_id: Mapped[str] = mapped_column(ForeignKey("farms.id"))
    source: Mapped[str] = mapped_column(String(20), default="simulated")  # live | simulated
    ndvi: Mapped[float] = mapped_column(Float, default=0.0)
    vegetation_health: Mapped[str] = mapped_column(String(40), default="")
    growth_trend: Mapped[str] = mapped_column(String(40), default="")
    crop_stress: Mapped[str] = mapped_column(String(40), default="low")
    fetched_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)


class MarketData(Base):
    __tablename__ = "market_data"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farm_id: Mapped[str] = mapped_column(ForeignKey("farms.id"))
    source: Mapped[str] = mapped_column(String(20), default="mock")  # live | mock
    crop: Mapped[str] = mapped_column(String(80))
    price_per_quintal: Mapped[float] = mapped_column(Float, default=0.0)
    historical_avg_price: Mapped[float] = mapped_column(Float, default=0.0)
    price_trend: Mapped[str] = mapped_column(String(20), default="stable")
    demand: Mapped[str] = mapped_column(String(20), default="medium")
    market_risk: Mapped[str] = mapped_column(String(20), default="low")
    fetched_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)


class AgentResult(Base):
    __tablename__ = "agent_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farm_id: Mapped[str] = mapped_column(ForeignKey("farms.id"))
    agent_name: Mapped[str] = mapped_column(String(40))
    result_json: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)


class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farm_id: Mapped[str] = mapped_column(ForeignKey("farms.id"))
    priority: Mapped[str] = mapped_column(String(20), default="medium")
    recommendation_type: Mapped[str] = mapped_column(String(40), default="general")
    recommendation_text: Mapped[str] = mapped_column(Text)
    reason: Mapped[str] = mapped_column(Text)
    risk: Mapped[str] = mapped_column(String(120), default="")
    expected_benefit: Mapped[str] = mapped_column(String(200), default="")
    evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    weight: Mapped[float] = mapped_column(Float, default=1.0)  # adjusted by adaptive learning
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)


class ScenarioResult(Base):
    __tablename__ = "scenario_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farm_id: Mapped[str] = mapped_column(ForeignKey("farms.id"))
    scenario_name: Mapped[str] = mapped_column(String(80))
    inputs_json: Mapped[str] = mapped_column(Text, default="{}")
    result_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)


class Feedback(Base):
    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farm_id: Mapped[str] = mapped_column(ForeignKey("farms.id"))
    recommendation_id: Mapped[int] = mapped_column(ForeignKey("recommendations.id"))
    useful: Mapped[bool] = mapped_column(Boolean, default=True)
    followed: Mapped[bool] = mapped_column(Boolean, default=False)
    outcome: Mapped[str] = mapped_column(String(20), default="no_change")  # improved|no_change|worse
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)


class LearningHistory(Base):
    __tablename__ = "learning_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farm_id: Mapped[str] = mapped_column(ForeignKey("farms.id"))
    crop: Mapped[str] = mapped_column(String(80))
    recommendation_type: Mapped[str] = mapped_column(String(40))
    reward: Mapped[float] = mapped_column(Float, default=0.0)
    new_weight: Mapped[float] = mapped_column(Float, default=1.0)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farm_id: Mapped[str] = mapped_column(ForeignKey("farms.id"))
    priority: Mapped[str] = mapped_column(String(20), default="low")  # high|medium|low
    category: Mapped[str] = mapped_column(String(40), default="general")
    message: Mapped[str] = mapped_column(Text)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)
