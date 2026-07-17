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

    def test_source_registry_keeps_live_connectors_conservative(self):
        registry = json.loads((ROOT / "data" / "sources.json").read_text())
        live_sources = [source for source in registry["sources"] if source["id"] != "synthetic-demo"]
        self.assertTrue(live_sources)
        self.assertTrue(all(source["redistribution_status"] == "unknown" for source in live_sources))


if __name__ == "__main__":
    unittest.main()
