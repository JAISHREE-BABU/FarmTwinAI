"""FarmTwin AI - Streamlit entry point.

Sidebar navigation wires together every page in ui/. All state (current
farmer, current farm, language, Farmer/Technical mode, cached digital
twin + agent results) lives in st.session_state so pages can share it
without re-querying the database on every widget interaction.
"""
from __future__ import annotations

import streamlit as st

import config
from database.database import init_db
from ui import (
    agents as ui_agents,
    alerts as ui_alerts,
    chatbot as ui_chatbot,
    dashboard as ui_dashboard,
    digital_twin as ui_digital_twin,
    farm_profile as ui_farm_profile,
    feedback as ui_feedback,
    recommendations as ui_recommendations,
    scenarios as ui_scenarios,
    settings as ui_settings,
)

st.set_page_config(
    page_title=f"{config.APP_NAME} - {config.APP_TAGLINE}",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()

# ---------------------------------------------------------------------------
# Session defaults
# ---------------------------------------------------------------------------
_DEFAULTS = {
    "farmer_id": None,
    "farm_id": None,
    "language": "en",
    "ui_mode": "Farmer Mode",
    "twin": None,
    "graph_state": None,
    "chat_history": [],
}
for key, val in _DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = val

# ---------------------------------------------------------------------------
# Global styling - clean, modern, agriculture-focused
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    .stApp { background-color: #F7FAF7; }
    section[data-testid="stSidebar"] { background-color: #12331B; }
    section[data-testid="stSidebar"] * { color: #F1F7F1 !important; }
    div[data-testid="stMetric"] {
        background: #FFFFFF; border-radius: 12px; padding: 14px 16px;
        border: 1px solid #E1EAE1; box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }
    .farmtwin-card {
        background:#FFFFFF; border:1px solid #E1EAE1; border-radius:14px;
        padding:18px 20px; margin-bottom:14px; box-shadow:0 1px 4px rgba(0,0,0,0.05);
    }
    .risk-badge {
        display:inline-block; padding:3px 12px; border-radius:999px;
        font-size:0.78rem; font-weight:600; letter-spacing:.02em;
    }
    .risk-low { background:#E4F5E9; color:#1E7A3E; }
    .risk-medium { background:#FFF3D6; color:#966400; }
    .risk-high { background:#FDE2E1; color:#B3261E; }
    .source-tag {
        display:inline-block; padding:2px 9px; border-radius:6px; font-size:0.72rem;
        background:#EFEAFB; color:#5B3FA6; margin-left:6px; font-weight:600;
    }
    h1, h2, h3 { color:#12331B; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🌾 FarmTwin AI")
    st.caption(config.APP_TAGLINE)
    st.divider()

    page = st.radio(
        "Navigate",
        [
            "🏠 Dashboard",
            "👨‍🌾 Farm Profile",
            "🌾 Digital Twin",
            "🤖 AI Agents",
            "💡 Recommendations",
            "🔮 Scenario Simulator",
            "💬 Farmer Assistant",
            "🚨 Alerts",
            "🔄 Feedback & Learning",
            "⚙️ Settings",
        ],
        label_visibility="collapsed",
    )

    st.divider()
    st.session_state.ui_mode = st.radio("View mode", ["Farmer Mode", "Technical Mode"], index=0 if st.session_state.ui_mode == "Farmer Mode" else 1)
    st.session_state.language = st.selectbox(
        "🌐 Language", options=list(config.SUPPORTED_LANGUAGES.keys()),
        format_func=lambda k: config.SUPPORTED_LANGUAGES[k],
        index=list(config.SUPPORTED_LANGUAGES.keys()).index(st.session_state.language),
    )

    st.divider()
    demo_badges = []
    demo_badges.append("Weather: " + ("Live-ready" if config.HAS_WEATHER_KEY else "Demo"))
    demo_badges.append("Market: " + ("Live-ready" if config.HAS_MARKET_KEY else "Demo"))
    demo_badges.append("LLM: " + ("Live-ready" if config.HAS_LLM_KEY else "Demo"))
    for b in demo_badges:
        st.caption(f"• {b}")
    if not (config.HAS_WEATHER_KEY and config.HAS_MARKET_KEY and config.HAS_LLM_KEY):
        st.info("Live data unavailable for some sources. Showing demo data.", icon="ℹ️")

# ---------------------------------------------------------------------------
# Route
# ---------------------------------------------------------------------------
if not st.session_state.farm_id and page not in ("👨‍🌾 Farm Profile", "⚙️ Settings"):
    st.warning("No farm loaded yet. Go to **Farm Profile** to load the demo farm or onboard a new one.")
    ui_farm_profile.render()
else:
    if page == "🏠 Dashboard":
        ui_dashboard.render()
    elif page == "👨‍🌾 Farm Profile":
        ui_farm_profile.render()
    elif page == "🌾 Digital Twin":
        ui_digital_twin.render()
    elif page == "🤖 AI Agents":
        ui_agents.render()
    elif page == "💡 Recommendations":
        ui_recommendations.render()
    elif page == "🔮 Scenario Simulator":
        ui_scenarios.render()
    elif page == "💬 Farmer Assistant":
        ui_chatbot.render()
    elif page == "🚨 Alerts":
        ui_alerts.render()
    elif page == "🔄 Feedback & Learning":
        ui_feedback.render()
    elif page == "⚙️ Settings":
        ui_settings.render()
