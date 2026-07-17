"""Conservative Bhoonidhi STAC-to-india-sar-stack normalization.

Only fields needed for discovery are retained. Provider assets, arbitrary links,
and unrecognized properties are dropped so local output cannot become an accidental
mirror or preserve signed URLs.
"""

from __future__ import annotations

import re
from typing import Any, Iterable
from urllib.parse import quote


ITEM_URL_ROOT = "https://bhoonidhi-api.nrsc.gov.in/data/collections"
BHOONIDHI_TERMS_URL = "https://bhoonidhi.nrsc.gov.in/bhoonidhi/htmls/TnC.html"
BHOONIDHI_TERMS_REVIEWED_AT = "2026-07-18"
STACK_FIELDS = (
    "sar:polarizations",
    "sar:instrument_mode",
    "sar:product_type",
    "sar:observation_direction",
    "sat:orbit_state",
    "sat:relative_orbit",
)
CANONICAL_POLARIZATIONS = frozenset({"HH", "HV", "VH", "VV"})


class NormalizationError(ValueError):
    """Raised when a source feature lacks minimum discovery metadata."""


def _numbers(value: Any) -> Iterable[float]:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        yield float(value)
    elif isinstance(value, list):
        for child in value:
            yield from _numbers(child)


def _geometry_bbox(geometry: dict[str, Any]) -> list[float]:
    coordinates = geometry.get("coordinates")
    values = list(_numbers(coordinates))
    if len(values) < 2 or len(values) % 2:
        raise NormalizationError("geometry coordinates cannot produce a bounding box")
    longitudes = values[0::2]
    latitudes = values[1::2]
    return [min(longitudes), min(latitudes), max(longitudes), max(latitudes)]


def _valid_bbox(value: Any) -> list[float] | None:
    if not isinstance(value, list) or len(value) not in {4, 6}:
        return None
    if any(not isinstance(item, (int, float)) or isinstance(item, bool) for item in value):
        return None
    bbox = [float(item) for item in value]
    if len(bbox) == 6:
        bbox = [bbox[0], bbox[1], bbox[3], bbox[4]]
    if bbox[0] > bbox[2] or bbox[1] > bbox[3]:
        return None
    return bbox


def _collection_profile(collection: str) -> dict[str, Any]:
    if collection.startswith("EOS-04_SAR-"):
        suffix = collection.removeprefix("EOS-04_SAR-")
        parts = suffix.split("_")
        mode = parts[0]
        product = "_".join(parts[1:]) or None
        free_open = mode in {"MRS", "CRS"}
        return {
            "platform": "eos-04",
            "instruments": ["SAR"],
            "sar:frequency_band": "C",
            "sar:instrument_mode": mode,
            "sar:product_type": product,
            "india_sar:joint_mission": False,
            "india_sar:access_status": "free-account" if free_open else "priced",
            "india_sar:redistribution_status": "permitted" if free_open else "link-only",
            "india_sar:attribution": "ISRO-IRS",
            "india_sar:terms_url": BHOONIDHI_TERMS_URL,
            "india_sar:terms_reviewed_at": BHOONIDHI_TERMS_REVIEWED_AT,
            "india_sar:license_basis": (
                "bhoonidhi-eula-free-open-irs"
                if free_open
                else "bhoonidhi-eula-priced-irs-link-only-project-policy"
            ),
        }
    if collection.startswith("NISAR_SSAR-"):
        product = collection.rsplit("_", 1)[-1]
        return {
            "platform": "nisar",
            "instruments": ["S-SAR"],
            "sar:frequency_band": "S",
            "sar:instrument_mode": "SweepSAR",
            "sar:product_type": product,
            "india_sar:joint_mission": True,
            "india_sar:access_status": "free-account",
            "india_sar:redistribution_status": "unknown",
            "india_sar:attribution": "ISRO-IRS; NASA-ISRO joint mission",
            "india_sar:terms_url": BHOONIDHI_TERMS_URL,
            "india_sar:terms_reviewed_at": BHOONIDHI_TERMS_REVIEWED_AT,
            "india_sar:license_basis": "joint-mission-provider-terms-unverified",
        }
    raise NormalizationError(f"collection is outside project scope: {collection}")


def _canonical_polarizations(value: Any) -> list[str]:
    values = value if isinstance(value, list) else [value]
    result: set[str] = set()
    for candidate in values:
        if not isinstance(candidate, str):
            continue
        tokens = re.split(r"[^A-Za-z]+", candidate.upper())
        result.update(token for token in tokens if token in CANONICAL_POLARIZATIONS)
    return sorted(result)


