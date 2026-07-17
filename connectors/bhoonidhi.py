"""Credential-safe Bhoonidhi collection discovery and STAC search client.

The client follows the official NRSC API contract. Credentials and tokens stay in
memory, pagination links are restricted to the official API origin, and asset
downloads are intentionally outside this module's scope.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Sequence
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from connectors.normalize import normalize_catalog


API_ORIGIN = "https://bhoonidhi-api.nrsc.gov.in"
AUTH_URL = f"{API_ORIGIN}/auth/token"
COLLECTIONS_URL = f"{API_ORIGIN}/data/collections"
SEARCH_URL = f"{API_ORIGIN}/data/search"
MAX_SEARCH_LIMIT = 500
RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})
DEFAULT_LOCAL_CATALOG = Path("data/local-catalog.json")


class BhoonidhiError(RuntimeError):
    """Raised for local validation, authentication, or remote API failures."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class TokenInfo:
    expires_in: int | None
    token_type: str


@dataclass
class _TokenSession:
    access_token: str
    refresh_token: str | None
    expires_at: float | None

    def is_fresh(self, now: float, leeway_seconds: float = 30.0) -> bool:
        return self.expires_at is None or now + leeway_seconds < self.expires_at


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


def _trusted_api_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme == "https" and parsed.netloc == "bhoonidhi-api.nrsc.gov.in"


def _retry_delay(error: HTTPError, attempt: int) -> float:
    retry_after = error.headers.get("Retry-After") if error.headers else None
    if retry_after:
        try:
            return min(max(float(retry_after), 0.0), 60.0)
        except ValueError:
            pass
    return min(2**attempt, 30)


def build_search_payload(
    collections: Sequence[str],
    *,
    datetime_range: str | None = None,
    bbox: Sequence[float] | None = None,
    intersects: dict[str, Any] | None = None,
    limit: int = 100,
    online_only: bool = False,
    polarization: str | None = None,
    look_direction: str | None = None,
    orbit_state: str | None = None,
) -> dict[str, Any]:
    """Build a documented Bhoonidhi STAC search request."""

    cleaned_collections = [value.strip() for value in collections if value.strip()]
    if not cleaned_collections:
        raise ValueError("At least one collection is required")
    if not 1 <= limit <= MAX_SEARCH_LIMIT:
        raise ValueError(f"limit must be between 1 and {MAX_SEARCH_LIMIT}")
    if bbox is not None and intersects is not None:
        raise ValueError("Use either bbox or intersects, not both")
    if look_direction and look_direction.lower() not in {"left", "right"}:
        raise ValueError("look_direction must be left or right")
    if orbit_state and orbit_state.lower() not in {"ascending", "descending"}:
        raise ValueError("orbit_state must be ascending or descending")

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
    filters: list[dict[str, Any]] = []
    if online_only:
        filters.append({"args": [{"property": "Online"}, "Y"], "op": "eq"})
    if polarization and polarization.strip():
        filters.append(
            {"args": [{"property": "Polarization"}, polarization.strip().upper()], "op": "eq"}
        )
    if look_direction:
        filters.append(
            {"args": [{"property": "Look_Direction"}, look_direction.upper()], "op": "eq"}
        )
    if orbit_state:
        filters.append({"args": [{"property": "Node"}, orbit_state.upper()], "op": "eq"})
    if filters:
        payload["filter"] = filters[0] if len(filters) == 1 else {"args": filters, "op": "and"}
        payload["filter-lang"] = "cql2-json"
    return payload


def in_scope_sar_collection(collection_id: str) -> bool:
    """Return whether a live Bhoonidhi collection belongs in this project."""

    return collection_id.startswith(("EOS-04_SAR-", "NISAR_SSAR-"))


def extract_collection_ids(response: dict[str, Any]) -> list[str]:
    """Extract Indian SAR IDs from a STAC collections response."""

    collections = response.get("collections")
    if not isinstance(collections, list):
        raise BhoonidhiError("Collections response did not contain a collections list")
    identifiers: list[str] = []
    for collection in collections:
        if isinstance(collection, str):
            identifier = collection
        elif isinstance(collection, dict):
            identifier = collection.get("id")
        else:
            continue
        if isinstance(identifier, str) and in_scope_sar_collection(identifier):
            identifiers.append(identifier)
    return sorted(set(identifiers))


