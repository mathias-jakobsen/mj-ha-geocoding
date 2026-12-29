"""Unit tests for Geocoding client address cleanup, LRU caching, and config flow."""

from __future__ import annotations

import sys
import types
from typing import Any
import unittest


def _install_stubs() -> None:
    if "homeassistant.const" in sys.modules:
        return

    def _mk(name: str) -> types.ModuleType:
        mod = types.ModuleType(name)
        sys.modules[name] = mod
        return mod

    _mk("homeassistant")
    _mk("homeassistant.const")
    core = _mk("homeassistant.core")
    exceptions = _mk("homeassistant.exceptions")
    config_entries = _mk("homeassistant.config_entries")
    _mk("homeassistant.helpers")
    aiohttp_client = _mk("homeassistant.helpers.aiohttp_client")
    cv = _mk("homeassistant.helpers.config_validation")
    selector = _mk("homeassistant.helpers.selector")
    typing_mod = _mk("homeassistant.helpers.typing")

    if "aiohttp" not in sys.modules:
        aio = _mk("aiohttp")
        aio.ClientSession = object
        aio.ClientError = Exception
        aio.ClientTimeout = lambda **kw: kw

    if "voluptuous" not in sys.modules:
        vol = _mk("voluptuous")

        class _M:
            def __init__(self, key: Any, default: Any = None, description: Any = None) -> None:
                self.schema = key
                self.default = default

        vol.Schema = lambda s: (lambda d: d)
        vol.Optional = _M
        vol.Required = _M
        vol.Coerce = lambda t: t

    core.HomeAssistant = object
    core.ServiceCall = object
    core.ServiceResponse = dict
    core.SupportsResponse = types.SimpleNamespace(ONLY="only")
    core.callback = lambda fn: fn
    exceptions.HomeAssistantError = Exception
    cv.empty_config_schema = lambda d: (lambda c: c)
    cv.string = str
    cv.entity_id = str
    typing_mod.ConfigType = dict
    config_entries.SOURCE_IMPORT = "import"

    class _Flow:
        def __init__(self) -> None:
            self.hass: Any = None
            self.config_entry: Any = None
            self._reconfigure_entry: Any = None

        async def async_set_unique_id(self, uid: str) -> None:
            self._uid = uid

        def _abort_if_unique_id_configured(self) -> None:
            return None

        def _get_reconfigure_entry(self) -> Any:
            return self._reconfigure_entry

        def async_show_form(self, **kwargs: Any) -> dict[str, Any]:
            return {"type": "form", **kwargs}

        def async_create_entry(self, **kwargs: Any) -> dict[str, Any]:
            return {"type": "create_entry", **kwargs}

        def async_update_reload_and_abort(self, entry: Any, **kwargs: Any) -> dict[str, Any]:
            return {"type": "abort", "reason": "reconfigure_successful"}

    class _ConfigFlow(_Flow):
        def __init_subclass__(cls, **kwargs: Any) -> None:
            super().__init_subclass__()

    config_entries.ConfigEntry = object
    config_entries.ConfigFlow = _ConfigFlow
    config_entries.ConfigFlowResult = dict
    config_entries.OptionsFlow = _Flow
    aiohttp_client.async_get_clientsession = lambda hass: object()

    class _Sel:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

    selector.NumberSelector = _Sel
    selector.NumberSelectorConfig = _Sel
    selector.NumberSelectorMode = types.SimpleNamespace(BOX="box")


_install_stubs()

from custom_components.geocoding.client import (  # noqa: E402
    CachedLocation,
    NominatimGeocodingClient,
    calculate_distance_km,
    extract_address_candidates,
)
from custom_components.geocoding.config_flow import (  # noqa: E402
    GeocodingOptionsFlow,
)
from custom_components.geocoding.const import (  # noqa: E402
    CONF_DEFAULT_PROXIMITY_THRESHOLD_KM,
    CONF_MAX_CACHE_ENTRIES,
    CONF_TIMEOUT_SECONDS,
)


class TestGeocoding(unittest.IsolatedAsyncioTestCase):
    """Verify address candidate extraction, distance math, LRU eviction, and options flow."""

    def test_extract_address_candidates_and_distance(self) -> None:
        candidates = extract_address_candidates("Clinic, Main Street 10, 8000 Aarhus, Denmark")
        self.assertEqual(candidates[0], "Clinic, Main Street 10, 8000 Aarhus, Denmark")
        self.assertIn("Main Street 10, 8000 Aarhus, Denmark", candidates)
        self.assertIn("Main Street 10, 8000 Aarhus", candidates)
        self.assertEqual(extract_address_candidates("   "), [])

        # Distance between identical coordinates is 0
        self.assertEqual(calculate_distance_km(56.16, 10.20, 56.16, 10.20), 0.0)
        # Copenhagen to Odense ~140 km
        dist = calculate_distance_km(55.6761, 12.5683, 55.4038, 10.4024)
        self.assertGreater(dist, 130.0)
        self.assertLess(dist, 155.0)

    def test_lru_cache_eviction(self) -> None:
        client = NominatimGeocodingClient(object(), max_cache_entries=2)  # type: ignore[arg-type]
        client._store_in_cache("addr_1", CachedLocation(1.0, 2.0, "One"))
        client._store_in_cache("addr_2", CachedLocation(3.0, 4.0, "Two"))
        client._store_in_cache("addr_3", CachedLocation(5.0, 6.0, "Three"))
        self.assertEqual(client.cache_size, 2)

    async def test_options_flow_roundtrip(self) -> None:
        flow = GeocodingOptionsFlow()
        flow.config_entry = types.SimpleNamespace(data={}, options={})
        form = await flow.async_step_init()
        self.assertEqual(form["type"], "form")
        saved = await flow.async_step_init(
            {
                CONF_DEFAULT_PROXIMITY_THRESHOLD_KM: 3.5,
                CONF_TIMEOUT_SECONDS: 15,
                CONF_MAX_CACHE_ENTRIES: 250,
            }
        )
        self.assertEqual(saved["type"], "create_entry")
        self.assertEqual(saved["data"][CONF_MAX_CACHE_ENTRIES], 250)


if __name__ == "__main__":
    unittest.main()
