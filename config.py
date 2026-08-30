"""
FarmTwin AI - central configuration.

Loads environment variables (via python-dotenv) and exposes flags that
tell the rest of the app whether "live" API integrations are usable or
whether it should fall back to Demo Mode. No secrets are ever printed,
logged, or hard-coded here.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# ---------------------------------------------------------------------------
# API keys (never printed / logged / displayed anywhere in the app)
# ---------------------------------------------------------------------------
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY", "").strip()
MARKET_API_KEY = os.getenv("MARKET_API_KEY", "").strip()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini").strip()
SENTINEL_HUB_CLIENT_ID = os.getenv("SENTINEL_HUB_CLIENT_ID", "").strip()
SENTINEL_HUB_CLIENT_SECRET = os.getenv("SENTINEL_HUB_CLIENT_SECRET", "").strip()

FORCE_DEMO_MODE = os.getenv("FORCE_DEMO_MODE", "false").strip().lower() in {"1", "true", "yes"}

# ---------------------------------------------------------------------------
# Derived capability flags - used across the data/ and services/ layers to
# decide "Live API -> available? -> yes/no -> live data / mock data"
# ---------------------------------------------------------------------------
HAS_WEATHER_KEY = bool(WEATHER_API_KEY) and not FORCE_DEMO_MODE
HAS_MARKET_KEY = bool(MARKET_API_KEY) and not FORCE_DEMO_MODE
HAS_LLM_KEY = bool(OPENAI_API_KEY) and not FORCE_DEMO_MODE
HAS_SATELLITE_KEY = bool(SENTINEL_HUB_CLIENT_ID and SENTINEL_HUB_CLIENT_SECRET) and not FORCE_DEMO_MODE

# ---------------------------------------------------------------------------
# App-wide constants
# ---------------------------------------------------------------------------
APP_NAME = "FarmTwin AI"
APP_TAGLINE = "AI-Powered Digital Twin for Personalized Agriculture"

DATA_DIR = BASE_DIR / "data_samples"
# FARMTWIN_DB_PATH lets tests point at an isolated throwaway database
# instead of the real app database.
DB_PATH = Path(os.getenv("FARMTWIN_DB_PATH", str(BASE_DIR / "farmtwin.db")))
DB_URL = f"sqlite:///{DB_PATH.as_posix()}"

SUPPORTED_LANGUAGES = {
    "en": "English",
    "ta": "Tamil (தமிழ்)",
    "hi": "Hindi (हिन्दी)",
}

DEMO_FARM_ID = "FARM001"

RISK_LEVELS = ["low", "medium", "high"]

# Network timeouts for any outbound (free-tier) API call
HTTP_TIMEOUT_SECONDS = 8
