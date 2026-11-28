import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_licenses import inspect_sbom


APPROVED = {"MIT", "Apache-2.0"}


class LicenseGateTests(unittest.TestCase):
    def test_approved_component_passes(self):
        sbom = {
            "bomFormat": "CycloneDX",
            "components": [{
                "name": "example", "version": "1.0",
                "licenses": [{"license": {"id": "MIT"}}]
            }]
        }
        result = inspect_sbom(sbom, APPROVED)
        self.assertTrue(result["passed"])
        self.assertEqual(result["checked_component_count"], 1)

    def test_non_approved_component_fails(self):
        sbom = {
            "bomFormat": "CycloneDX",
            "components": [{
                "name": "restricted", "version": "1",
                "licenses": [{"license": {"id": "LicenseRef-Custom"}}]
            }]
        }
        result = inspect_sbom(sbom, APPROVED)
        self.assertFalse(result["passed"])
        self.assertTrue(any("not on the approved allowlist" in e for e in result["errors"]))

    def test_missing_license_fails(self):
        result = inspect_sbom({"bomFormat": "CycloneDX", "components": [{"name": "unknown"}]}, APPROVED)
        self.assertFalse(result["passed"])

    def test_expression_fails_closed(self):
        result = inspect_sbom({
            "bomFormat": "CycloneDX",
            "components": [{"name": "dual", "licenses": [{"expression": "MIT OR Apache-2.0"}]}]
        }, APPROVED)
        self.assertFalse(result["passed"])

    def test_empty_sbom_passes_with_zero_components(self):
        result = inspect_sbom({"bomFormat": "CycloneDX", "components": []}, APPROVED)
        self.assertTrue(result["passed"])
        self.assertEqual(result["third_party_component_count"], 0)

    def test_non_cyclonedx_fails(self):
        with self.assertRaises(ValueError):
            inspect_sbom({"bomFormat": "SPDX"}, APPROVED)


if __name__ == "__main__":
    unittest.main()
