"""Async OpenStreetMap Nominatim client with bounded caching for Geocoding."""

from __future__ import annotations

import asyncio
from collections import OrderedDict
from dataclasses import dataclass
import logging
import math
from typing import Any

import aiohttp

from .const import (
    DEFAULT_MAX_CACHE_ENTRIES,
    DEFAULT_TIMEOUT_SECONDS,
    HTTP_USER_AGENT,
    NOMINATIM_SEARCH_URL,
    NOMINATIM_STATUS_URL,
)

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class CachedLocation:
    """Immutable cached geocoding lookup result."""

    latitude: float
    longitude: float
    display_name: str


def calculate_distance_km(
    latitude_a: float,
    longitude_a: float,
    latitude_b: float,
    longitude_b: float,
) -> float:
    """Calculate the great-circle distance between two points in kilometers."""
    earth_radius_km = 6371.0
    delta_latitude = math.radians(latitude_b - latitude_a)
    delta_longitude = math.radians(longitude_b - longitude_a)
    haversine = (
        math.sin(delta_latitude / 2.0) ** 2
        + math.cos(math.radians(latitude_a))
        * math.cos(math.radians(latitude_b))
        * math.sin(delta_longitude / 2.0) ** 2
    )
    central_angle = 2.0 * math.atan2(math.sqrt(haversine), math.sqrt(1.0 - haversine))
    return round(earth_radius_km * central_angle, 3)


def extract_address_candidates(query: str) -> list[str]:
    """Generate prioritized address search candidates, stripping venue prefixes and room suffixes."""
    clean_query = query.strip()
    if not clean_query:
        return []
    candidates = [clean_query]
    if "," in clean_query:
        parts = [part.strip() for part in clean_query.split(",") if part.strip()]
        # Strip leading business/venue prefixes (e.g. ['Clinic', 'Street 4B', '8400 Town', 'Denmark'])
        if len(parts) >= 2:
            candidates.append(", ".join(parts[1:]))
        if len(parts) >= 3:
            candidates.append(", ".join(parts[1:3]))
        # Strip trailing building/room/floor suffixes
        for end_index in range(len(parts) - 1, 0, -1):
            candidates.append(", ".join(parts[:end_index]))

    seen: set[str] = set()
    unique_candidates: list[str] = []
    for candidate in candidates:
        normalized_key = candidate.lower()
        if normalized_key not in seen:
            seen.add(normalized_key)
            unique_candidates.append(candidate)
    return unique_candidates


