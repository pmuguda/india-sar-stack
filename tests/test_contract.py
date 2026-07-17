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

    def test_data_directory_contains_no_provider_payloads(self):
        allowed = {ROOT / "data" / "README.md"}
        actual = {path for path in (ROOT / "data").rglob("*") if path.is_file()}
        self.assertEqual(actual, allowed)


if __name__ == "__main__":
    unittest.main()
