"""Diagnostics support for the Geocoding integration."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from . import GeocodingConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: GeocodingConfigEntry
) -> dict[str, Any]:
    """Return privacy-safe diagnostics for Geocoding (cached addresses are omitted)."""
    runtime_data = entry.runtime_data
    client = runtime_data.client

    return {
        "entry": {
            "entry_id": entry.entry_id,
            "title": entry.title,
            "data": dict(entry.data),
            "options": dict(entry.options),
        },
        "client": {
            "default_proximity_threshold_km": runtime_data.default_proximity_threshold_km,
            "cache_size": client.cache_size,
            "cache_hits": client.cache_hits,
            "cache_misses": client.cache_misses,
        },
    }
