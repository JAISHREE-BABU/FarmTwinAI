"""Static agricultural knowledge base used by the AI agents for rule-based
reasoning (crop water needs, common pest/disease risk by stage, growth
duration). This is public-domain agronomy knowledge, not a live API."""
from __future__ import annotations

CROP_STAGES_ORDER = [
    "sowing", "germination", "vegetative", "flowering", "grain filling", "maturity", "harvest",
]

# Approximate total crop-cycle length in days, used to infer crop stage
# from sowing date when the farmer hasn't manually updated it.
CROP_DURATION_DAYS = {
    "paddy": 120, "rice": 120, "wheat": 130, "cotton": 180, "sugarcane": 330,
    "maize": 100, "groundnut": 110, "tomato": 90, "onion": 110, "banana": 300,
}

# Fraction of total duration at which each stage begins.
STAGE_BOUNDARIES = {
    "sowing": 0.0, "germination": 0.08, "vegetative": 0.25,
    "flowering": 0.55, "grain filling": 0.72, "maturity": 0.9, "harvest": 1.0,
}

# Daily crop water requirement in mm, by crop, roughly averaged across
# stages (public FAO/ICAR crop-water agronomy reference values).
CROP_WATER_NEED_MM_PER_DAY = {
    "paddy": 8.0, "rice": 8.0, "wheat": 4.5, "cotton": 5.5, "sugarcane": 6.0,
    "maize": 5.0, "groundnut": 4.0, "tomato": 5.0, "onion": 3.5, "banana": 6.5,
}

# Soil type -> relative water-holding capacity (higher = holds moisture
# longer, needs less frequent irrigation).
SOIL_WATER_HOLDING = {
    "sandy": 0.4, "loamy": 0.75, "clay": 0.9, "black soil": 0.85,
    "red soil": 0.55, "alluvial": 0.7, "laterite": 0.5,
}

# Common pest/disease risk keyed by (crop, stage) - simplified public
# agronomy knowledge for demo/education purposes, NOT a diagnostic tool.
PEST_DISEASE_KNOWLEDGE = {
    "paddy": {
        "vegetative": {"pests": ["Stem borer", "Leaf folder"], "diseases": ["Blast", "Bacterial leaf blight"]},
        "flowering": {"pests": ["Brown planthopper", "Gall midge"], "diseases": ["Sheath blight", "Blast"]},
        "grain filling": {"pests": ["Rice bug"], "diseases": ["Sheath rot"]},
    },
    "wheat": {
        "vegetative": {"pests": ["Aphids", "Termites"], "diseases": ["Rust", "Powdery mildew"]},
        "flowering": {"pests": ["Aphids"], "diseases": ["Rust", "Loose smut"]},
    },
    "cotton": {
        "vegetative": {"pests": ["Whitefly", "Jassids"], "diseases": ["Leaf curl virus"]},
        "flowering": {"pests": ["Bollworm", "Pink bollworm"], "diseases": ["Boll rot"]},
    },
    "maize": {
        "vegetative": {"pests": ["Fall armyworm", "Stem borer"], "diseases": ["Leaf blight"]},
        "flowering": {"pests": ["Fall armyworm"], "diseases": ["Downy mildew"]},
    },
    "tomato": {
        "vegetative": {"pests": ["Whitefly", "Aphids"], "diseases": ["Early blight"]},
        "flowering": {"pests": ["Fruit borer"], "diseases": ["Late blight", "Leaf curl virus"]},
    },
}

DEFAULT_PEST_DISEASE = {"pests": ["Generic leaf-eating insects"], "diseases": ["Generic fungal leaf spot"]}


def infer_crop_stage(crop: str, sowing_date_iso: str, today) -> str:
    """Infer crop growth stage from days-since-sowing when not manually set."""
    import datetime as dt

    try:
        sown = dt.date.fromisoformat(sowing_date_iso)
    except (ValueError, TypeError):
        return "vegetative"
    days_elapsed = max(0, (today - sown).days)
    duration = CROP_DURATION_DAYS.get(crop.lower(), 110)
    fraction = min(1.0, days_elapsed / duration) if duration else 0.0

    stage = "sowing"
    for s in CROP_STAGES_ORDER:
        if fraction >= STAGE_BOUNDARIES[s]:
            stage = s
    return stage


def get_water_need(crop: str) -> float:
    return CROP_WATER_NEED_MM_PER_DAY.get(crop.lower(), 5.0)


def get_soil_holding_factor(soil_type: str) -> float:
    return SOIL_WATER_HOLDING.get(soil_type.lower(), 0.6)


def get_pest_disease_knowledge(crop: str, stage: str) -> dict:
    crop_kb = PEST_DISEASE_KNOWLEDGE.get(crop.lower(), {})
    return crop_kb.get(stage.lower(), DEFAULT_PEST_DISEASE)
