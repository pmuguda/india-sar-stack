import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class RepositoryContractTests(unittest.TestCase):
    def test_schema_is_valid_json_with_required_access_fields(self):
        schema = json.loads((ROOT / "schemas" / "sar-scene.schema.json").read_text())
        required = schema["properties"]["properties"]["required"]
        self.assertIn("india_sar:access_status", required)
        self.assertIn("india_sar:redistribution_status", required)
        self.assertIn("india_sar:source_record_url", required)

    def test_license_boundary_is_explicit(self):
        policy = (ROOT / "DATA_LICENSES.md").read_text()
        self.assertIn("Free access is not the same as an open redistribution license", policy)
        self.assertIn("No imagery mirroring", policy)
        self.assertIn("NISAR S-band", policy)

    def test_readme_marks_project_unofficial_and_nisar_joint(self):
        readme = (ROOT / "README.md").read_text()
        self.assertIn("unofficial", readme.lower())
        self.assertIn("NASA-ISRO joint mission", readme)
        self.assertIn("candidate stack", readme.lower())

    def test_demo_catalog_is_synthetic_and_contains_no_assets(self):
        catalog = json.loads((ROOT / "data" / "demo-catalog.json").read_text())
        self.assertTrue(catalog["india_sar:synthetic"])
        self.assertGreater(len(catalog["features"]), 0)
        for feature in catalog["features"]:
            self.assertTrue(feature["id"].startswith("DEMO-"))
            self.assertTrue(feature["properties"]["india_sar:synthetic"])
            self.assertEqual(feature["properties"]["india_sar:source_portal"], "synthetic-demo")
            self.assertEqual(feature["assets"], {})

    def test_source_registry_records_terms_and_avoids_blanket_permission(self):
        registry = json.loads((ROOT / "data" / "sources.json").read_text())
        live_sources = [source for source in registry["sources"] if source["id"] != "synthetic-demo"]
        self.assertTrue(live_sources)
        self.assertTrue(all(source.get("terms_url") for source in live_sources))
        bhoonidhi = next(source for source in live_sources if source["id"] == "bhoonidhi")
        self.assertEqual(bhoonidhi["redistribution_status"], "collection-dependent")
        self.assertEqual(
            bhoonidhi["collection_policy"]["NISAR_SSAR-*"]["redistribution_status"],
            "unknown",
        )
        self.assertEqual(
            bhoonidhi["collection_policy"]["EOS-04_SAR-FRS1_* / EOS-04_SAR-FRS2_*"]["redistribution_status"],
            "link-only",
        )

    def test_actions_ingestion_is_metadata_only_and_free_open_scoped(self):
        workflow = (ROOT / ".github" / "workflows" / "bhoonidhi-ingest.yml").read_text()
        self.assertIn("secrets.BHOONIDHI_USER_ID", workflow)
        self.assertIn("secrets.BHOONIDHI_PASSWORD", workflow)
        self.assertIn("EOS-04_SAR-MRS_*|EOS-04_SAR-CRS_*", workflow)
        self.assertIn("--output data/local-catalog.json", workflow)
        self.assertIn("actions/upload-artifact@v4", workflow)
        self.assertNotIn("--raw", workflow)
        self.assertNotIn("NISAR_SSAR-Beta", workflow)


if __name__ == "__main__":
    unittest.main()
