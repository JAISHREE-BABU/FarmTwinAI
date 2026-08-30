"""Tests: data providers fall back to mock/demo data when live APIs are
unavailable (Demo Mode is forced on for all tests via conftest.py)."""
from data.market import get_market_data
from data.satellite import get_satellite_data
from data.weather import get_weather


def test_weather_falls_back_to_mock():
    result = get_weather("FARM_X", "Nowhere Land", "vegetative")
    assert result["source"] == "mock"
    assert "temperature_c" in result
    assert isinstance(result["forecast"], list)


def test_satellite_is_simulated():
    result = get_satellite_data("FARM_X", "flowering")
    assert result["source"] == "simulated"
    assert 0.0 <= result["ndvi"] <= 1.0


def test_market_falls_back_to_csv_or_mock():
    result = get_market_data("FARM_X", "Paddy")
    assert result["source"] in ("historical_csv", "mock")
    assert result["price_per_quintal"] > 0


def test_market_unknown_crop_falls_back_to_mock():
    result = get_market_data("FARM_X", "Dragonfruit")
    assert result["source"] == "mock"
    assert result["price_per_quintal"] > 0