class BhoonidhiClient:
    """In-memory Bhoonidhi session for authenticated STAC discovery."""

    def __init__(
        self,
        *,
        timeout: float = 30.0,
        max_retries: int = 2,
        opener: Callable[..., Any] = urlopen,
        sleep: Callable[[float], None] = time.sleep,
        now: Callable[[], float] = time.time,
    ) -> None:
        self.timeout = timeout
        self.max_retries = max_retries
        self._opener = opener
        self._sleep = sleep
        self._now = now
        self._user_id: str | None = None
        self._session: _TokenSession | None = None

    def _request_json(
        self,
        method: str,
        url: str,
        payload: dict[str, Any] | None = None,
        *,
        bearer_token: str | None = None,
    ) -> dict[str, Any]:
        if not _trusted_api_url(url):
            raise BhoonidhiError("Refusing a request outside the official Bhoonidhi API origin")
        method = method.upper()
        if method not in {"GET", "POST"}:
            raise BhoonidhiError(f"Unsupported Bhoonidhi request method: {method}")

        headers = {
            "Accept": "application/json",
            "User-Agent": "india-sar-stack/0.2 (+https://github.com/pmuguda/india-sar-stack)",
        }
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode("utf-8")
        if bearer_token:
            headers["Authorization"] = f"Bearer {bearer_token}"

        for attempt in range(self.max_retries + 1):
            request = Request(url, data=data, headers=headers, method=method)
            try:
                with self._opener(request, timeout=self.timeout) as response:
                    body = response.read()
                break
            except HTTPError as error:
                raw_error = error.read(4096)
                if error.code in RETRYABLE_STATUS_CODES and attempt < self.max_retries:
                    self._sleep(_retry_delay(error, attempt))
                    continue
                detail = _safe_error_detail(raw_error)
                suffix = f": {detail}" if detail else ""
                raise BhoonidhiError(
                    f"Bhoonidhi returned HTTP {error.code}{suffix}", status_code=error.code
                ) from error
            except URLError as error:
                raise BhoonidhiError(f"Could not reach Bhoonidhi: {error.reason}") from error
        else:  # pragma: no cover - loop exits through break or exception
            raise BhoonidhiError("Bhoonidhi request retries were exhausted")

        try:
            result = json.loads(body)
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise BhoonidhiError("Bhoonidhi returned a non-JSON response") from error
        if not isinstance(result, dict):
            raise BhoonidhiError("Bhoonidhi returned an unexpected response shape")
        return result

    def _install_session(self, response: dict[str, Any]) -> TokenInfo:
        access_token = response.get("access_token")
        if not isinstance(access_token, str) or not access_token:
            raise BhoonidhiError("Authentication response did not contain an access token")
        refresh_token = response.get("refresh_token")
        expires_in = response.get("expires_in")
        valid_expires_in = expires_in if isinstance(expires_in, int) and expires_in > 0 else None
        self._session = _TokenSession(
            access_token=access_token,
            refresh_token=refresh_token if isinstance(refresh_token, str) and refresh_token else None,
            expires_at=self._now() + valid_expires_in if valid_expires_in else None,
        )
        return TokenInfo(
            expires_in=valid_expires_in,
            token_type=str(response.get("token_type", "Bearer")),
        )

    def authenticate(self, user_id: str, password: str) -> TokenInfo:
        if not user_id or not password:
            raise ValueError("Both user_id and password are required")
        response = self._request_json(
            "POST",
            AUTH_URL,
            {"userId": user_id, "password": password, "grant_type": "password"},
        )
        self._user_id = user_id
        return self._install_session(response)

    def refresh(self) -> TokenInfo:
        if self._session is None or self._user_id is None or not self._session.refresh_token:
            raise BhoonidhiError("No refresh token is available; authenticate again")
        response = self._request_json(
            "POST",
            AUTH_URL,
            {
                "userId": self._user_id,
                "refresh_token": self._session.refresh_token,
                "grant_type": "refresh_token",
            },
        )
        return self._install_session(response)

    def _access_token(self) -> str:
        if self._session is None:
            raise BhoonidhiError("Authenticate before calling the catalog")
        if not self._session.is_fresh(self._now()):
            self.refresh()
        assert self._session is not None
        return self._session.access_token

    def _authorized_json(
        self,
        method: str,
        url: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        token = self._access_token()
        try:
            return self._request_json(method, url, payload, bearer_token=token)
        except BhoonidhiError as error:
            if error.status_code != 401 or self._session is None or not self._session.refresh_token:
                raise
            self.refresh()
            assert self._session is not None
            return self._request_json(
                method,
                url,
                payload,
                bearer_token=self._session.access_token,
            )

    def collections(self) -> dict[str, Any]:
        return self._authorized_json("GET", COLLECTIONS_URL)

    def search(self, payload: dict[str, Any]) -> dict[str, Any]:
        response = self._authorized_json("POST", SEARCH_URL, payload)
        self._validate_feature_collection(response)
        return response

    @staticmethod
    def _validate_feature_collection(response: dict[str, Any]) -> None:
        if response.get("type") != "FeatureCollection" or not isinstance(
            response.get("features"), list
        ):
            raise BhoonidhiError("Search response is not a STAC FeatureCollection")

    @staticmethod
    def _next_link(response: dict[str, Any]) -> tuple[str, str, dict[str, Any] | None] | None:
        links = response.get("links", [])
        if not isinstance(links, list):
            return None
        for link in links:
            if not isinstance(link, dict) or link.get("rel") != "next":
                continue
            href = link.get("href")
            if not isinstance(href, str) or not _trusted_api_url(href):
                raise BhoonidhiError("Refusing an untrusted Bhoonidhi pagination link")
            method = str(link.get("method", "GET")).upper()
            if method not in {"GET", "POST"}:
                raise BhoonidhiError("Unsupported pagination link method")
            body = link.get("body")
            if body is not None and not isinstance(body, dict):
                raise BhoonidhiError("Unsupported pagination link body")
            return href, method, body
        return None

    def search_all(self, payload: dict[str, Any], *, max_pages: int = 20) -> dict[str, Any]:
        if max_pages < 1:
            raise ValueError("max_pages must be at least 1")
        response = self.search(payload)
        features = list(response["features"])
        page_count = 1
        next_link = self._next_link(response)
        while next_link is not None:
            if page_count >= max_pages:
                raise BhoonidhiError(
                    f"Search has more than {max_pages} pages; increase --max-pages deliberately"
                )
            self._sleep(1 / 3)
            href, method, body = next_link
            response = self._authorized_json(method, href, body)
            self._validate_feature_collection(response)
            features.extend(response["features"])
            page_count += 1
            next_link = self._next_link(response)
        return {
            "type": "FeatureCollection",
            "context": {"returned": len(features), "pages": page_count},
            "features": features,
            "links": [],
        }


def _credentials() -> tuple[str, str]:
    user_id = os.environ.get("BHOONIDHI_USER_ID", "")
    password = os.environ.get("BHOONIDHI_PASSWORD", "")
    if not user_id or not password:
        raise BhoonidhiError(
            "Set BHOONIDHI_USER_ID and BHOONIDHI_PASSWORD in your local environment."
        )
    return user_id, password


def _write_private_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.fchmod(descriptor, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2)
        stream.write("\n")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Pull Indian SAR metadata from Bhoonidhi without exposing credentials."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    collections = commands.add_parser(
        "collections", description="List live EOS-04 and NISAR S-SAR collection IDs."
    )
    collections.add_argument("--all", action="store_true", help="Show every provider collection")

    search = commands.add_parser("search", description="Search and normalize acquisition metadata.")
    search.add_argument("--collection", action="append", required=True, dest="collections")
    search.add_argument("--datetime", dest="datetime_range")
    search.add_argument(
        "--bbox", nargs=4, type=float, metavar=("WEST", "SOUTH", "EAST", "NORTH")
    )
    search.add_argument("--limit", type=int, default=100, help="Items per page (maximum 500)")
    search.add_argument("--online-only", action="store_true")
    search.add_argument(
        "--polarization", help="Provider polarization code or value, for example DH or HH"
    )
    search.add_argument("--look", choices=("left", "right"), dest="look_direction")
    search.add_argument("--orbit", choices=("ascending", "descending"), dest="orbit_state")
    search.add_argument("--all-pages", action="store_true")
    search.add_argument("--max-pages", type=int, default=20)
    search.add_argument("--dry-run", action="store_true", help="Print the request without authenticating")
    search.add_argument(
        "--output", type=Path, default=DEFAULT_LOCAL_CATALOG, help="Ignored local normalized catalog"
    )
    search.add_argument(
        "--raw", action="store_true", help="Write the provider response to stdout; never to a file"
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    client = BhoonidhiClient()
    try:
        if args.command == "collections":
            user_id, password = _credentials()
            client.authenticate(user_id, password)
            response = client.collections()
            result: Any = response if args.all else extract_collection_ids(response)
            json.dump(result, sys.stdout, indent=2)
            sys.stdout.write("\n")
            return 0

        payload = build_search_payload(
            args.collections,
            datetime_range=args.datetime_range,
            bbox=args.bbox,
            limit=args.limit,
            online_only=args.online_only,
            polarization=args.polarization,
            look_direction=args.look_direction,
            orbit_state=args.orbit_state,
        )
        if args.dry_run:
            json.dump(payload, sys.stdout, indent=2)
            sys.stdout.write("\n")
            return 0

        user_id, password = _credentials()
        client.authenticate(user_id, password)
        response = (
            client.search_all(payload, max_pages=args.max_pages)
            if args.all_pages
            else client.search(payload)
        )
        if args.raw:
            json.dump(response, sys.stdout, indent=2)
            sys.stdout.write("\n")
        else:
            normalized = normalize_catalog(response)
            _write_private_json(args.output, normalized)
            summary = normalized["india_sar:normalization"]
            print(
                f"Wrote {summary['normalized']} normalized acquisitions to {args.output} "
                f"({summary['rejected']} rejected)."
            )
        return 0
    except (BhoonidhiError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
