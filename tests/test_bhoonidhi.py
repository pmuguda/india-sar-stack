import unittest

from connectors.bhoonidhi import (
    BhoonidhiClient,
    BhoonidhiError,
    _safe_error_detail,
    build_search_payload,
)


class BhoonidhiConnectorTests(unittest.TestCase):
    def test_builds_documented_search_payload(self):
        payload = build_search_payload(
            ["EOS-04_SAR-MRS_L2A"],
            datetime_range="2025-01-01T00:00:00Z/2025-12-31T23:59:59Z",
            bbox=[76, 12, 79, 15],
            online_only=True,
            limit=50,
        )
        self.assertEqual(payload["collections"], ["EOS-04_SAR-MRS_L2A"])
        self.assertEqual(payload["bbox"], [76.0, 12.0, 79.0, 15.0])
        self.assertEqual(payload["filter-lang"], "cql2-json")
        self.assertEqual(payload["filter"]["args"][1], "Y")

    def test_rejects_unsafe_or_invalid_search_shapes(self):
        with self.assertRaises(ValueError):
            build_search_payload([], limit=10)
        with self.assertRaises(ValueError):
            build_search_payload(["collection"], limit=501)
        with self.assertRaises(ValueError):
            build_search_payload(
                ["collection"],
                bbox=[76, 12, 79, 15],
                intersects={"type": "Point", "coordinates": [77, 13]},
            )

    def test_search_requires_authentication(self):
        with self.assertRaisesRegex(BhoonidhiError, "Authenticate before searching"):
            BhoonidhiClient().search({"collections": ["collection"], "limit": 10})

    def test_error_details_never_echo_tokens(self):
        body = b'{"Description":"Try again later","access_token":"secret-token"}'
        self.assertEqual(_safe_error_detail(body), "Try again later")
        self.assertEqual(_safe_error_detail(b"not-json secret-token"), "")


if __name__ == "__main__":
    unittest.main()
