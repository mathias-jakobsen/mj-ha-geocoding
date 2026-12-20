"""Constants for the Geocoding integration."""

from __future__ import annotations

DOMAIN = "geocoding"
SERVICE_GET_COORDINATES = "get_coordinates"

# Configuration and options keys
CONF_DEFAULT_PROXIMITY_THRESHOLD_KM = "default_proximity_threshold_km"
CONF_TIMEOUT_SECONDS = "timeout_seconds"
CONF_MAX_CACHE_ENTRIES = "max_cache_entries"

# Defaults
DEFAULT_PROXIMITY_THRESHOLD_KM = 0.5
DEFAULT_TIMEOUT_SECONDS = 5
DEFAULT_MAX_CACHE_ENTRIES = 250

# External API endpoint (OpenStreetMap Nominatim, no API key required)
NOMINATIM_SEARCH_URL = "https://nominatim.openstreetmap.org/search"
NOMINATIM_STATUS_URL = "https://nominatim.openstreetmap.org/status.php"
HTTP_USER_AGENT = "HomeAssistant-Geocoding/2.0 (matjak@homeassistant.local)"
