import math
import os
import threading
import time

import httpx
from sqlalchemy.orm import Session

_NOMINATIM_LOCK = threading.Lock()
_LAST_NOMINATIM_REQUEST_AT = 0.0
_NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
_NOMINATIM_USER_AGENT = "BloodLink/1.0 (Emergency Blood Donor Coordination; support@bloodlink.local)"


def haversine_km(
    lat1: float | None,
    lng1: float | None,
    lat2: float | None,
    lng2: float | None,
) -> float | None:
    """Return great-circle distance in kilometers, or None if coordinates are missing."""
    meters = haversine_meters(lat1, lng1, lat2, lng2)
    if meters is None:
        return None
    return round(meters / 1000.0, 1)


def haversine_meters(
    lat1: float | None,
    lng1: float | None,
    lat2: float | None,
    lng2: float | None,
) -> float | None:
    """Return great-circle distance in meters, or None if coordinates are missing."""
    if lat1 is None or lng1 is None or lat2 is None or lng2 is None:
        return None
    r_meters = 6371000.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r_meters * c


def estimate_eta_minutes(distance_km: float | None) -> int | None:
    """Estimate rough urban travel ETA assuming 30 km/h average speed."""
    if distance_km is None:
        return None
    return max(1, round((distance_km / 30.0) * 60))


def _nominatim_lookup(query: str) -> tuple[float | None, float | None]:
    """Query OpenStreetMap Nominatim respecting <=1 req/sec and a descriptive User-Agent."""
    global _LAST_NOMINATIM_REQUEST_AT
    if os.getenv("PYTEST_CURRENT_TEST") and not os.getenv("BLOODLINK_ALLOW_LIVE_GEOCODE"):
        return None, None

    with _NOMINATIM_LOCK:
        elapsed = time.monotonic() - _LAST_NOMINATIM_REQUEST_AT
        if _LAST_NOMINATIM_REQUEST_AT > 0 and elapsed < 1.05:
            time.sleep(1.05 - elapsed)
        try:
            res = httpx.get(
                _NOMINATIM_URL,
                params={"q": query, "format": "json", "limit": 1},
                headers={"User-Agent": _NOMINATIM_USER_AGENT},
                timeout=3.0,
            )
            _LAST_NOMINATIM_REQUEST_AT = time.monotonic()
            if res.status_code != 200:
                return None, None
            items = res.json()
            if isinstance(items, list) and items:
                return float(items[0]["lat"]), float(items[0]["lon"])
        except Exception:
            _LAST_NOMINATIM_REQUEST_AT = time.monotonic()
    return None, None


def geocode_address_or_city(
    db: Session,
    address: str | None,
    city: str | None,
) -> tuple[float | None, float | None]:
    """Geocode address or city via DB-cached OpenStreetMap Nominatim lookups."""
    from app.models.location import GeocodeCache

    candidates: list[str] = []
    addr_clean = (address or "").strip()
    city_clean = (city or "").strip()
    if addr_clean and city_clean:
        candidates.append(f"{addr_clean}, {city_clean}")
    if city_clean:
        candidates.append(city_clean)

    for raw_query in candidates:
        key = raw_query.lower()[:255]
        cached = db.query(GeocodeCache).filter(GeocodeCache.query_key == key).first()
        if cached is not None:
            if cached.lat is not None and cached.lng is not None:
                return cached.lat, cached.lng
            continue

        lat, lng = _nominatim_lookup(raw_query)
        if lat is not None and lng is not None:
            db.add(GeocodeCache(query_key=key, lat=lat, lng=lng))
            db.flush()
            return lat, lng

    return None, None


def resolve_hospital_coordinates(
    db: Session,
    hospital_profile,
    request=None,
) -> tuple[float | None, float | None]:
    """Return hospital coordinates from request, profile, or DB-cached Nominatim fallback."""
    if request is not None and request.lat is not None and request.lng is not None:
        if hospital_profile is not None and (hospital_profile.lat is None or hospital_profile.lng is None):
            hospital_profile.lat = request.lat
            hospital_profile.lng = request.lng
        return request.lat, request.lng

    if hospital_profile is not None and hospital_profile.lat is not None and hospital_profile.lng is not None:
        if request is not None and (request.lat is None or request.lng is None):
            request.lat = hospital_profile.lat
            request.lng = hospital_profile.lng
        return hospital_profile.lat, hospital_profile.lng

    address = hospital_profile.address if hospital_profile is not None else None
    city = (
        (request.city if request is not None and request.city else None)
        or (hospital_profile.city if hospital_profile is not None else None)
    )
    lat, lng = geocode_address_or_city(db, address, city)
    if lat is not None and lng is not None:
        if hospital_profile is not None:
            hospital_profile.lat = lat
            hospital_profile.lng = lng
        if request is not None:
            request.lat = lat
            request.lng = lng
        return lat, lng

    return None, None
