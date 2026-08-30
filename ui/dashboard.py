"""Main Dashboard: farm health score, key indicators, alerts, latest
recommendation, and Plotly visualizations."""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st
from sqlalchemy import select

from database.database import get_session
from database.models import Alert, Recommendation
from ui.common import ensure_twin, get_current_farm, risk_badge, source_tag, t


def render() -> None:
    farm = get_current_farm()
    st.title("🏠 Farm Dashboard")
    st.caption(f"{t('Farm')}: {farm.id} · {farm.crop} · {farm.location}")

    col_a, col_b = st.columns([3, 1])
    with col_b:
        if st.button("🔄 Refresh Digital Twin", use_container_width=True):
            ensure_twin(force_refresh=True)
            st.rerun()

    twin = ensure_twin()
    if twin is None:
        st.warning("No digital twin available yet.")
        return

    if twin.data_source_flags.get("weather_state") == "mock":
        st.info("Live data unavailable. Showing demo data.", icon="ℹ️")

    # --- Farm health score gauge ---
    g1, g2 = st.columns([1, 2])
    with g1:
        st.plotly_chart(_health_gauge(twin.farm_health_score), use_container_width=True, config={"displayModeBar": False})
    with g2:
        st.markdown('<div class="farmtwin-card">', unsafe_allow_html=True)
        st.markdown(f"### {t('Farm Health Score')}: {twin.farm_health_score} / 100")
        st.write(f"**{t('Crop stage')}:** {twin.crop_stage}  |  **{t('Vegetation health')}:** {twin.vegetation_health} {source_tag(twin.data_source_flags.get('vegetation_health',''))}", unsafe_allow_html=True)
        st.write(f"**{t('Weather')}:** {twin.weather_state} {source_tag(twin.data_source_flags.get('weather_state',''))}", unsafe_allow_html=True)
        st.write(f"**{t('Market')}:** {twin.market_status} {source_tag(twin.data_source_flags.get('market_status',''))}", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    st.subheader(t("Key Indicators"))
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(t("Estimated Water Requirement"), twin.estimated_water_requirement.split(" - ")[0])
    c2.metric(t("Expected Yield"), twin.predicted_yield)
    c3.metric(t("Estimated Soil Moisture"), f"{twin.estimated_soil_moisture_pct}%")
    c4.metric(t("Rainfall"), f"{twin.rainfall_mm} mm")

    c5, c6, c7, c8 = st.columns(4)
    with c5:
        st.markdown(f"**{t('Pest Risk')}**  \n" + risk_badge(twin.pest_risk), unsafe_allow_html=True)
    with c6:
        st.markdown(f"**{t('Disease Risk')}**  \n" + risk_badge(twin.disease_risk), unsafe_allow_html=True)
    with c7:
        st.markdown(f"**{t('Nutrient Risk')}**  \n" + risk_badge(twin.nutrient_risk), unsafe_allow_html=True)
    with c8:
        st.markdown(f"**{t('Crop Stress')}**  \n" + risk_badge(twin.crop_stress), unsafe_allow_html=True)

    st.divider()

    left, right = st.columns([2, 1])
    with left:
        st.subheader(t("Farm Health Trend"))
        st.plotly_chart(_trend_chart(farm.id), use_container_width=True)

    with right:
        st.subheader(t("🚨 Recent Alerts"))
        _render_recent_alerts(farm.id)

    st.subheader(t("💡 Latest Recommendation"))
    _render_latest_recommendation(farm.id)


def _health_gauge(score: int) -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=score, domain={"x": [0, 1], "y": [0, 1]},
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": "#1E7A3E"},
            "steps": [
                {"range": [0, 40], "color": "#FDE2E1"},
                {"range": [40, 70], "color": "#FFF3D6"},
                {"range": [70, 100], "color": "#E4F5E9"},
            ],
        },
    ))
    fig.update_layout(height=230, margin=dict(l=20, r=20, t=20, b=10))
    return fig


def _trend_chart(farm_id: str) -> go.Figure:
    from database.models import DigitalTwinState
    with get_session() as session:
        stmt = select(DigitalTwinState).where(DigitalTwinState.farm_id == farm_id).order_by(DigitalTwinState.last_updated)
        rows = session.execute(stmt).scalars().all()

    if not rows:
        fig = go.Figure()
        fig.update_layout(height=280, annotations=[dict(text="No history yet", showarrow=False)])
        return fig

    x = [r.last_updated for r in rows]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=[r.farm_health_score for r in rows], mode="lines+markers", name="Farm Health Score", line=dict(color="#1E7A3E")))
    fig.add_trace(go.Scatter(x=x, y=[r.ndvi * 100 for r in rows], mode="lines+markers", name="NDVI x100", line=dict(color="#5B3FA6", dash="dot")))
    fig.update_layout(height=280, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.2))
    return fig


def _render_recent_alerts(farm_id: str) -> None:
    with get_session() as session:
        stmt = select(Alert).where(Alert.farm_id == farm_id).order_by(Alert.created_at.desc()).limit(5)
        alerts = session.execute(stmt).scalars().all()
    if not alerts:
        st.caption("No alerts right now.")
        return
    for a in alerts:
        st.markdown(
            f'<div class="farmtwin-card">{risk_badge(a.priority)} {t(a.message)}</div>',
            unsafe_allow_html=True,
        )


def _render_latest_recommendation(farm_id: str) -> None:
    with get_session() as session:
        stmt = select(Recommendation).where(Recommendation.farm_id == farm_id).order_by(Recommendation.created_at.desc()).limit(1)
        reco = session.execute(stmt).scalar_one_or_none()
    if reco is None:
        st.caption("No recommendation generated yet - visit **AI Agents** to run an analysis.")
        return
    st.markdown(
        f'''<div class="farmtwin-card">
        {risk_badge(reco.priority)}
        <h4 style="margin-top:8px;">{t(reco.recommendation_text)}</h4>
        <p><b>{t("Why")}:</b> {t(reco.reason)}</p>
        <p><b>{t("Confidence")}:</b> {int(reco.confidence * 100)}%</p>
        </div>''',
        unsafe_allow_html=True,
    )
