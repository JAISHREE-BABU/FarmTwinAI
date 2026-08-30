"""Farmer onboarding + farm profile page."""
from __future__ import annotations

import datetime as dt

import streamlit as st
from sqlalchemy import select

import config
from database.database import get_session
from database.models import Farm, Farmer
from data.mock_data import demo_farm_profile
from ui.common import get_current_farm, get_current_farmer

SOIL_TYPES = ["Loamy", "Sandy", "Clay", "Black Soil", "Red Soil", "Alluvial", "Laterite"]
CROPS = ["Paddy", "Wheat", "Cotton", "Sugarcane", "Maize", "Groundnut", "Tomato", "Onion", "Banana"]
IRRIGATION_METHODS = ["Canal irrigation", "Borewell / Tube well", "Drip irrigation", "Sprinkler", "Rain-fed"]


def render() -> None:
    st.title("👨‍🌾 Farm Profile")

    current_farm = get_current_farm()
    current_farmer = get_current_farmer()
    if current_farm and current_farmer:
        _render_current_profile(current_farmer, current_farm)
        st.divider()

    col1, col2 = st.columns([1, 1])
    with col1:
        st.subheader("⚡ Quick start")
        st.write("Load a fully-populated demo farm and jump straight into the digital twin.")
        if st.button("🌾 Load Demo Farm (FARM001)", type="primary", use_container_width=True):
            _load_demo_farm()
            st.success(f"Demo farm {config.DEMO_FARM_ID} loaded!")
            st.rerun()

    with col2:
        st.subheader("📋 Or onboard a new farm")
        st.caption("All fields are farmer-entered - no hardware or sensors required.")

    with st.form("onboarding_form"):
        c1, c2 = st.columns(2)
        with c1:
            farmer_name = st.text_input("Farmer name *")
            location = st.text_input("Location (village/district, state) *", placeholder="e.g. Thanjavur, Tamil Nadu, India")
            area = st.number_input("Farm area (acres) *", min_value=0.1, value=2.0, step=0.5)
            crop = st.selectbox("Crop *", CROPS)
            variety = st.text_input("Crop variety", placeholder="e.g. ADT-45")
            soil = st.selectbox("Soil type *", SOIL_TYPES)
        with c2:
            sowing_date = st.date_input("Sowing date *", value=dt.date.today() - dt.timedelta(days=20))
            harvest_date = st.date_input("Expected harvest date", value=dt.date.today() + dt.timedelta(days=90))
            irrigation = st.selectbox("Irrigation method", IRRIGATION_METHODS)
            previous_crop = st.text_input("Previous crop", placeholder="e.g. Groundnut")
            previous_yield = st.text_input("Previous yield", placeholder="e.g. 20 quintals/acre")
            language = st.selectbox("Preferred language", list(config.SUPPORTED_LANGUAGES.keys()),
                                     format_func=lambda k: config.SUPPORTED_LANGUAGES[k])

        practices = st.text_area("Farming practices", placeholder="e.g. Organic fertilizer, drip irrigation, crop rotation")
        crop_image = st.file_uploader("Optional: upload a crop photo", type=["png", "jpg", "jpeg"])

        submitted = st.form_submit_button("✅ Create Farm", type="primary")
        if submitted:
            if not farmer_name or not location or not crop or not soil:
                st.error("Please fill all required (*) fields.")
            else:
                farm_id = _create_farm(
                    farmer_name=farmer_name, location=location, area=area, crop=crop, variety=variety,
                    soil=soil, sowing_date=sowing_date, harvest_date=harvest_date, irrigation=irrigation,
                    previous_crop=previous_crop, previous_yield=previous_yield, practices=practices,
                    language=language, crop_image=crop_image,
                )
                st.success(f"Farm created with ID **{farm_id}**!")
                st.rerun()


def _render_current_profile(farmer: Farmer, farm: Farm) -> None:
    st.markdown('<div class="farmtwin-card">', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Farm ID", farm.id)
    c2.metric("Farmer", farmer.name)
    c3.metric("Crop", f"{farm.crop} ({farm.crop_variety or 'n/a'})")
    c4.metric("Area", f"{farm.area_acres} acres")
    st.write(f"📍 **Location:** {farm.location}  |  🧱 **Soil:** {farm.soil_type}  |  🌱 **Sown:** {farm.sowing_date}")
    if farm.farming_practices:
        st.caption(f"Practices: {farm.farming_practices}")
    st.markdown("</div>", unsafe_allow_html=True)


def _load_demo_farm() -> None:
    demo = demo_farm_profile()
    with get_session() as session:
        farmer = session.execute(select(Farmer).where(Farmer.name == demo["farmer_name"])).scalar_one_or_none()
        if farmer is None:
            farmer = Farmer(name=demo["farmer_name"], location=demo["location"], preferred_language=demo["preferred_language"])
            session.add(farmer)
            session.flush()

        farm = session.get(Farm, demo["farm_id"])
        if farm is None:
            farm = Farm(
                id=demo["farm_id"], farmer_id=farmer.id, location=demo["location"], area_acres=demo["area_acres"],
                crop=demo["crop"], crop_variety=demo["crop_variety"], soil_type=demo["soil_type"],
                sowing_date=demo["sowing_date"], expected_harvest_date=demo["expected_harvest_date"],
                irrigation_method=demo["irrigation_method"], previous_crop=demo["previous_crop"],
                previous_yield=demo["previous_yield"], farming_practices=demo["farming_practices"],
            )
            session.add(farm)

        farmer_id, farm_id = farmer.id, farm.id

    st.session_state.farmer_id = farmer_id
    st.session_state.farm_id = farm_id
    st.session_state.language = demo["preferred_language"]
    st.session_state.twin = None
    st.session_state.graph_state = None


def _create_farm(*, farmer_name, location, area, crop, variety, soil, sowing_date, harvest_date,
                  irrigation, previous_crop, previous_yield, practices, language, crop_image) -> str:
    image_path = ""
    if crop_image is not None:
        import pathlib
        upload_dir = config.BASE_DIR / "data_samples" / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)
        image_path = str(upload_dir / crop_image.name)
        with open(image_path, "wb") as f:
            f.write(crop_image.getbuffer())

    with get_session() as session:
        farmer = Farmer(name=farmer_name, location=location, preferred_language=language)
        session.add(farmer)
        session.flush()

        count = session.query(Farm).count()
        farm_id = f"FARM{count + 1:03d}"

        farm = Farm(
            id=farm_id, farmer_id=farmer.id, location=location, area_acres=area, crop=crop,
            crop_variety=variety, soil_type=soil, sowing_date=sowing_date.isoformat(),
            expected_harvest_date=harvest_date.isoformat(), irrigation_method=irrigation,
            previous_crop=previous_crop, previous_yield=previous_yield, farming_practices=practices,
            crop_image_path=image_path,
        )
        session.add(farm)
        session.flush()

        farmer_id = farmer.id

    st.session_state.farmer_id = farmer_id
    st.session_state.farm_id = farm_id
    st.session_state.language = language
    st.session_state.twin = None
    st.session_state.graph_state = None
    return farm_id
