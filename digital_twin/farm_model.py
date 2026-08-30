"""The FarmDigitalTwin dataclass: a plain-Python, in-memory representation
of "the current state of one farm". This is what every AI agent reads and
what the dashboard renders.

IMPORTANT: this system has no physical sensors. Soil moisture, nutrient
status and water requirement are always ESTIMATED or SIMULATED, never
measured — every field that is not ground truth carries a `_source` tag
("real" | "estimated" | "simulated") surfaced in Technical Mode.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class FarmDigitalTwin:
    farm_id: str
    farmer_id: str
    location: str
    area_acres: float
    crop: str
    crop_variety: str
    soil_type: str
    sowing_date: str
    crop_stage: str = "unknown"

    # --- Estimated / simulated agronomic state (NO sensors) ---
    estimated_soil_moisture_pct: float = 0.0
    estimated_nutrient_status: str = "unknown"
    estimated_water_requirement: str = "unknown"

    # --- Weather ---
    weather_state: str = "unknown"
    rainfall_mm: float = 0.0

    # --- Satellite / vegetation ---
    vegetation_health: str = "unknown"
    ndvi: float = 0.0
    crop_stress: str = "low"

    # --- Risk ---
    pest_risk: str = "low"
    disease_risk: str = "low"
    nutrient_risk: str = "low"

    # --- Yield & market ---
    historical_yield: str = "n/a"
    predicted_yield: str = "n/a"
    market_status: str = "n/a"

    # --- Aggregate ---
    farm_health_score: int = 0
    last_updated: str = field(default_factory=lambda: dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).isoformat())

    # field_name -> "real" | "estimated" | "simulated"
    data_source_flags: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return asdict(self)

    def label(self, field_name: str) -> str:
        """Return a human-readable provenance label for a field, e.g.
        'Estimated' / 'Simulated' / 'Live data'."""
        src = self.data_source_flags.get(field_name, "estimated")
        return {"real": "Live data", "estimated": "Estimated", "simulated": "Simulated"}.get(src, "Estimated")
