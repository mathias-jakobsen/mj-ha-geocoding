# Geocoding Guidelines (Master Rulebook)

All AI interactions, Python modules, translations, workflows, and documentation in this repository MUST strictly adhere to this Master Rulebook.

---

## 1. Core mandates (Mandatory across all files)

### 1.1 Casing: Sentence case everywhere
- All documentation, README text, UI labels, config flow titles, descriptions, service fields, option labels, changelog entries, and comments MUST use **Sentence case**.
- **Exceptions**: Proper nouns, brand names (`Home Assistant`, `HACS`, `OpenStreetMap`, `Nominatim`, `GPS`, `LRU`, `HTTP`, `GitHub`), and integration display names in `manifest.json` follow standard capitalization.

### 1.2 Strict prohibition of emojis (NO EMOJIS)
- Do NOT use emojis anywhere in Python, YAML, JSON, Markdown, commit messages, release notes, or code comments. Use Material Design Icons (`mdi:`) for all UI icons.

### 1.3 100% generic & shareable (Zero personal data)
- NEVER hardcode personal entity IDs, private street addresses, personal GPS coordinates, or installation-specific identifiers anywhere in code, docs, or `services.yaml` examples.
- NEVER expose cached addresses or coordinates in `diagnostics.py`.

### 1.4 Mandatory approval before mutating audits or architectural shifts
- During reviews, audits, or design discussions, present findings and proposed changes first and execute edits only after explicit user approval.

### 1.5 Architectural soundness & anti-patch mandate
- **Zero symptom treatment**: Never apply defensive fallback patches to paper over architectural flaws or parsing bugs. Diagnose and fix the root cause cleanly.
- **Semantic purity**: Every variable, helper, and condition must have one clear, unambiguous responsibility.

---

## 2. Home Assistant Platinum Quality Scale & brand assets

This integration targets Home Assistant **Integration Quality Scale Platinum** (`quality_scale: "platinum"` in `manifest.json` and documented in `custom_components/geocoding/quality_scale.yaml`).

- **Local brand icons (mandatory)**: Maintain transparent lossless PNGs in `custom_components/geocoding/brand/icon.png` (`256x256`) and `brand/icon@2x.png` (`512x512`).
- **Pure async I/O (`async-dependency`)**: Zero blocking calls on the Home Assistant event loop.
- **Shared web session (`inject-websession`)**: Always reuse `async_get_clientsession(hass)`. Never instantiate isolated `aiohttp.ClientSession` objects.
- **Strict typing (`strict-typing`)**: Every Python module MUST start with `from __future__ import annotations` and include complete type annotations including typed `ConfigEntry.runtime_data`.
- **Service action standards (`action-setup`, `action-exceptions`, `exception-translations`)**: Register actions in `async_setup`, validate inputs strictly, and raise translated `HomeAssistantError` exceptions on invalid parameters or missing reference entities.
- **Full EN + DA translation parity**: Keep `strings.json`, `translations/en.json`, and `translations/da.json` 100 % aligned on every key.

---

## 3. Variable naming conventions

- Use **full, clear English words** (`snake_case` in Python, YAML, and translation keys). Cryptic abbreviations (`cnt`, `tgt`, `cfg`, `val`, `res`) are forbidden in new or refactored code.
- Prefix boolean flags with `is_`, `has_`, or `should_`.
- Suffix counts and units clearly (`_count`, `_seconds`, `_km`, `_entries`).

---

## 4. Validation, SemVer & HACS release workflow

- **Mandatory local checks before committing**:
  - Compile all Python modules (`python3 -m py_compile custom_components/geocoding/*.py`).
  - Verify JSON validity and 100 % key parity across `strings.json`, `translations/en.json`, and `translations/da.json`.
  - Confirm `manifest.json` `"version"` matches `CHANGELOG.md` and the upcoming GitHub release tag (`vX.Y.Z`).
- **GitHub Actions**: `.github/workflows/validate.yaml` enforces `hassfest`, `hacs/action`, syntax checks, translation parity, and brand icon checks.
- **Semantic versioning**:
  - `PATCH` (`X.Y.Z`): Bug fixes, address parsing improvements, or translation/copy polish.
  - `MINOR` (`X.Y.0`): Backwards-compatible new optional action parameters, response fields, or options.
  - `MAJOR` (`X.0.0`): Breaking service schema or response changes (require explicit user approval).
- **Multi-root development**: When opened alongside `mj-ha-config` in `mj-ha-ecosystem.code-workspace`, verify compatibility with any automations or scripts calling `geocoding.get_coordinates`.
