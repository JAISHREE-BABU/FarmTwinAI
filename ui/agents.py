"""AI Agents page: runs the full multi-agent LangGraph pipeline (Weather,
Crop, Soil, Pest, Market -> Decision) and displays each agent's findings."""
from __future__ import annotations

import streamlit as st

from agents.graph import run_full_analysis
from database.database import get_session, to_json
from database.models import AgentResult, Recommendation
from ui.common import ensure_twin, risk_badge, source_tag, t, technical_mode

AGENT_META = {
    "weather": ("🌦", "Weather Agent"),
    "crop": ("🌱", "Crop Agent"),
    "soil": ("💧", "Soil Agent"),
    "pest": ("🐛", "Pest & Disease Agent"),
    "market": ("💰", "Market Agent"),
}


def render() -> None:
    st.title("🤖 Multi-Agent AI Analysis")
    twin = ensure_twin()
    if twin is None:
        st.warning("No digital twin available.")
        return

    st.write("Each agent independently analyzes one part of the farm, then the **Decision Agent** "
              "reconciles all findings into a prioritized, explainable recommendation.")

    if st.button("▶️ Analyze Farm", type="primary"):
        with st.spinner("Running Weather, Crop, Soil, Pest and Market agents..."):
            state = run_full_analysis(twin, has_crop_image=bool(_current_farm_image()))
            st.session_state["graph_state"] = state
            _persist_agent_run(twin.farm_id, state)
        st.success("Analysis complete - see results below, or check the Recommendations page.")

    state = st.session_state.get("graph_state")
    if not state:
        st.info("Click **Analyze Farm** to run the multi-agent pipeline.")
        return

    cols = st.columns(len(AGENT_META))
    for col, (key, (icon, label)) in zip(cols, AGENT_META.items()):
        result = state.get(key, {})
        with col:
            _render_agent_card(icon, label, result)

    if technical_mode():
        st.divider()
        st.subheader("🔧 Technical View: Raw Agent Outputs")
        st.json({k: state.get(k) for k in AGENT_META})

    st.divider()
    decision = state.get("decision", {})
    if decision:
        st.subheader("🧠 Decision Agent Output")
        primary = decision["primary"]
        st.markdown(
            f'''<div class="farmtwin-card">
            {risk_badge(primary["priority"])}
            <h4>{t(primary["recommendation"])}</h4>
            <p><b>{t("Why")}:</b> {t(primary["reason"])}</p>
            <p><b>{t("Risk")}:</b> {t(primary["risk"])}</p>
            <p><b>{t("Expected benefit")}:</b> {t(primary["expected_benefit"])}</p>
            <p><b>{t("Confidence")}:</b> {int(primary["confidence"]*100)}%</p>
            </div>''',
            unsafe_allow_html=True,
        )
        if decision.get("conflicts"):
            for c in decision["conflicts"]:
                st.warning(c)
        if technical_mode():
            st.json(decision)


def _render_agent_card(icon: str, label: str, result: dict) -> None:
    if not result:
        st.markdown(f'<div class="farmtwin-card"><b>{icon} {label}</b><br/>Not run yet.</div>', unsafe_allow_html=True)
        return
    risk = result.get("risk") or result.get("pest_risk") or result.get("market_risk") or "low"
    st.markdown(
        f'''<div class="farmtwin-card">
        <b>{icon} {t(label)}</b><br/>
        {risk_badge(risk)} {source_tag(result.get("data_source",""))}
        <p style="margin-top:8px;">{t(result.get("recommendation",""))}</p>
        <p style="font-size:0.82rem;color:#5b6b5b;">{t("Confidence")}: {int(result.get("confidence",0)*100)}%</p>
        </div>''',
        unsafe_allow_html=True,
    )
    with st.expander(t("Evidence")):
        for e in result.get("evidence", []):
            st.write(f"✓ {t(e)}")
        if result.get("safety_note"):
            st.caption(f"⚠️ {result['safety_note']}")


def _current_farm_image() -> str:
    from ui.common import get_current_farm
    farm = get_current_farm()
    return farm.crop_image_path if farm else ""


def _persist_agent_run(farm_id: str, state: dict) -> None:
    with get_session() as session:
        for key in AGENT_META:
            result = state.get(key, {})
            if not result:
                continue
            session.add(AgentResult(
                farm_id=farm_id, agent_name=key, result_json=to_json(result),
                confidence=result.get("confidence", 0.0),
            ))
        decision = state.get("decision", {})
        for candidate in decision.get("all", []):
            session.add(Recommendation(
                farm_id=farm_id, priority=candidate["priority"],
                recommendation_type=candidate["recommendation_type"],
                recommendation_text=candidate["recommendation"], reason=candidate["reason"],
                risk=candidate["risk"], expected_benefit=candidate["expected_benefit"],
                evidence_json=to_json(candidate["evidence"]), confidence=candidate["confidence"],
                weight=candidate.get("learned_weight", 1.0),
            ))