class NominatimGeocodingClient:
    """Async Nominatim geocoding client using an injected aiohttp session."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
        max_cache_entries: int = DEFAULT_MAX_CACHE_ENTRIES,
    ) -> None:
        """Initialize the client with an injected shared aiohttp session."""
        self._session = session
        self._timeout_seconds = timeout_seconds
        self._max_cache_entries = max_cache_entries
        self._cache: OrderedDict[str, CachedLocation] = OrderedDict()
        self._cache_hits = 0
        self._cache_misses = 0
        self._is_unavailable_logged = False

    @property
    def cache_size(self) -> int:
        """Return the number of cached address entries."""
        return len(self._cache)

    @property
    def cache_hits(self) -> int:
        """Return total in-memory cache hits."""
        return self._cache_hits

    @property
    def cache_misses(self) -> int:
        """Return total external Nominatim lookups."""
        return self._cache_misses

    def _store_in_cache(self, key: str, location: CachedLocation) -> None:
        """Insert or refresh an entry in the bounded LRU cache."""
        normalized_key = key.strip().lower()
        if not normalized_key:
            return
        self._cache[normalized_key] = location
        self._cache.move_to_end(normalized_key)
        while len(self._cache) > self._max_cache_entries:
            self._cache.popitem(last=False)

    def _lookup_in_cache(self, key: str) -> CachedLocation | None:
        """Fetch an entry from the LRU cache if present."""
        normalized_key = key.strip().lower()
        cached = self._cache.get(normalized_key)
        if cached is not None:
            self._cache.move_to_end(normalized_key)
        return cached

    async def async_test_connection(self) -> bool:
        """Verify connectivity to the Nominatim status endpoint."""
        headers = {"User-Agent": HTTP_USER_AGENT, "Accept": "application/json"}
        timeout = aiohttp.ClientTimeout(total=self._timeout_seconds)
        try:
            async with self._session.get(
                NOMINATIM_STATUS_URL,
                params={"format": "json"},
                headers=headers,
                timeout=timeout,
            ) as response:
                return response.status == 200
        except (aiohttp.ClientError, asyncio.TimeoutError):
            return False

    async def async_geocode_address(
        self,
        raw_address: str,
        reference_latitude: float | None = None,
        reference_longitude: float | None = None,
        proximity_threshold_km: float = 0.5,
    ) -> dict[str, Any]:
        """Resolve an address to GPS coordinates and optional proximity metrics."""
        candidates = extract_address_candidates(raw_address)
        if not candidates:
            return {
                "found": False,
                "latitude": None,
                "longitude": None,
                "display_name": None,
                "distance_km": None,
                "is_nearby": False,
                "cached": False,
            }

        # 1. Check bounded LRU cache
        for candidate in candidates:
            cached = self._lookup_in_cache(candidate)
            if cached is not None:
                self._cache_hits += 1
                distance_km = (
                    calculate_distance_km(
                        reference_latitude,
                        reference_longitude,
                        cached.latitude,
                        cached.longitude,
                    )
                    if reference_latitude is not None and reference_longitude is not None
                    else None
                )
                return {
                    "found": True,
                    "latitude": cached.latitude,
                    "longitude": cached.longitude,
                    "display_name": cached.display_name,
                    "distance_km": distance_km,
                    "is_nearby": (
                        distance_km <= proximity_threshold_km
                        if distance_km is not None
                        else False
                    ),
                    "cached": True,
                }

        # 2. Query OpenStreetMap Nominatim
        self._cache_misses += 1
        headers = {"User-Agent": HTTP_USER_AGENT, "Accept": "application/json"}
        timeout = aiohttp.ClientTimeout(total=self._timeout_seconds)

        for candidate in candidates:
            params: dict[str, str] = {
                "q": candidate,
                "format": "json",
                "limit": (
                    "5"
                    if (
                        reference_latitude is not None
                        and reference_longitude is not None
                    )
                    else "1"
                ),
            }
            if reference_latitude is not None and reference_longitude is not None:
                # Bias results toward a ~50 km box around reference coordinates without hard-bounding
                latitude_delta = 0.45
                longitude_delta = 0.75
                params["viewbox"] = (
                    f"{reference_longitude - longitude_delta},"
                    f"{reference_latitude + latitude_delta},"
                    f"{reference_longitude + longitude_delta},"
                    f"{reference_latitude - latitude_delta}"
                )

            try:
                async with self._session.get(
                    NOMINATIM_SEARCH_URL,
                    params=params,
                    headers=headers,
                    timeout=timeout,
                ) as response:
                    if response.status != 200:
                        if not self._is_unavailable_logged:
                            _LOGGER.warning(
                                "Nominatim geocoding service returned HTTP %s",
                                response.status,
                            )
                            self._is_unavailable_logged = True
                        continue

                    if self._is_unavailable_logged:
                        _LOGGER.info("Nominatim geocoding service connection restored")
                        self._is_unavailable_logged = False

                    results = await response.json()
                    if isinstance(results, list) and results:
                        if (
                            reference_latitude is not None
                            and reference_longitude is not None
                            and len(results) > 1
                        ):
                            best_match = min(
                                results,
                                key=lambda item: calculate_distance_km(
                                    reference_latitude,
                                    reference_longitude,
                                    float(item["lat"]),
                                    float(item["lon"]),
                                ),
                            )
                        else:
                            best_match = results[0]

                        found_location = CachedLocation(
                            latitude=float(best_match["lat"]),
                            longitude=float(best_match["lon"]),
                            display_name=str(best_match.get("display_name", "")),
                        )
                        self._store_in_cache(raw_address, found_location)
                        self._store_in_cache(candidate, found_location)

                        distance_km = (
                            calculate_distance_km(
                                reference_latitude,
                                reference_longitude,
                                found_location.latitude,
                                found_location.longitude,
                            )
                            if reference_latitude is not None
                            and reference_longitude is not None
                            else None
                        )
                        return {
                            "found": True,
                            "latitude": found_location.latitude,
                            "longitude": found_location.longitude,
                            "display_name": found_location.display_name,
                            "distance_km": distance_km,
                            "is_nearby": (
                                distance_km <= proximity_threshold_km
                                if distance_km is not None
                                else False
                            ),
                            "cached": False,
                        }
            except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, KeyError) as err:
                if not self._is_unavailable_logged:
                    _LOGGER.warning("Nominatim geocoding query failed: %s", err)
                    self._is_unavailable_logged = True

        return {
            "found": False,
            "latitude": None,
            "longitude": None,
            "display_name": None,
            "distance_km": None,
            "is_nearby": False,
            "cached": False,
        }
