"""Shared helpers for every ui/ page: fetching the current farm/twin from
session state + DB, rendering risk badges, and translating farmer-facing
text into the selected language."""
from __future__ import annotations

import streamlit as st

from database.database import get_session
from database.models import Farm, Farmer
from digital_twin.farm_model import FarmDigitalTwin
from digital_twin.twin_updater import build_digital_twin_with_raw, generate_alerts
from services.translation_service import translate

RISK_CLASS = {"low": "risk-low", "medium": "risk-medium", "high": "risk-high"}


def get_current_farm() -> Farm | None:
    farm_id = st.session_state.get("farm_id")
    if not farm_id:
        return None
    with get_session() as session:
        farm = session.get(Farm, farm_id)
        if farm:
            session.expunge(farm)
        return farm


def get_current_farmer() -> Farmer | None:
    farmer_id = st.session_state.get("farmer_id")
    if not farmer_id:
        return None
    with get_session() as session:
        farmer = session.get(Farmer, farmer_id)
        if farmer:
            session.expunge(farmer)
        return farmer


def ensure_twin(force_refresh: bool = False) -> FarmDigitalTwin | None:
    """Returns the cached digital twin for the current farm, building
    (and persisting a snapshot + alerts) if missing or force_refresh."""
    farm = get_current_farm()
    if farm is None:
        return None
    if st.session_state.get("twin") is not None and not force_refresh:
        return st.session_state["twin"]

    twin, weather_raw, satellite_raw, market_raw = build_digital_twin_with_raw(farm)
    generate_alerts(twin, weather_raw, market_raw)
    st.session_state["twin"] = twin
    st.session_state["last_weather_raw"] = weather_raw
    st.session_state["last_satellite_raw"] = satellite_raw
    st.session_state["last_market_raw"] = market_raw
    st.session_state["graph_state"] = None  # invalidate cached agent run
    return twin


def t(text: str) -> str:
    """Shortcut: translate `text` into the currently selected language."""
    return translate(text, st.session_state.get("language", "en"))


def risk_badge(level: str) -> str:
    level = (level or "low").lower()
    cls = RISK_CLASS.get(level, "risk-low")
    return f'<span class="risk-badge {cls}">{level.upper()}</span>'


def source_tag(source: str) -> str:
    label = {"real": "LIVE", "live": "LIVE", "estimated": "ESTIMATED", "simulated": "SIMULATED",
              "mock": "DEMO", "historical_csv": "HISTORICAL"}.get((source or "").lower(), "DEMO")
    return f'<span class="source-tag">{label}</span>'


def technical_mode() -> bool:
    return st.session_state.get("ui_mode") == "Technical Mode"
