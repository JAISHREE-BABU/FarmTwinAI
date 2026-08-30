"""Scenario Simulator page: what-if analysis with side-by-side comparison
and a recommended best option."""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from database.database import get_session, to_json
from database.models import ScenarioResult
from simulation.scenario_simulator import SCENARIOS, compare_scenarios
from ui.common import ensure_twin, risk_badge, t


def render() -> None:
    st.title("🔮 Future Scenario Simulator")
    twin = ensure_twin()
    if twin is None:
        st.warning("No digital twin available.")
        return

    st.write("Test 'what-if' conditions against the current digital twin and compare predicted outcomes "
              "using transparent, explainable prototype models.")

    selected = st.multiselect(
        t("Choose scenarios to compare"),
        options=list(SCENARIOS.keys()),
        default=["irrigate_now", "dont_irrigate"],
        format_func=lambda k: t(SCENARIOS[k]),
    )

    if not selected:
        st.info("Select at least one scenario.")
        return

    if st.button("▶️ Run Simulation", type="primary"):
        comparison = compare_scenarios(twin, selected)
        st.session_state["scenario_comparison"] = comparison
        with get_session() as session:
            session.add(ScenarioResult(
                farm_id=twin.farm_id, scenario_name=",".join(selected),
                inputs_json=to_json(selected), result_json=to_json(comparison),
            ))

    comparison = st.session_state.get("scenario_comparison")
    if not comparison:
        return

    results = comparison["results"]
    best = comparison["recommended_scenario"]

    st.subheader(f"🏆 {t('Recommended option')}: {t(comparison['recommended_scenario_name'])}")
    st.caption(t("Based on projected farm health, risk, and cost across the scenarios you selected."))

    cols = st.columns(len(results))
    for col, (key, res) in zip(cols, results.items()):
        with col:
            highlight = " 🏆" if key == best else ""
            st.markdown(
                f'''<div class="farmtwin-card">
                <b>{t(res["scenario_name"])}{highlight}</b><br/>
                {risk_badge(res["risk"])}
                <p>{t("Crop health")}: {res["crop_health"]}</p>
                <p>{t("Estimated yield")}: {res["estimated_yield"]}</p>
                <p>{t("Water requirement")}: {res["water_requirement"]}</p>
                <p>{t("Estimated cost")}: ₹{res["estimated_cost_inr"]:.0f}</p>
                <p style="font-size:0.85rem;color:#5b6b5b;">{t(res["benefit_note"])}</p>
                </div>''',
                unsafe_allow_html=True,
            )

    st.subheader(t("📊 Comparison"))
    st.plotly_chart(_comparison_chart(results, comparison["scores"]), use_container_width=True)


def _comparison_chart(results: dict, scores: dict) -> go.Figure:
    names = [SCENARIOS.get(k, k) for k in results]
    health = [r["farm_health_score"] for r in results.values()]
    score_vals = [scores[k] for k in results]

    fig = go.Figure()
    fig.add_trace(go.Bar(name="Projected Farm Health Score", x=names, y=health, marker_color="#1E7A3E"))
    fig.add_trace(go.Bar(name="Overall Score (health - risk - cost)", x=names, y=score_vals, marker_color="#5B3FA6"))
    fig.update_layout(barmode="group", height=380, legend=dict(orientation="h", y=-0.2))
    return fig
