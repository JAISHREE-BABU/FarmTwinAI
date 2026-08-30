"""Settings page: data-source status (never displays actual key values),
Demo Mode explanation, and app reset."""
from __future__ import annotations

import streamlit as st

import config


def render() -> None:
    st.title("⚙️ Settings")

    st.subheader("🔌 Data Source Status")
    st.caption("API keys are never displayed or logged. Configure them in a local `.env` file (copy from "
               "`.env.example`) - the app works fully in Demo Mode without any keys.")

    rows = [
        ("Weather (OpenWeatherMap free tier)", config.HAS_WEATHER_KEY),
        ("Market (data.gov.in Agmarknet free tier)", config.HAS_MARKET_KEY),
        ("LLM reasoning (OpenAI-compatible free tier)", config.HAS_LLM_KEY),
        ("Satellite/NDVI (Sentinel Hub - optional, not wired in MVP)", config.HAS_SATELLITE_KEY),
    ]
    for label, has_key in rows:
        icon = "🟢 Live-ready" if has_key else "🟡 Demo Mode"
        st.write(f"**{label}:** {icon}")

    if config.FORCE_DEMO_MODE:
        st.info("FORCE_DEMO_MODE=true is set - all live APIs are bypassed intentionally.")

    st.divider()
    st.subheader("🌐 Language & Voice")
    st.write(f"Supported languages: {', '.join(config.SUPPORTED_LANGUAGES.values())}")
    st.write("Text-to-speech uses free gTTS (needs internet) with an offline pyttsx3 fallback; if neither "
             "is available, advice is always shown as text.")

    st.divider()
    st.subheader("🗄️ Database")
    st.write(f"SQLite file: `{config.DB_PATH.name}` (local, no external DB service).")

    st.divider()
    if st.button("🔁 Reset session (keep data)"):
        for key in ("twin", "graph_state", "chat_history"):
            st.session_state[key] = None if key != "chat_history" else []
        st.success("Session state cleared.")
        st.rerun()
