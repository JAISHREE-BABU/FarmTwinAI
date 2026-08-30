"""Digital Twin page: full transparent view of the FarmDigitalTwin state,
with every non-measured field clearly labeled Estimated/Simulated."""
from __future__ import annotations

import streamlit as st

from ui import twin_3d
from ui.common import ensure_twin, get_current_farm, risk_badge, source_tag, t, technical_mode


def render() -> None:
    farm = get_current_farm()
    twin = ensure_twin()
    st.title("🌾 Farm Digital Twin")
    st.caption(f"{t('Last updated')}: {twin.last_updated if twin else 'n/a'}")

    if twin is None:
        st.warning("No digital twin available.")
        return

    st.markdown('<div class="farmtwin-card">', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    c1.metric("Farm ID", twin.farm_id)
    c1.metric("Location", twin.location)
    c2.metric("Crop", f"{twin.crop} ({twin.crop_variety or 'n/a'})")
    c2.metric("Crop stage", twin.crop_stage)
    c3.metric("Soil type", twin.soil_type)
    c3.metric("Area", f"{twin.area_acres} acres")
    st.markdown("</div>", unsafe_allow_html=True)

    st.subheader("🧊 3D Field View")
    twin_3d.render(twin)

    st.subheader("🧪 Estimated / Simulated Agronomic State")
    st.info("This system uses NO physical sensors. Every value below is software-estimated or simulated from "
            "farmer input + public weather/agronomy data - never measured in the field.", icon="🛰️")

    e1, e2, e3 = st.columns(3)
    with e1:
        st.markdown(f"**Estimated soil moisture** {source_tag('estimated')}", unsafe_allow_html=True)
        st.progress(min(1.0, twin.estimated_soil_moisture_pct / 100))
        st.caption(f"{twin.estimated_soil_moisture_pct}%")
    with e2:
        st.markdown(f"**Estimated nutrient status** {source_tag('estimated')}", unsafe_allow_html=True)
        st.write(twin.estimated_nutrient_status)
    with e3:
        st.markdown(f"**Estimated water requirement** {source_tag('estimated')}", unsafe_allow_html=True)
        st.write(twin.estimated_water_requirement)

    st.divider()
    st.subheader("🛰️ Vegetation & Weather")
    v1, v2 = st.columns(2)
    with v1:
        st.markdown('<div class="farmtwin-card">', unsafe_allow_html=True)
        st.write(f"**NDVI** {source_tag(twin.data_source_flags.get('ndvi',''))}: {twin.ndvi}")
        st.write(f"**Vegetation health:** {twin.vegetation_health}")
        st.write(f"**Crop stress:** {risk_badge(twin.crop_stress)}", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
    with v2:
        st.markdown('<div class="farmtwin-card">', unsafe_allow_html=True)
        st.write(f"**Weather** {source_tag(twin.data_source_flags.get('weather_state',''))}: {twin.weather_state}")
        st.write(f"**Rainfall:** {twin.rainfall_mm} mm")
        st.markdown("</div>", unsafe_allow_html=True)

    st.subheader("🐛 Risk Summary")
    r1, r2, r3 = st.columns(3)
    r1.markdown(f"Pest risk: {risk_badge(twin.pest_risk)}", unsafe_allow_html=True)
    r2.markdown(f"Disease risk: {risk_badge(twin.disease_risk)}", unsafe_allow_html=True)
    r3.markdown(f"Nutrient risk: {risk_badge(twin.nutrient_risk)}", unsafe_allow_html=True)

    st.subheader("📈 Yield & Market")
    y1, y2 = st.columns(2)
    y1.write(f"**Historical yield:** {twin.historical_yield}")
    y1.write(f"**Predicted yield** {source_tag('estimated')}: {twin.predicted_yield}", unsafe_allow_html=True)
    y2.write(f"**Market status** {source_tag(twin.data_source_flags.get('market_status',''))}: {twin.market_status}", unsafe_allow_html=True)

    if technical_mode():
        st.divider()
        st.subheader("🔧 Technical View: Raw Twin State")
        st.json(twin.as_dict())
