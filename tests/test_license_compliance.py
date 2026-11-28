import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_licenses import inspect_sbom


POLICY = {
    "approved_spdx_ids": {"MIT", "Apache-2.0"},
    "component_overrides": [{
        "name": "actions/checkout",
        "versions": ["v7.0.1"],
        "spdx_id": "MIT",
        "evidence": "https://github.com/actions/checkout/blob/main/LICENSE"
    }]
}


class LicenseGateTests(unittest.TestCase):
    def test_approved_component_passes(self):
        result = inspect_sbom({
            "bomFormat": "CycloneDX",
            "components": [{"name": "example", "version": "1.0", "licenses": [{"license": {"id": "MIT"}}]}]
        }, POLICY)
        self.assertTrue(result["passed"])
        self.assertEqual(result["checked_component_count"], 1)

    def test_non_approved_component_fails(self):
        result = inspect_sbom({
            "bomFormat": "CycloneDX",
            "components": [{"name": "restricted", "version": "1", "licenses": [{"license": {"id": "LicenseRef-Custom"}}]}]
        }, POLICY)
        self.assertFalse(result["passed"])

    def test_missing_license_fails_without_override(self):
        result = inspect_sbom({"bomFormat": "CycloneDX", "components": [{"name": "unknown"}]}, POLICY)
        self.assertFalse(result["passed"])

    def test_expression_fails_closed(self):
        result = inspect_sbom({
            "bomFormat": "CycloneDX",
            "components": [{"name": "dual", "version": "1", "licenses": [{"expression": "MIT OR Apache-2.0"}]}]
        }, POLICY)
        self.assertFalse(result["passed"])

    def test_exact_reviewed_action_override_passes(self):
        result = inspect_sbom({
            "bomFormat": "CycloneDX",
            "components": [{"name": "actions/checkout", "version": "v7.0.1"}]
        }, POLICY)
        self.assertTrue(result["passed"])
        self.assertEqual(result["components"][0]["evidence"], "https://github.com/actions/checkout/blob/main/LICENSE")

    def test_override_does_not_apply_to_other_version(self):
        result = inspect_sbom({
            "bomFormat": "CycloneDX",
            "components": [{"name": "actions/checkout", "version": "v8.0.0"}]
        }, POLICY)
        self.assertFalse(result["passed"])

    def test_workflow_file_inventory_is_not_a_dependency(self):
        result = inspect_sbom({
            "bomFormat": "CycloneDX",
            "components": [{"type": "file", "name": "/.github/workflows/ci.yml"}]
        }, POLICY)
        self.assertTrue(result["passed"])
        self.assertEqual(result["excluded_workflow_file_count"], 1)

    def test_empty_sbom_passes(self):
        self.assertTrue(inspect_sbom({"bomFormat": "CycloneDX", "components": []}, POLICY)["passed"])

    def test_non_cyclonedx_fails(self):
        with self.assertRaises(ValueError):
            inspect_sbom({"bomFormat": "SPDX"}, POLICY)


if __name__ == "__main__":
    unittest.main()
