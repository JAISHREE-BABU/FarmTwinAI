"""Market Agent: analyzes current price, historical price, demand and
trend to assess market risk and selling opportunity."""
from __future__ import annotations

from digital_twin.farm_model import FarmDigitalTwin
from services.llm_service import get_llm_service


def run(twin: FarmDigitalTwin, market_raw: dict) -> dict:
    price = market_raw.get("price_per_quintal", 0)
    hist_avg = market_raw.get("historical_avg_price", 0)
    trend = market_raw.get("price_trend", "stable")
    demand = market_raw.get("demand", "medium")
    risk = market_raw.get("market_risk", "medium")

    evidence = [
        f"Current price: ₹{price:.0f}/quintal",
        f"Historical average: ₹{hist_avg:.0f}/quintal",
        f"Price trend: {trend}",
        f"Demand: {demand}",
    ]

    selling_window = (
        "Favorable - consider selling soon" if trend == "rising" else
        "Wait if possible - prices may recover" if trend == "falling" else
        "Neutral - monitor for a better window"
    )

    mock_reco = {
        "rising": "Prices are rising - selling soon could be favorable.",
        "falling": "Prices are falling - consider holding stock if storage allows.",
        "stable": "Prices are stable - sell based on your storage and cash-flow needs.",
    }[trend]

    recommendation = get_llm_service().generate(
        system_prompt="You are an agri-market advisor. Reply in one short, plain sentence.",
        user_prompt=f"Crop: {twin.crop}, current price: {price}, trend: {trend}, demand: {demand}. "
                    f"Give one selling-timing recommendation.",
        mock_fallback=mock_reco,
    )

    confidence = 0.8 if market_raw.get("source") == "live" else 0.65

    return {
        "market_trend": trend,
        "market_risk": risk,
        "selling_window": selling_window,
        "recommendation": recommendation,
        "confidence": confidence,
        "evidence": evidence,
        "data_source": market_raw.get("source", "mock"),
    }
