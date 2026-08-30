"""Market price data provider.

Live path: data.gov.in's Agmarknet "Variety-wise Daily Market Prices" API
is free and open (https://data.gov.in/resource/variety-wise-daily-market-prices-data-commodity
- requires a free data.gov.in API key, generous free quota).

Fallback chain when the live call is unavailable/unconfigured/fails:
  1. Bundled historical CSV (data_samples/market.csv)
  2. Deterministic mock data (data/mock_data.py)
The app never crashes because of missing market data.
"""
from __future__ import annotations

import csv

import requests

import config
from data.mock_data import mock_market

AGMARKNET_URL = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"


def get_market_data(farm_id: str, crop: str) -> dict:
    if config.HAS_MARKET_KEY:
        try:
            return _fetch_live_market(crop)
        except Exception:
            pass

    csv_result = _read_market_csv(crop)
    if csv_result:
        return csv_result

    return mock_market(farm_id, crop)


def _fetch_live_market(crop: str) -> dict:
    params = {
        "api-key": config.MARKET_API_KEY,
        "format": "json",
        "limit": 20,
        "filters[commodity]": crop.title(),
    }
    resp = requests.get(AGMARKNET_URL, params=params, timeout=config.HTTP_TIMEOUT_SECONDS)
    resp.raise_for_status()
    records = resp.json().get("records", [])
    if not records:
        raise ValueError("No live market records returned")

    prices = [float(r.get("modal_price", 0) or 0) for r in records if r.get("modal_price")]
    if not prices:
        raise ValueError("No usable price fields")

    price = prices[0]
    hist_avg = sum(prices) / len(prices)
    trend_pct = round((price - hist_avg) / hist_avg * 100, 1) if hist_avg else 0.0
    trend = "rising" if trend_pct > 3 else "falling" if trend_pct < -3 else "stable"
    return {
        "source": "live",
        "crop": crop,
        "price_per_quintal": price,
        "historical_avg_price": round(hist_avg, 2),
        "price_trend": trend,
        "trend_pct": trend_pct,
        "demand": "medium",
        "market_risk": "high" if trend == "falling" else "low" if trend == "rising" else "medium",
    }


def _read_market_csv(crop: str) -> dict | None:
    path = config.DATA_DIR / "market.csv"
    if not path.exists():
        return None
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("crop", "").strip().lower() == crop.strip().lower():
                rows.append(row)
    if not rows:
        return None
    rows.sort(key=lambda r: r.get("date", ""))
    prices = [float(r["price_per_quintal"]) for r in rows]
    price = prices[-1]
    hist_avg = sum(prices) / len(prices)
    trend_pct = round((price - hist_avg) / hist_avg * 100, 1) if hist_avg else 0.0
    trend = "rising" if trend_pct > 3 else "falling" if trend_pct < -3 else "stable"
    return {
        "source": "historical_csv",
        "crop": crop,
        "price_per_quintal": price,
        "historical_avg_price": round(hist_avg, 2),
        "price_trend": trend,
        "trend_pct": trend_pct,
        "demand": "medium",
        "market_risk": "high" if trend == "falling" else "low" if trend == "rising" else "medium",
    }
