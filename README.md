<img src="custom_components/geocoding/brand/icon.png" alt="Geocoding icon" width="64" height="64">

# Geocoding

[![Latest release](https://img.shields.io/github/v/release/mathias-jakobsen/mj-ha-geocoding)](https://github.com/mathias-jakobsen/mj-ha-geocoding/releases)
[![Validate](https://github.com/mathias-jakobsen/mj-ha-geocoding/actions/workflows/validate.yaml/badge.svg)](https://github.com/mathias-jakobsen/mj-ha-geocoding/actions/workflows/validate.yaml)
[![License](https://img.shields.io/github/license/mathias-jakobsen/mj-ha-geocoding)](LICENSE)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=mathias-jakobsen&repository=mj-ha-geocoding&category=integration)

Turn street addresses (such as calendar event locations) into GPS coordinates directly in Home Assistant automations, and check how close a person or device is to that location. Powered by OpenStreetMap Nominatim with smart caching and zero API keys required.

## Features

- **Smart calendar address matching**: Automatically cleans up venue names and room/building suffixes so messy calendar locations resolve reliably.
- **Built-in proximity checks**: Optionally pass a `person`, `device_tracker`, or reference coordinate to bias search results nearby (~50 km viewbox) and get both `distance_km` and `is_nearby`.
- **Fast local caching**: Uses a bounded in-memory LRU cache to avoid repeat lookups to Nominatim.
- **UI setup and legacy YAML import**: Configured cleanly through Home Assistant's UI with automatic import from legacy `geocoding:` YAML configuration.
- **Full English and Danish UI**: Translated config flow, options, actions, and error messages in both English and Danish.

## Installation

### Install with HACS (recommended)

1. Click the **Open in HACS** button above (or open **HACS -> Custom repositories** and add `https://github.com/mathias-jakobsen/mj-ha-geocoding` with category **Integration**).
2. Search for **Geocoding** in HACS and click **Download**.
3. Restart Home Assistant.
4. Go to **Settings -> Devices & services -> Add integration** and search for **Geocoding** (existing `geocoding:` YAML entries import automatically).

<details>
<summary>Manual installation</summary>

1. Copy `custom_components/geocoding/` into your Home Assistant `/config/custom_components/` directory.
2. Restart Home Assistant.
3. Go to **Settings -> Devices & services -> Add integration** and search for **Geocoding**.

</details>

## Configuration

Configure defaults during setup or update them anytime via **Configure** or **Reconfigure**:

- **Default proximity threshold**: Radius in km used to determine `is_nearby` when not specified in the action call (default `0.5 km`).
- **Request timeout**: HTTP timeout in seconds for Nominatim lookups (default `5 s`).
- **Maximum cached addresses**: Upper bound for the in-memory LRU cache (default `250`).

## Actions and examples

### `geocoding.get_coordinates`

Convert a street address or calendar location into GPS coordinates and optionally calculate its distance to a person, device tracker, or reference point. Requires `response_variable`.

| Parameter | Required | Default | Description |
| :--- | :--- | :--- | :--- |
| `address` | Yes | — | Street address or location text to look up. |
| `reference_entity` | No | — | Optional `person` or `device_tracker` entity used to bias results nearby and calculate distance. |
| `latitude` | No | — | Optional reference latitude (`-90` to `90`) if `reference_entity` is not provided. |
| `longitude` | No | — | Optional reference longitude (`-180` to `180`) if `reference_entity` is not provided. |
| `proximity_threshold_km` | No | Entry default (`0.5 km`) | Maximum distance in km (`0.1`–`50.0`) to mark `is_nearby` as `true`. |

**Response data**: Returns `found`, `latitude`, `longitude`, `display_name`, `distance_km`, `is_nearby`, and `cached`.

```yaml
action: geocoding.get_coordinates
data:
  address: "Rådhuspladsen 1, 1550 København, Denmark"
  reference_entity: person.alex
  proximity_threshold_km: 0.5
response_variable: geocoded_location
```

## Data updates

- Geocoding is an on-demand service integration with zero background polling; it queries OpenStreetMap Nominatim only when a requested address is not already in cache.
- Connection failures are logged once until recovery is detected, and invalid parameters raise translated `HomeAssistantError` exceptions.

## Known limitations

- Public OpenStreetMap Nominatim enforces fair-use rate limits (1 request/second) and is intended for low-volume personal automations.

## Troubleshooting

- **Address not found**: Include city or country in the address string, or pass `reference_entity` so Nominatim biases results toward your area.
- **Inspecting cache and settings**: Download diagnostics from **Settings -> Devices & services -> Geocoding** (three-dot menu -> **Download diagnostics**) to inspect cache size, hit/miss statistics, and active configuration (cached addresses and coordinates are never exposed).

## Removal

1. Go to **Settings -> Devices & services -> Geocoding** and delete the entry (and remove `geocoding:` from YAML packages if present).
2. Uninstall the integration in HACS (or delete `/config/custom_components/geocoding/`) and restart Home Assistant.

## License

Licensed under the [MIT License](LICENSE).
