"""Config flow, reconfiguration flow, and options flow for Geocoding."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
)

from .client import NominatimGeocodingClient
from .const import (
    CONF_DEFAULT_PROXIMITY_THRESHOLD_KM,
    CONF_MAX_CACHE_ENTRIES,
    CONF_TIMEOUT_SECONDS,
    DEFAULT_MAX_CACHE_ENTRIES,
    DEFAULT_PROXIMITY_THRESHOLD_KM,
    DEFAULT_TIMEOUT_SECONDS,
    DOMAIN,
)

PROXIMITY_SELECTOR = NumberSelector(
    NumberSelectorConfig(
        min=0.1,
        max=50.0,
        step=0.1,
        unit_of_measurement="km",
        mode=NumberSelectorMode.BOX,
    )
)

TIMEOUT_SELECTOR = NumberSelector(
    NumberSelectorConfig(
        min=2,
        max=30,
        step=1,
        unit_of_measurement="s",
        mode=NumberSelectorMode.BOX,
    )
)

CACHE_SIZE_SELECTOR = NumberSelector(
    NumberSelectorConfig(
        min=25,
        max=2000,
        step=25,
        mode=NumberSelectorMode.BOX,
    )
)


class GeocodingConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle config flow and reconfiguration flow for Geocoding."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Configure the Geocoding service via UI."""
        errors: dict[str, str] = {}

        if user_input is not None:
            client = NominatimGeocodingClient(
                session=async_get_clientsession(self.hass),
                timeout_seconds=int(user_input[CONF_TIMEOUT_SECONDS]),
            )
            if not await client.async_test_connection():
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(DOMAIN)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="Geocoding",
                    data={
                        CONF_DEFAULT_PROXIMITY_THRESHOLD_KM: float(
                            user_input[CONF_DEFAULT_PROXIMITY_THRESHOLD_KM]
                        ),
                        CONF_TIMEOUT_SECONDS: int(user_input[CONF_TIMEOUT_SECONDS]),
                        CONF_MAX_CACHE_ENTRIES: int(user_input[CONF_MAX_CACHE_ENTRIES]),
                    },
                )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_DEFAULT_PROXIMITY_THRESHOLD_KM,
                    default=DEFAULT_PROXIMITY_THRESHOLD_KM,
                ): PROXIMITY_SELECTOR,
                vol.Required(
                    CONF_TIMEOUT_SECONDS, default=DEFAULT_TIMEOUT_SECONDS
                ): TIMEOUT_SELECTOR,
                vol.Required(
                    CONF_MAX_CACHE_ENTRIES, default=DEFAULT_MAX_CACHE_ENTRIES
                ): CACHE_SIZE_SELECTOR,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_import(
        self, user_input: dict[str, Any]
    ) -> ConfigFlowResult:
        """Import legacy YAML geocoding configuration automatically."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title="Geocoding",
            data={
                CONF_DEFAULT_PROXIMITY_THRESHOLD_KM: DEFAULT_PROXIMITY_THRESHOLD_KM,
                CONF_TIMEOUT_SECONDS: DEFAULT_TIMEOUT_SECONDS,
                CONF_MAX_CACHE_ENTRIES: DEFAULT_MAX_CACHE_ENTRIES,
            },
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Reconfigure Geocoding parameters via UI."""
        reconfigure_entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            client = NominatimGeocodingClient(
                session=async_get_clientsession(self.hass),
                timeout_seconds=int(user_input[CONF_TIMEOUT_SECONDS]),
            )
            if not await client.async_test_connection():
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(
                    reconfigure_entry,
                    data_updates={
                        CONF_DEFAULT_PROXIMITY_THRESHOLD_KM: float(
                            user_input[CONF_DEFAULT_PROXIMITY_THRESHOLD_KM]
                        ),
                        CONF_TIMEOUT_SECONDS: int(user_input[CONF_TIMEOUT_SECONDS]),
                        CONF_MAX_CACHE_ENTRIES: int(user_input[CONF_MAX_CACHE_ENTRIES]),
                    },
                )

        def _current(key: str, default: Any) -> Any:
            if key in reconfigure_entry.options:
                return reconfigure_entry.options[key]
            return reconfigure_entry.data.get(key, default)

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_DEFAULT_PROXIMITY_THRESHOLD_KM,
                    default=float(
                        _current(
                            CONF_DEFAULT_PROXIMITY_THRESHOLD_KM,
                            DEFAULT_PROXIMITY_THRESHOLD_KM,
                        )
                    ),
                ): PROXIMITY_SELECTOR,
                vol.Required(
                    CONF_TIMEOUT_SECONDS,
                    default=int(_current(CONF_TIMEOUT_SECONDS, DEFAULT_TIMEOUT_SECONDS)),
                ): TIMEOUT_SELECTOR,
                vol.Required(
                    CONF_MAX_CACHE_ENTRIES,
                    default=int(
                        _current(CONF_MAX_CACHE_ENTRIES, DEFAULT_MAX_CACHE_ENTRIES)
                    ),
                ): CACHE_SIZE_SELECTOR,
            }
        )
        return self.async_show_form(
            step_id="reconfigure", data_schema=schema, errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler."""
        return GeocodingOptionsFlow()


class GeocodingOptionsFlow(OptionsFlow):
    """Handle options updates for Geocoding."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage Geocoding runtime options."""
        if user_input is not None:
            return self.async_create_entry(
                title="",
                data={
                    CONF_DEFAULT_PROXIMITY_THRESHOLD_KM: float(
                        user_input[CONF_DEFAULT_PROXIMITY_THRESHOLD_KM]
                    ),
                    CONF_TIMEOUT_SECONDS: int(user_input[CONF_TIMEOUT_SECONDS]),
                    CONF_MAX_CACHE_ENTRIES: int(user_input[CONF_MAX_CACHE_ENTRIES]),
                },
            )

        def _current(key: str, default: Any) -> Any:
            if key in self.config_entry.options:
                return self.config_entry.options[key]
            return self.config_entry.data.get(key, default)

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_DEFAULT_PROXIMITY_THRESHOLD_KM,
                    default=float(
                        _current(
                            CONF_DEFAULT_PROXIMITY_THRESHOLD_KM,
                            DEFAULT_PROXIMITY_THRESHOLD_KM,
                        )
                    ),
                ): PROXIMITY_SELECTOR,
                vol.Required(
                    CONF_TIMEOUT_SECONDS,
                    default=int(_current(CONF_TIMEOUT_SECONDS, DEFAULT_TIMEOUT_SECONDS)),
                ): TIMEOUT_SELECTOR,
                vol.Required(
                    CONF_MAX_CACHE_ENTRIES,
                    default=int(
                        _current(CONF_MAX_CACHE_ENTRIES, DEFAULT_MAX_CACHE_ENTRIES)
                    ),
                ): CACHE_SIZE_SELECTOR,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
