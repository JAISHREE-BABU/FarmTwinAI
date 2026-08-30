"""Farmer AI Assistant: a chatbot grounded in the CURRENT digital twin
state and latest agent/decision outputs - not generic canned answers."""
from __future__ import annotations

import datetime as dt

import streamlit as st

from services.llm_service import get_llm_service
from services.tts_service import synthesize_speech
from simulation.scenario_simulator import run_scenario
from ui.common import ensure_twin, t

EXAMPLE_QUESTIONS = [
    "Should I irrigate today?",
    "Why is my crop health decreasing?",
    "What if there is no rain for one week?",
    "When should I harvest?",
    "Why are you recommending this?",
]


def render() -> None:
    st.title("💬 Farmer AI Assistant")
    twin = ensure_twin()
    if twin is None:
        st.warning("No digital twin available.")
        return

    st.caption("Ask about your farm - answers use your farm's live digital twin state, not generic advice.")

    cols = st.columns(len(EXAMPLE_QUESTIONS))
    for col, q in zip(cols, EXAMPLE_QUESTIONS):
        if col.button(q, use_container_width=True):
            _ask(q, twin)

    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
            if msg["role"] == "assistant" and msg.get("audio"):
                st.audio(msg["audio"], format=f"audio/{msg['audio_fmt']}")

    user_q = st.chat_input(t("Ask a question about your farm..."))
    if user_q:
        _ask(user_q, twin)


def _ask(question: str, twin) -> None:
    st.session_state.chat_history.append({"role": "user", "content": question})
    answer = answer_question(question, twin)
    lang = st.session_state.get("language", "en")
    translated = t(answer)
    audio, fmt = synthesize_speech(translated, lang)
    st.session_state.chat_history.append({"role": "assistant", "content": translated, "audio": audio, "audio_fmt": fmt})
    st.rerun()


def answer_question(question: str, twin) -> str:
    q = question.lower()
    graph_state = st.session_state.get("graph_state") or {}
    decision = graph_state.get("decision", {})

    if "irrigat" in q:
        return (
            f"Estimated soil moisture is currently {twin.estimated_soil_moisture_pct}%, and current water "
            f"requirement is: {twin.estimated_water_requirement}. "
            + ("Yes, irrigation is advisable soon." if twin.estimated_soil_moisture_pct < 40 else
               "Irrigation is not urgent right now, but keep monitoring rainfall.")
        )

    if "crop health" in q or "health decreasing" in q or "why is my crop" in q:
        reason = f"Vegetation health is currently '{twin.vegetation_health}' (NDVI {twin.ndvi}), with " \
                 f"'{twin.crop_stress}' crop stress detected."
        return reason + " This can be caused by water stress, nutrient deficiency, pest pressure, or weather conditions."

    if "no rain" in q or "week" in q and "rain" in q:
        result = run_scenario(twin, "rainfall_decrease")
        return (
            f"If rainfall stays very low for about a week, estimated soil moisture would likely drop, "
            f"raising crop stress to '{result['crop_stress']}' and water requirement to '{result['water_requirement']}'. "
            f"Projected yield: {result['estimated_yield']}. Consider planning irrigation proactively."
        )

    if "harvest" in q:
        try:
            sown = dt.date.fromisoformat(twin.sowing_date)
        except Exception:
            sown = None
        stage = twin.crop_stage.lower()
        if stage in ("maturity", "harvest"):
            return "Your crop is at or near maturity - harvesting soon is advisable, weather permitting."
        return f"Your crop is currently at the '{twin.crop_stage}' stage. Harvest is typically appropriate once " \
               f"the crop reaches the maturity stage; keep monitoring crop stage and weather as it develops."

    if "why are you recommend" in q or "why do you recommend" in q or "explain" in q:
        if decision.get("primary"):
            p = decision["primary"]
            return f"The recommendation '{p['recommendation']}' was made because: {p['reason']} " \
                   f"Evidence considered: {', '.join(p['evidence'])}. Confidence: {int(p['confidence']*100)}%."
        return "Run 'Analyze Farm' on the AI Agents page first so I can explain the latest recommendation."

    # Fallback: general LLM (or deterministic) answer grounded in twin state
    context = (
        f"Farm {twin.farm_id}: crop={twin.crop}, stage={twin.crop_stage}, soil moisture(est)={twin.estimated_soil_moisture_pct}%, "
        f"pest risk={twin.pest_risk}, disease risk={twin.disease_risk}, ndvi(sim)={twin.ndvi}, "
        f"weather={twin.weather_state}, market={twin.market_status}, health score={twin.farm_health_score}."
    )
    mock_answer = (
        f"Based on your farm's current state ({context}), everything looks within a manageable range. "
        f"Ask about irrigation, crop health, harvest timing, or a specific recommendation for more detail."
    )
    return get_llm_service().generate(
        system_prompt="You are FarmTwin AI's farmer assistant. Answer using ONLY the provided farm context. "
                      "Be concise, practical, and avoid absolute claims. Never confirm a disease diagnosis.",
        user_prompt=f"Farm context: {context}\n\nFarmer question: {question}",
        mock_fallback=mock_answer,
    )
