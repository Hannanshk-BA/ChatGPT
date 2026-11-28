import importlib.util
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "verify_catalogue.py"
SPEC = importlib.util.spec_from_file_location("verify_catalogue", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class CatalogueValidationTests(unittest.TestCase):
    def test_repository_catalogue_is_valid(self):
        import json

        catalogue = MODULE.CATALOGUE
        data = json.loads(catalogue.read_text(encoding="utf-8"))
        self.assertEqual([], MODULE.validate(data))

    def test_rejects_non_osi_or_unreviewed_license(self):
        data = {
            "schema_version": 1,
            "tools": [{
                "id": "bad-tool",
                "name": "Bad Tool",
                "category": "test",
                "repository": "https://example.com/repo",
                "license": {
                    "spdx_id": "Commons-Clause",
                    "osi_approved": True,
                    "evidence": "https://example.com/repo/LICENSE"
                },
                "evaluation_use": "test",
                "status": "candidate"
            }]
        }
        errors = MODULE.validate(data)
        self.assertTrue(any("unapproved or unreviewed" in item for item in errors))

    def test_rejects_duplicate_ids(self):
        data = {
            "schema_version": 1,
            "tools": [
                {"id": "same", "name": "One", "category": "test",
                 "repository": "https://example.com/one",
                 "license": {"spdx_id": "MIT", "osi_approved": True,
                             "evidence": "https://example.com/one/LICENSE"},
                 "evaluation_use": "test", "status": "candidate"},
                {"id": "same", "name": "Two", "category": "test",
                 "repository": "https://example.com/two",
                 "license": {"spdx_id": "MIT", "osi_approved": True,
                             "evidence": "https://example.com/two/LICENSE"},
                 "evaluation_use": "test", "status": "candidate"}
            ]
        }
        errors = MODULE.validate(data)
        self.assertTrue(any("duplicated" in item for item in errors))


if __name__ == "__main__":
    unittest.main()
