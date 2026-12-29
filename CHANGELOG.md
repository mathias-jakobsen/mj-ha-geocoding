# Changelog

All notable changes to Geocoding are documented in this file.

## [v2.0.1] - 2026-12-29

### Improved
- **Home Assistant Marketplace categories and Platinum test coverage:** Added official Home Assistant integration categories (`presence_location`, `helpers`) to `manifest.json`, added offline unit tests covering all Platinum `quality_scale.yaml` rules, and standardized GitHub and service action documentation.

## [v2.0.0] - 2026-12-20

### Added
- **HACS packaging:** Added `hacs.json`, GitHub Actions validation (`hassfest`, `hacs/action`, and asset/translation checks), and standalone repository documentation.
- **Platinum quality scale:** Complete UI config, reconfigure, and options flows (plus automatic legacy YAML import), typed `ConfigEntry.runtime_data`, privacy-safe diagnostics, local brand icons (`256x256` and `512x512`), translated exceptions, and full English and Danish translations.
- **Nominatim geocoding service:** `geocoding.get_coordinates` action with smart address candidate matching, bounded LRU cache, and reference proximity bias and distance calculation.
