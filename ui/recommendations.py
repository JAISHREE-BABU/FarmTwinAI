"""Recommendations page: explainable AI recommendations with voice
playback, translation, and inline farmer feedback capture."""
from __future__ import annotations

import streamlit as st
from sqlalchemy import select

from database.database import from_json, get_session
from database.models import Recommendation
from learning.adaptive_learning import record_feedback_and_learn
from services.tts_service import synthesize_speech
from ui.common import get_current_farm, risk_badge, t


def render() -> None:
    farm = get_current_farm()
    st.title("💡 Recommendations")
    st.caption("Every recommendation below shows *what* to do, *why*, the *evidence* behind it, and the "
               "system's *confidence* - so you can decide with full context.")

    with get_session() as session:
        stmt = (
            select(Recommendation)
            .where(Recommendation.farm_id == farm.id)
            .order_by(Recommendation.created_at.desc())
            .limit(10)
        )
        recos = session.execute(stmt).scalars().all()
        recos = [_detach(r) for r in recos]

    if not recos:
        st.info("No recommendations yet. Go to **AI Agents** and click *Analyze Farm* first.")
        return

    for reco in recos:
        _render_recommendation_card(reco)


def _detach(r: Recommendation) -> dict:
    return {
        "id": r.id, "priority": r.priority, "recommendation_type": r.recommendation_type,
        "recommendation_text": r.recommendation_text, "reason": r.reason, "risk": r.risk,
        "expected_benefit": r.expected_benefit, "evidence": from_json(r.evidence_json),
        "confidence": r.confidence, "weight": r.weight, "created_at": r.created_at,
    }


def _render_recommendation_card(reco: dict) -> None:
    lang = st.session_state.get("language", "en")
    translated_text = t(reco["recommendation_text"])

    st.markdown('<div class="farmtwin-card">', unsafe_allow_html=True)
    st.markdown(f'{risk_badge(reco["priority"])} <span style="color:#5b6b5b;font-size:0.8rem;">'
                f'{reco["created_at"]:%Y-%m-%d %H:%M} · {reco["recommendation_type"].replace("_"," ").title()}</span>',
                unsafe_allow_html=True)
    st.markdown(f"### {translated_text}")
    if lang != "en":
        st.caption(f"English: {reco['recommendation_text']}")

    with st.expander(f"🔍 {t('Explain this recommendation')}", expanded=True):
        st.write(f"**{t('Why')}:** {t(reco['reason'])}")
        st.write(f"**{t('Risk')}:** {t(reco['risk'])}")
        st.write(f"**{t('Expected benefit')}:** {t(reco['expected_benefit'])}")
        st.write(f"**{t('Evidence')}:**")
        for e in reco["evidence"]:
            st.write(f"✓ {t(e)}")
        st.progress(reco["confidence"])
        st.caption(f"{t('Confidence')}: {int(reco['confidence']*100)}%  ·  {t('Learned weight')}: {reco['weight']:.2f}x")

    col_voice, col_fb = st.columns([1, 2])
    with col_voice:
        if st.button(f"🔊 {t('Listen to Advice')}", key=f"voice_{reco['id']}"):
            with st.spinner(t("Generating audio...")):
                audio, fmt = synthesize_speech(translated_text, lang)
            if audio:
                st.audio(audio, format=f"audio/{fmt}")
            else:
                st.warning(t("Voice unavailable right now - showing text only."))

    with col_fb:
        _feedback_widget(reco)

    st.markdown("</div>", unsafe_allow_html=True)


def _feedback_widget(reco: dict) -> None:
    key = f"fb_submitted_{reco['id']}"
    if st.session_state.get(key):
        st.success(f"✅ {t('Thanks for your feedback!')}")
        return

    with st.form(f"feedback_form_{reco['id']}"):
        c1, c2, c3 = st.columns(3)
        useful = c1.radio(t("Useful?"), ["👍 Yes", "👎 No"], key=f"useful_{reco['id']}", horizontal=True)
        followed = c2.radio(t("Followed it?"), ["Yes", "No"], key=f"followed_{reco['id']}", horizontal=True)
        outcome = c3.selectbox(t("Outcome"), ["Improved", "No Change", "Worse"], key=f"outcome_{reco['id']}")
        submitted = st.form_submit_button(t("Submit Feedback"))
        if submitted:
            new_weight = record_feedback_and_learn(
                farm_id=st.session_state.farm_id, recommendation_id=reco["id"],
                useful=useful.startswith("👍"), followed=(followed == "Yes"),
                outcome=outcome.lower().replace(" ", "_"),
            )
            st.session_state[key] = True
            st.session_state["last_learned_weight"] = new_weight
            st.rerun()
