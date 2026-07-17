"""Minimal, credential-safe Bhoonidhi catalog search client.

This module deliberately implements authentication and STAC search only. It does
not download, cache, or republish provider assets or metadata.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from typing import Any, Callable, Sequence
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


AUTH_URL = "https://bhoonidhi-api.nrsc.gov.in/auth/token"
SEARCH_URL = "https://bhoonidhi-api.nrsc.gov.in/data/search"
MAX_SEARCH_LIMIT = 500


class BhoonidhiError(RuntimeError):
    """Raised for local validation, authentication, or remote API failures."""


@dataclass(frozen=True)
class TokenInfo:
    expires_in: int | None
    token_type: str


def _safe_error_detail(raw_body: bytes) -> str:
    """Return useful provider error text without echoing tokens or credentials."""

    try:
        payload = json.loads(raw_body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return ""
    if not isinstance(payload, dict):
        return ""
    for key in ("Description", "description", "Action", "action", "error"):
        value = payload.get(key)
        if isinstance(value, str) and value:
            return value[:300]
    return ""


def build_search_payload(
    collections: Sequence[str],
    *,
    datetime_range: str | None = None,
    bbox: Sequence[float] | None = None,
    intersects: dict[str, Any] | None = None,
    limit: int = 100,
    online_only: bool = False,
) -> dict[str, Any]:
    """Build a documented Bhoonidhi STAC search request."""

    cleaned_collections = [value.strip() for value in collections if value.strip()]
    if not cleaned_collections:
        raise ValueError("At least one collection is required")
    if not 1 <= limit <= MAX_SEARCH_LIMIT:
        raise ValueError(f"limit must be between 1 and {MAX_SEARCH_LIMIT}")
    if bbox is not None and intersects is not None:
        raise ValueError("Use either bbox or intersects, not both")

    payload: dict[str, Any] = {
        "collections": cleaned_collections,
        "limit": limit,
    }
    if datetime_range:
        payload["datetime"] = datetime_range
    if bbox is not None:
        if len(bbox) != 4:
            raise ValueError("bbox must contain west, south, east, north")
        west, south, east, north = (float(value) for value in bbox)
        if west >= east or south >= north:
            raise ValueError("bbox bounds must be ordered west, south, east, north")
        payload["bbox"] = [west, south, east, north]
    if intersects is not None:
        if "type" not in intersects or "coordinates" not in intersects:
            raise ValueError("intersects must be a GeoJSON geometry")
        payload["intersects"] = intersects
    if online_only:
        payload["filter"] = {
            "args": [{"property": "Online"}, "Y"],
            "op": "eq",
        }
        payload["filter-lang"] = "cql2-json"
    return payload


class BhoonidhiClient:
    """In-memory Bhoonidhi session for authenticated STAC searches."""

    def __init__(
        self,
        *,
        timeout: float = 30.0,
        opener: Callable[..., Any] = urlopen,
    ) -> None:
        self.timeout = timeout
        self._opener = opener
        self._access_token: str | None = None

    def _post_json(
        self,
        url: str,
        payload: dict[str, Any],
        *,
        bearer_token: str | None = None,
    ) -> dict[str, Any]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "india-sar-stack/0.1 (+https://github.com/pmuguda/india-sar-stack)",
        }
        if bearer_token:
            headers["Authorization"] = f"Bearer {bearer_token}"

        request = Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with self._opener(request, timeout=self.timeout) as response:
                body = response.read()
        except HTTPError as error:
            detail = _safe_error_detail(error.read(4096))
            suffix = f": {detail}" if detail else ""
            raise BhoonidhiError(f"Bhoonidhi returned HTTP {error.code}{suffix}") from error
        except URLError as error:
            raise BhoonidhiError(f"Could not reach Bhoonidhi: {error.reason}") from error

        try:
            result = json.loads(body)
        except json.JSONDecodeError as error:
            raise BhoonidhiError("Bhoonidhi returned a non-JSON response") from error
        if not isinstance(result, dict):
            raise BhoonidhiError("Bhoonidhi returned an unexpected response shape")
        return result

    def authenticate(self, user_id: str, password: str) -> TokenInfo:
        if not user_id or not password:
            raise ValueError("Both user_id and password are required")
        response = self._post_json(
            AUTH_URL,
            {"userId": user_id, "password": password, "grant_type": "password"},
        )
        access_token = response.get("access_token")
        if not isinstance(access_token, str) or not access_token:
            raise BhoonidhiError("Authentication response did not contain an access token")
        self._access_token = access_token
        expires_in = response.get("expires_in")
        return TokenInfo(
            expires_in=expires_in if isinstance(expires_in, int) else None,
            token_type=str(response.get("token_type", "Bearer")),
        )

    def search(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self._access_token is None:
            raise BhoonidhiError("Authenticate before searching")
        response = self._post_json(SEARCH_URL, payload, bearer_token=self._access_token)
        if response.get("type") != "FeatureCollection" or not isinstance(response.get("features"), list):
            raise BhoonidhiError("Search response is not a STAC FeatureCollection")
        return response


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Search Bhoonidhi without exposing credentials to browser code."
    )
    parser.add_argument("--collection", action="append", required=True, dest="collections")
    parser.add_argument("--datetime", dest="datetime_range")
    parser.add_argument("--bbox", nargs=4, type=float, metavar=("WEST", "SOUTH", "EAST", "NORTH"))
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--online-only", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    user_id = os.environ.get("BHOONIDHI_USER_ID", "")
    password = os.environ.get("BHOONIDHI_PASSWORD", "")
    if not user_id or not password:
        print(
            "Set BHOONIDHI_USER_ID and BHOONIDHI_PASSWORD in your local environment.",
            file=sys.stderr,
        )
        return 2

    payload = build_search_payload(
        args.collections,
        datetime_range=args.datetime_range,
        bbox=args.bbox,
        limit=args.limit,
        online_only=args.online_only,
    )
    client = BhoonidhiClient()
    try:
        client.authenticate(user_id, password)
        result = client.search(payload)
    except BhoonidhiError as error:
        print(str(error), file=sys.stderr)
        return 1
    json.dump(result, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
