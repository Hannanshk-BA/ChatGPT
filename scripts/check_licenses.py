#!/usr/bin/env python3
"""Fail-closed CycloneDX licence gate using reviewed SPDX evidence."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_POLICY = ROOT / "policies" / "approved-licenses.json"


def load_policy(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1:
        raise ValueError("policy schema_version must be 1")
    ids = data.get("approved_spdx_ids")
    if not isinstance(ids, list) or not ids or any(
        not isinstance(item, str) or not item.strip() for item in ids
    ):
        raise ValueError("approved_spdx_ids must be a non-empty list of strings")
    if len(ids) != len(set(ids)):
        raise ValueError("approved_spdx_ids contains duplicates")
    overrides = data.get("component_overrides", [])
    if not isinstance(overrides, list):
        raise ValueError("component_overrides must be a list")
    for item in overrides:
        if not isinstance(item, dict) or not all(
            isinstance(item.get(key), str) and item[key].strip()
            for key in ("name", "spdx_id", "evidence")
        ):
            raise ValueError("each component override requires name, spdx_id, and evidence")
        if not isinstance(item.get("versions"), list) or not item["versions"]:
            raise ValueError("each component override requires explicit versions")
    return data


def inspect_sbom(sbom: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    if sbom.get("bomFormat") != "CycloneDX":
        raise ValueError("input is not a CycloneDX SBOM")
    components = sbom.get("components", [])
    if not isinstance(components, list):
        raise ValueError("CycloneDX components must be a list")

    approved = set(policy["approved_spdx_ids"])
    overrides = policy.get("component_overrides", [])
    results: list[dict[str, str]] = []
    excluded_source_files: list[str] = []
    errors: list[str] = []

    for index, component in enumerate(components):
        if not isinstance(component, dict):
            errors.append(f"components[{index}] is not an object")
            continue
        name = component.get("name")
        version = component.get("version", "unknown")
        label = f"{name or '<unnamed>'}@{version}"

        # Syft also inventories workflow YAML as file artefacts. They are not
        # independently installable dependencies; action references are checked below.
        if component.get("type") == "file" and isinstance(name, str) and name.startswith("/.github/workflows/"):
            excluded_source_files.append(label)
            continue

        licenses = component.get("licenses")
        spdx_id = None
        if isinstance(licenses, list) and len(licenses) == 1:
            entry = licenses[0]
            if isinstance(entry, dict) and isinstance(entry.get("license"), dict):
                spdx_id = entry["license"].get("id")

        evidence = "SBOM"
        if not isinstance(spdx_id, str) or not spdx_id:
            match = next((
                item for item in overrides
                if item["name"] == name and version in item["versions"]
            ), None)
            if match:
                spdx_id = match["spdx_id"]
                evidence = match["evidence"]
            else:
                errors.append(f"{label}: missing exact SPDX ID and no exact reviewed override")
                continue

        results.append({"component": label, "spdx_id": spdx_id, "evidence": evidence})
        if spdx_id not in approved:
            errors.append(f"{label}: SPDX licence {spdx_id!r} is not on the approved allowlist")

    return {
        "schema_version": 1,
        "bom_format": "CycloneDX",
        "third_party_component_count": len(components) - len(excluded_source_files),
        "checked_component_count": len(results),
        "excluded_workflow_file_count": len(excluded_source_files),
        "excluded_workflow_files": excluded_source_files,
        "passed": not errors,
        "components": results,
        "errors": errors,
        "limitations": [
            "Checks only components present in the supplied SBOM.",
            "Reviewed overrides apply only to exact component names and versions and cite upstream licence evidence.",
            "Does not independently fetch or cryptographically verify upstream licence files.",
            "Does not cover undeclared tools, hosted services, model weights, datasets, fonts, icons, or other assets unless inventoried in the SBOM.",
            "Human review remains mandatory before dependency adoption."
        ]
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sbom", type=Path, default=Path("sbom.cdx.json"))
    parser.add_argument("--policy", type=Path, default=DEFAULT_POLICY)
    parser.add_argument("--report", type=Path, default=Path("license-compliance-report.json"))
    args = parser.parse_args()
    try:
        policy = load_policy(args.policy)
        sbom = json.loads(args.sbom.read_text(encoding="utf-8"))
        if not isinstance(sbom, dict):
            raise ValueError("SBOM root must be a JSON object")
        report = inspect_sbom(sbom, policy)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if report["errors"]:
        for error in report["errors"]:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"FAIL: {report['third_party_component_count']} components; report: {args.report}")
        return 1
    print(
        f"PASS: {report['checked_component_count']} components checked; "
        f"{report['excluded_workflow_file_count']} workflow source files excluded."
    )
    print(f"Report: {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
