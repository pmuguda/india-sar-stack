import io
import json
import stat
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError

from connectors.bhoonidhi import (
    BhoonidhiClient,
    BhoonidhiError,
    _safe_error_detail,
    _write_private_json,
    build_search_payload,
    extract_collection_ids,
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.payload


class FakeOpener:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []

    def __call__(self, request, timeout=0):
        self.requests.append((request, timeout))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return FakeResponse(response)


def http_error(status, payload, headers=None):
    return HTTPError(
        url="https://bhoonidhi-api.nrsc.gov.in/data/search",
        code=status,
        msg="error",
        hdrs=headers or {},
        fp=io.BytesIO(json.dumps(payload).encode("utf-8")),
    )


def token(access="access-1", refresh="refresh-1", expires=1200):
    return {
        "access_token": access,
        "refresh_token": refresh,
        "expires_in": expires,
        "token_type": "Bearer",
    }


class BhoonidhiConnectorTests(unittest.TestCase):
    def test_builds_documented_search_payload(self):
        payload = build_search_payload(
            ["EOS-04_SAR-MRS_L2A"],
            datetime_range="2025-01-01T00:00:00Z/2025-12-31T23:59:59Z",
            bbox=[76, 12, 79, 15],
            online_only=True,
            polarization="dh",
            look_direction="right",
            orbit_state="descending",
            limit=50,
        )
        self.assertEqual(payload["collections"], ["EOS-04_SAR-MRS_L2A"])
        self.assertEqual(payload["bbox"], [76.0, 12.0, 79.0, 15.0])
        self.assertEqual(payload["filter-lang"], "cql2-json")
        self.assertEqual(payload["filter"]["op"], "and")
        self.assertEqual(
            [condition["args"][1] for condition in payload["filter"]["args"]],
            ["Y", "DH", "RIGHT", "DESCENDING"],
        )

    def test_rejects_unsafe_or_invalid_search_shapes(self):
        with self.assertRaises(ValueError):
            build_search_payload([], limit=10)
        with self.assertRaises(ValueError):
            build_search_payload(["collection"], limit=501)
        with self.assertRaises(ValueError):
            build_search_payload(["collection"], look_direction="up")
        with self.assertRaises(ValueError):
            build_search_payload(
                ["collection"],
                bbox=[76, 12, 79, 15],
                intersects={"type": "Point", "coordinates": [77, 13]},
            )

    def test_search_requires_authentication(self):
        with self.assertRaisesRegex(BhoonidhiError, "Authenticate before"):
            BhoonidhiClient().search({"collections": ["collection"], "limit": 10})

    def test_authentication_and_refresh_follow_official_payload(self):
        clock = [1000.0]
        opener = FakeOpener(
            token(expires=1200),
            token(access="access-2", refresh="refresh-2", expires=1200),
            {"type": "FeatureCollection", "features": [], "links": []},
        )
        client = BhoonidhiClient(opener=opener, now=lambda: clock[0])
        client.authenticate("user-1", "password-1")
        clock[0] = 2190.0
        client.search({"collections": ["EOS-04_SAR-MRS_L2A"], "limit": 1})

        auth_payload = json.loads(opener.requests[0][0].data)
        refresh_payload = json.loads(opener.requests[1][0].data)
        self.assertEqual(auth_payload["grant_type"], "password")
        self.assertEqual(refresh_payload, {
            "userId": "user-1",
            "refresh_token": "refresh-1",
            "grant_type": "refresh_token",
        })
        self.assertEqual(opener.requests[2][0].get_header("Authorization"), "Bearer access-2")

    def test_search_all_follows_trusted_next_links_and_rate_spaces_pages(self):
        delays = []
        opener = FakeOpener(
            token(),
            {
                "type": "FeatureCollection",
                "features": [{"id": "one"}],
                "links": [{
                    "rel": "next",
                    "href": "https://bhoonidhi-api.nrsc.gov.in/data/search?token=opaque-page",
                }],
            },
            {"type": "FeatureCollection", "features": [{"id": "two"}], "links": []},
        )
        client = BhoonidhiClient(opener=opener, sleep=delays.append)
        client.authenticate("user", "password")
        result = client.search_all({"collections": ["EOS-04_SAR-MRS_L2A"], "limit": 1})

        self.assertEqual([item["id"] for item in result["features"]], ["one", "two"])
        self.assertEqual(result["context"]["pages"], 2)
        self.assertEqual(delays, [1 / 3])
        self.assertEqual(opener.requests[-1][0].get_method(), "GET")

    def test_search_refreshes_once_after_session_expiry_response(self):
        opener = FakeOpener(
            token(),
            http_error(401, {"description": "session expired"}),
            token(access="access-2", refresh="refresh-2"),
            {"type": "FeatureCollection", "features": [], "links": []},
        )
        client = BhoonidhiClient(opener=opener)
        client.authenticate("user", "password")
        client.search({"collections": ["EOS-04_SAR-MRS_L2A"], "limit": 1})
        self.assertEqual(opener.requests[-1][0].get_header("Authorization"), "Bearer access-2")

    def test_search_all_rejects_cross_origin_pagination(self):
        opener = FakeOpener(
            token(),
            {
                "type": "FeatureCollection",
                "features": [],
                "links": [{"rel": "next", "href": "https://attacker.example/steal"}],
            },
        )
        client = BhoonidhiClient(opener=opener)
        client.authenticate("user", "password")
        with self.assertRaisesRegex(BhoonidhiError, "untrusted"):
            client.search_all({"collections": ["EOS-04_SAR-MRS_L2A"], "limit": 1})

    def test_retry_uses_retry_after_without_exposing_error_body(self):
        delays = []
        opener = FakeOpener(
            http_error(429, {"description": "slow down", "access_token": "secret"}, {"Retry-After": "2"}),
            token(),
        )
        BhoonidhiClient(opener=opener, sleep=delays.append).authenticate("user", "password")
        self.assertEqual(delays, [2.0])

    def test_extracts_only_indian_mission_sar_collections(self):
        response = {"collections": [
            {"id": "EOS-04_SAR-MRS_L2A"},
            {"id": "NISAR_SSAR-Beta_GCOV"},
            {"id": "Sentinel-1A_SAR-IW_SLC"},
            "EOS-06_SCAT_1B",
        ]}
        self.assertEqual(
            extract_collection_ids(response),
            ["EOS-04_SAR-MRS_L2A", "NISAR_SSAR-Beta_GCOV"],
        )

    def test_local_catalog_writer_forces_private_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "catalog.json"
            path.write_text("old", encoding="utf-8")
            path.chmod(0o644)
            _write_private_json(path, {"type": "FeatureCollection", "features": []})
            mode = stat.S_IMODE(path.stat().st_mode)
            self.assertEqual(mode, 0o600)
            self.assertEqual(json.loads(path.read_text())["type"], "FeatureCollection")

    def test_error_details_never_echo_tokens(self):
        body = b'{"Description":"Try again later","access_token":"secret-token"}'
        self.assertEqual(_safe_error_detail(body), "Try again later")
        self.assertEqual(_safe_error_detail(b"not-json secret-token"), "")


if __name__ == "__main__":
    unittest.main()
