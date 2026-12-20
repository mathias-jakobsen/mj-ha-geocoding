# Changelog

All notable changes to Geocoding are documented in this file.

## [v2.0.0] - 2026-12-20

### Added
- **HACS packaging:** Added `hacs.json`, GitHub Actions validation (`hassfest`, `hacs/action`, and asset/translation checks), and standalone repository documentation.
- **Platinum quality scale:** Complete UI config, reconfigure, and options flows (plus automatic legacy YAML import), typed `ConfigEntry.runtime_data`, privacy-safe diagnostics, local brand icons (`256x256` and `512x512`), translated exceptions, and full English and Danish translations.
- **Nominatim geocoding service:** `geocoding.get_coordinates` action with smart address candidate matching, bounded LRU cache, and reference proximity bias and distance calculation.
