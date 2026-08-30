"""Satellite / remote-sensing data provider (vegetation health, NDVI).

Live path (optional, advanced): Sentinel Hub offers a free evaluation tier
that can compute NDVI from open Sentinel-2 imagery
(https://www.sentinel-hub.com/, https://dataspace.copernicus.eu/ - both
free/open Copernicus data). Wiring a real Sentinel Hub OAuth + Processing
API call is out of scope for this MVP and is left as a documented future
improvement (see README) because per-farm-polygon imagery requests need a
drawn field boundary, which this prototype does not yet collect.

For the hackathon MVP we use a clearly-labeled SIMULATED NDVI model driven
by crop stage + a per-farm deterministic seed, which is explicitly allowed
by the project spec. Nothing here is presented as real satellite
measurement.
"""
from __future__ import annotations

import config
from data.mock_data import mock_ndvi


def get_satellite_data(farm_id: str, crop_stage: str = "") -> dict:
    """Always returns simulated data in this MVP (source='simulated'),
    unless Sentinel Hub credentials are wired in a future version, in
    which case source would be 'live'."""
    if config.HAS_SATELLITE_KEY:
        # Placeholder for a real Sentinel Hub integration. Not implemented
        # in the MVP (requires field polygon drawing) - falls through to
        # simulated data so the app never breaks.
        pass
    return mock_ndvi(farm_id, crop_stage)
