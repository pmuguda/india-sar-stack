import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]


class AssetParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.references = []
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if values.get("id"):
            self.ids.append(values["id"])
        for attribute in ("href", "src"):
            reference = values.get(attribute)
            if reference:
                self.references.append(reference)
                if tag == "script" and attribute == "src":
                    self.scripts.append(reference)


class WebAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser = AssetParser()
        cls.parser.feed((ROOT / "index.html").read_text())

    def test_dom_ids_are_unique(self):
        self.assertEqual(len(self.parser.ids), len(set(self.parser.ids)))

    def test_local_assets_exist(self):
        local_references = [
            reference
            for reference in self.parser.references
            if not urlparse(reference).scheme and not reference.startswith("#")
        ]
        missing = [reference for reference in local_references if not (ROOT / reference).is_file()]
        self.assertEqual(missing, [])

    def test_catalog_logic_loads_before_application(self):
        self.assertLess(
            self.parser.scripts.index("js/catalog.js"),
            self.parser.scripts.index("js/app.js"),
        )


if __name__ == "__main__":
    unittest.main()
