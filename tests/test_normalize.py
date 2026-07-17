import unittest

from connectors.normalize import NormalizationError, normalize_catalog, normalize_feature


def source_feature(**overrides):
    feature = {
        "type": "Feature",
        "stac_version": "1.0.0",
        "id": "E04_TEST_ITEM",
        "collection": "EOS-04_SAR-MRS_L2A",
        "bbox": [76, 12, 78, 14],
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[76, 12], [78, 12], [78, 14], [76, 14], [76, 12]]],
        },
        "properties": {
            "datetime": "2026-07-08T05:30:00Z",
            "Polarization": "HH/HV",
            "Look_Direction": "RIGHT",
            "Node": "DESCENDING",
            "Online": "Y",
            "sat:relative_orbit": 42,
        },
        "links": [{"rel": "self", "href": "https://example.test/item?token=secret"}],
        "assets": {"data": {"href": "https://example.test/data?token=secret"}},
    }
    feature.update(overrides)
    return feature


class BhoonidhiNormalizationTests(unittest.TestCase):
    def test_normalizes_discovery_fields_and_strips_provider_assets(self):
        result = normalize_feature(source_feature())
        properties = result["properties"]
        self.assertEqual(properties["platform"], "eos-04")
        self.assertEqual(properties["sar:polarizations"], ["HH", "HV"])
        self.assertEqual(properties["sar:instrument_mode"], "MRS")
        self.assertEqual(properties["sar:product_type"], "L2A")
        self.assertEqual(properties["sat:orbit_state"], "descending")
        self.assertEqual(properties["sar:observation_direction"], "right")
        self.assertTrue(properties["india_sar:online"])
        self.assertEqual(properties["india_sar:access_status"], "free-account")
        self.assertEqual(properties["india_sar:redistribution_status"], "permitted")
        self.assertEqual(properties["india_sar:attribution"], "ISRO-IRS")
        self.assertIn("bhoonidhi.nrsc.gov.in", properties["india_sar:terms_url"])
        self.assertEqual(result["assets"], {})
        self.assertNotIn("token=secret", str(result))

    def test_keeps_provider_polarization_code_without_inventing_channels(self):
        feature = source_feature()
        feature["properties"]["Polarization"] = "DH"
        result = normalize_feature(feature)
        self.assertNotIn("sar:polarizations", result["properties"])
        self.assertEqual(result["properties"]["india_sar:provider_polarization"], "DH")
        self.assertIn("sar:polarizations", result["properties"]["india_sar:stack_fields_missing"])

    def test_profiles_confirmed_nisar_collection(self):
        feature = source_feature(
            id="NISAR_TEST_ITEM",
            collection="NISAR_SSAR-Beta_GCOV",
        )
        result = normalize_feature(feature)
        self.assertEqual(result["properties"]["platform"], "nisar")
        self.assertEqual(result["properties"]["instruments"], ["S-SAR"])
        self.assertEqual(result["properties"]["sar:frequency_band"], "S")
        self.assertEqual(result["properties"]["sar:product_type"], "GCOV")
        self.assertTrue(result["properties"]["india_sar:joint_mission"])
        self.assertEqual(result["properties"]["india_sar:access_status"], "free-account")
        self.assertEqual(result["properties"]["india_sar:redistribution_status"], "unknown")
        self.assertIn("NASA-ISRO joint mission", result["properties"]["india_sar:attribution"])

    def test_keeps_eos04_fine_resolution_collections_priced_and_link_only(self):
        result = normalize_feature(
            source_feature(collection="EOS-04_SAR-FRS1_L2A", id="E04_FRS1_TEST")
        )
        self.assertEqual(result["properties"]["india_sar:access_status"], "priced")
        self.assertEqual(result["properties"]["india_sar:redistribution_status"], "link-only")

    def test_derives_bbox_and_reports_bad_records_without_copying_them(self):
        valid = source_feature(bbox=None)
        invalid = source_feature(id="BAD", collection="Sentinel-1A_SAR-IW_SLC")
        result = normalize_catalog({"type": "FeatureCollection", "features": [valid, invalid]})
        self.assertEqual(result["features"][0]["bbox"], [76.0, 12.0, 78.0, 14.0])
        self.assertEqual(result["india_sar:normalization"]["normalized"], 1)
        self.assertEqual(result["india_sar:normalization"]["rejected"], 1)
        self.assertEqual(result["india_sar:normalization"]["rejected_items"][0]["id"], "BAD")

    def test_reduces_three_dimensional_stac_bbox_for_two_dimensional_map(self):
        result = normalize_feature(source_feature(bbox=[76, 12, 100, 78, 14, 200]))
        self.assertEqual(result["bbox"], [76.0, 12.0, 78.0, 14.0])

    def test_rejects_missing_minimum_discovery_fields(self):
        with self.assertRaises(NormalizationError):
            normalize_feature({"type": "Feature", "id": "missing"})


if __name__ == "__main__":
    unittest.main()
