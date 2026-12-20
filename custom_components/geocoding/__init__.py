"""The Geocoding integration for Home Assistant."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import SOURCE_IMPORT, ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import homeassistant.helpers.config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .client import NominatimGeocodingClient
from .const import (
    CONF_DEFAULT_PROXIMITY_THRESHOLD_KM,
    CONF_MAX_CACHE_ENTRIES,
    CONF_TIMEOUT_SECONDS,
    DEFAULT_MAX_CACHE_ENTRIES,
    DEFAULT_PROXIMITY_THRESHOLD_KM,
    DEFAULT_TIMEOUT_SECONDS,
    DOMAIN,
    SERVICE_GET_COORDINATES,
)

CONFIG_SCHEMA = cv.empty_config_schema(DOMAIN)

SERVICE_GET_COORDINATES_SCHEMA = vol.Schema(
    {
        vol.Required("address"): cv.string,
        vol.Optional("reference_entity"): cv.entity_id,
        vol.Optional("latitude"): vol.Coerce(float),
        vol.Optional("longitude"): vol.Coerce(float),
        vol.Optional("proximity_threshold_km"): vol.Coerce(float),
    }
)


@dataclass
class GeocodingRuntimeData:
    """Runtime data stored on the Geocoding config entry."""

    client: NominatimGeocodingClient
    default_proximity_threshold_km: float


type GeocodingConfigEntry = ConfigEntry[GeocodingRuntimeData]


def _get_active_runtime_data(hass: HomeAssistant) -> GeocodingRuntimeData | None:
    """Return runtime data from the loaded Geocoding config entry, if present."""
    entries = hass.config_entries.async_entries(DOMAIN)
    for entry in entries:
        if hasattr(entry, "runtime_data") and entry.runtime_data is not None:
            return entry.runtime_data
    return None


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register Geocoding actions and import legacy YAML configuration if present."""

    async def async_handle_get_coordinates(call: ServiceCall) -> ServiceResponse:
        """Handle geocoding.get_coordinates service execution."""
        raw_address = str(call.data["address"])
        reference_entity_id: str | None = call.data.get("reference_entity")
        reference_latitude: float | None = call.data.get("latitude")
        reference_longitude: float | None = call.data.get("longitude")

        runtime_data = _get_active_runtime_data(hass)
        if runtime_data is not None:
            client = runtime_data.client
            default_threshold = runtime_data.default_proximity_threshold_km
        else:
            # Fallback client if service is called before config entry import completes
            domain_store: dict[str, Any] = hass.data.setdefault(DOMAIN, {})
            client = domain_store.get("fallback_client")
            if client is None:
                client = NominatimGeocodingClient(async_get_clientsession(hass))
                domain_store["fallback_client"] = client
            default_threshold = DEFAULT_PROXIMITY_THRESHOLD_KM

        proximity_threshold = float(
            call.data.get("proximity_threshold_km", default_threshold)
        )
        if proximity_threshold <= 0:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="invalid_proximity_threshold",
            )

        # Resolve reference coordinates from entity if not explicitly provided
        if (reference_latitude is None or reference_longitude is None) and reference_entity_id:
            entity_state = hass.states.get(reference_entity_id)
            if entity_state is None:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="reference_entity_not_found",
                    translation_placeholders={"entity_id": reference_entity_id},
                )
            raw_lat = entity_state.attributes.get("latitude")
            raw_lon = entity_state.attributes.get("longitude")
            if raw_lat is not None and raw_lon is not None:
                reference_latitude = float(raw_lat)
                reference_longitude = float(raw_lon)

        return await client.async_geocode_address(
            raw_address=raw_address,
            reference_latitude=reference_latitude,
            reference_longitude=reference_longitude,
            proximity_threshold_km=proximity_threshold,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_GET_COORDINATES):
        hass.services.async_register(
            DOMAIN,
            SERVICE_GET_COORDINATES,
            async_handle_get_coordinates,
            schema=SERVICE_GET_COORDINATES_SCHEMA,
            supports_response=SupportsResponse.ONLY,
        )

    # Seamlessly import legacy `geocoding:` YAML into a UI config entry
    if DOMAIN in config and not hass.config_entries.async_entries(DOMAIN):
        hass.async_create_task(
            hass.config_entries.flow.async_init(
                DOMAIN, context={"source": SOURCE_IMPORT}, data={}
            )
        )

    return True


async def async_setup_entry(
    hass: HomeAssistant, entry: GeocodingConfigEntry
) -> bool:
    """Set up Geocoding from a config entry."""
    timeout_seconds = int(
        entry.options.get(
            CONF_TIMEOUT_SECONDS,
            entry.data.get(CONF_TIMEOUT_SECONDS, DEFAULT_TIMEOUT_SECONDS),
        )
    )
    max_cache_entries = int(
        entry.options.get(
            CONF_MAX_CACHE_ENTRIES,
            entry.data.get(CONF_MAX_CACHE_ENTRIES, DEFAULT_MAX_CACHE_ENTRIES),
        )
    )
    default_proximity = float(
        entry.options.get(
            CONF_DEFAULT_PROXIMITY_THRESHOLD_KM,
            entry.data.get(
                CONF_DEFAULT_PROXIMITY_THRESHOLD_KM, DEFAULT_PROXIMITY_THRESHOLD_KM
            ),
        )
    )

    client = NominatimGeocodingClient(
        session=async_get_clientsession(hass),
        timeout_seconds=timeout_seconds,
        max_cache_entries=max_cache_entries,
    )

    entry.runtime_data = GeocodingRuntimeData(
        client=client,
        default_proximity_threshold_km=default_proximity,
    )
    entry.async_on_unload(entry.add_update_listener(_async_options_update_listener))
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: GeocodingConfigEntry
) -> bool:
    """Unload a Geocoding config entry."""
    hass.data.pop(DOMAIN, None)
    return True


async def _async_options_update_listener(
    hass: HomeAssistant, entry: GeocodingConfigEntry
) -> None:
    """Reload Geocoding when options change."""
    await hass.config_entries.async_reload(entry.entry_id)
