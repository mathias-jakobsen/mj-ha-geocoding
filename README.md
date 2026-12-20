# Geocoding

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=mathias-jakobsen&repository=mj-ha-geocoding&category=integration)

Custom Home Assistant service integration that resolves street addresses into GPS coordinates via OpenStreetMap Nominatim and calculates proximity to a person, device tracker, or reference coordinate.

## Features

- **Smart address candidate matching**: Automatically strips leading venue/business names and trailing building/room suffixes to improve lookup hit rates on calendar locations.
- **Bounded LRU cache**: Avoids redundant external Nominatim calls while capping memory usage.
- **Proximity bias and calculation**: Biases Nominatim search around a reference coordinate (~50 km viewbox), picks the closest match, and returns distance in km plus `is_nearby`.
- **UI Config Flow, Reconfigure Flow, and Options Flow**: Supports seamless automatic import from legacy `geocoding:` YAML configuration.
- **Multi-language UI and service metadata**: Full English (`en`) and Danish (`da`) translations.

## Action: `geocoding.get_coordinates`

Returns a response dictionary containing `found`, `latitude`, `longitude`, `display_name`, `distance_km`, `is_nearby`, and `cached`.

```yaml
action: geocoding.get_coordinates
data:
  address: "Rådhuspladsen 1, 1550 København, Denmark"
  reference_entity: person.alex
  proximity_threshold_km: 0.5
response_variable: geocoded_location
```

## Installation

### HACS (recommended)

1. Click the **Open in HACS** badge above, or open **HACS -> Custom repositories** in Home Assistant.
2. Add `https://github.com/mathias-jakobsen/mj-ha-geocoding` with category **Integration**.
3. Search for **Geocoding** in HACS and click **Download**.
4. Restart Home Assistant.
5. Add **Geocoding** under **Settings -> Devices & services -> Add integration** (or let existing `geocoding:` YAML import automatically).

### Manual installation

1. Copy `custom_components/geocoding/` into your Home Assistant `/config/custom_components/` directory.
2. Restart Home Assistant.
3. Add **Geocoding** under **Settings -> Devices & services -> Add integration**.

## Configuration parameters

- **Default proximity threshold**: Default radius in km for `is_nearby` when not passed in the action call (default `0.5 km`).
- **Request timeout**: HTTP timeout in seconds for Nominatim queries (default `5 s`).
- **Maximum cached addresses**: Upper bound for the in-memory LRU cache (default `250`).

## Data updates and outage handling

- Queries OpenStreetMap Nominatim only on demand when an address is not already cached.
- Connection failures are logged once until recovery is detected; invalid action parameters raise translated `HomeAssistantError` exceptions.

## Known limitations

- Public OpenStreetMap Nominatim enforces fair-use rate limits (1 request/second) and is intended for low-volume personal automations.

## Troubleshooting

- Download diagnostics from **Settings -> Devices & services -> Geocoding** to inspect cache size, hit/miss statistics, and active configuration (cached addresses and coordinates are never exposed).

## Removal

1. Delete the **Geocoding** entry under **Settings -> Devices & services** (and remove `geocoding:` from YAML packages if present).
2. Uninstall the integration in HACS (or remove `/config/custom_components/geocoding/`) and restart Home Assistant.