def _property(source: dict[str, Any], standard: str, provider: str) -> Any:
    return source.get(standard, source.get(provider))


def normalize_feature(feature: dict[str, Any]) -> dict[str, Any]:
    if feature.get("type") != "Feature":
        raise NormalizationError("record is not a GeoJSON Feature")
    identifier = feature.get("id")
    collection = feature.get("collection")
    geometry = feature.get("geometry")
    source_properties = feature.get("properties")
    if not isinstance(identifier, str) or not identifier:
        raise NormalizationError("feature id is missing")
    if not isinstance(collection, str) or not collection:
        raise NormalizationError("feature collection is missing")
    if not isinstance(geometry, dict) or not geometry.get("type") or "coordinates" not in geometry:
        raise NormalizationError("feature geometry is missing")
    if not isinstance(source_properties, dict):
        raise NormalizationError("feature properties are missing")
    acquired = source_properties.get("datetime")
    if not isinstance(acquired, str) or not acquired:
        raise NormalizationError("feature datetime is missing")

    properties: dict[str, Any] = {
        "datetime": acquired,
        **_collection_profile(collection),
        "india_sar:source_portal": "bhoonidhi",
        "india_sar:source_record_url": (
            f"{ITEM_URL_ROOT}/{quote(collection, safe='')}/items/{quote(identifier, safe='')}"
        ),
        "india_sar:synthetic": False,
    }

    raw_polarization = _property(source_properties, "sar:polarizations", "Polarization")
    polarizations = _canonical_polarizations(raw_polarization)
    if polarizations:
        properties["sar:polarizations"] = polarizations
    if isinstance(raw_polarization, str) and raw_polarization:
        properties["india_sar:provider_polarization"] = raw_polarization

    look = _property(source_properties, "sar:observation_direction", "Look_Direction")
    if isinstance(look, str) and look.lower() in {"left", "right"}:
        properties["sar:observation_direction"] = look.lower()

    orbit = _property(source_properties, "sat:orbit_state", "Node")
    if isinstance(orbit, str) and orbit.lower() in {"ascending", "descending"}:
        properties["sat:orbit_state"] = orbit.lower()

    relative_orbit = source_properties.get("sat:relative_orbit")
    if isinstance(relative_orbit, int) and not isinstance(relative_orbit, bool) and relative_orbit >= 0:
        properties["sat:relative_orbit"] = relative_orbit

    incidence = source_properties.get("view:incidence_angle")
    if isinstance(incidence, (int, float)) and not isinstance(incidence, bool) and 0 <= incidence <= 90:
        properties["view:incidence_angle"] = float(incidence)

    online = source_properties.get("Online")
    if isinstance(online, str) and online.upper() in {"Y", "N"}:
        properties["india_sar:online"] = online.upper() == "Y"

    properties["india_sar:stack_fields_missing"] = sorted(
        field
        for field in STACK_FIELDS
        if properties.get(field) is None or properties.get(field) == "" or properties.get(field) == []
    )

    bbox = _valid_bbox(feature.get("bbox")) or _geometry_bbox(geometry)
    return {
        "type": "Feature",
        "stac_version": str(feature.get("stac_version", "1.0.0")),
        "id": identifier,
        "collection": collection,
        "bbox": bbox,
        "geometry": geometry,
        "properties": properties,
        "links": [
            {
                "rel": "via",
                "href": properties["india_sar:source_record_url"],
                "title": "Official Bhoonidhi source record",
            }
        ],
        "assets": {},
    }


def normalize_catalog(response: dict[str, Any]) -> dict[str, Any]:
    features = response.get("features")
    if response.get("type") != "FeatureCollection" or not isinstance(features, list):
        raise NormalizationError("source response is not a FeatureCollection")
    normalized: list[dict[str, Any]] = []
    rejected: list[dict[str, str]] = []
    for index, feature in enumerate(features):
        if not isinstance(feature, dict):
            rejected.append({"id": f"index:{index}", "reason": "record is not an object"})
            continue
        try:
            normalized.append(normalize_feature(feature))
        except NormalizationError as error:
            identifier = feature.get("id")
            rejected.append(
                {"id": identifier if isinstance(identifier, str) else f"index:{index}", "reason": str(error)}
            )
    return {
        "type": "FeatureCollection",
        "name": "Local normalized Bhoonidhi SAR acquisition catalog",
        "license": "various",
        "india_sar:synthetic": False,
        "india_sar:local_only": True,
        "india_sar:normalization": {
            "received": len(features),
            "normalized": len(normalized),
            "rejected": len(rejected),
            "rejected_items": rejected,
        },
        "features": normalized,
    }
