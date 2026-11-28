#!/usr/bin/env python3
"""Fail-closed CycloneDX licence gate using a reviewed OSI SPDX allowlist.

Only exact SPDX IDs are accepted. Expressions, names without SPDX IDs,
missing licence metadata, malformed SBOMs, and unlisted IDs fail closed.
The SBOM's metadata.component (the project being described) is not treated
as a third-party dependency.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_POLICY = ROOT / "policies" / "approved-licenses.json"


def load_policy(path: Path) -> set[str]:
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
    return set(ids)


def inspect_sbom(sbom: dict[str, Any], approved: set[str]) -> dict[str, Any]:
    if sbom.get("bomFormat") != "CycloneDX":
        raise ValueError("input is not a CycloneDX SBOM")
    components = sbom.get("components", [])
    if not isinstance(components, list):
        raise ValueError("CycloneDX components must be a list")

    results: list[dict[str, str]] = []
    errors: list[str] = []
    for index, component in enumerate(components):
        if not isinstance(component, dict):
            errors.append(f"components[{index}] is not an object")
            continue
        name = component.get("name")
        version = component.get("version", "unknown")
        label = f"{name or '<unnamed>'}@{version}"
        licenses = component.get("licenses")
        if not isinstance(licenses, list) or len(licenses) != 1:
            errors.append(f"{label}: expected exactly one explicit SPDX licence entry")
            continue
        entry = licenses[0]
        if not isinstance(entry, dict) or not isinstance(entry.get("license"), dict):
            errors.append(f"{label}: licence expression or unsupported licence shape")
            continue
        spdx_id = entry["license"].get("id")
        if not isinstance(spdx_id, str) or not spdx_id:
            errors.append(f"{label}: missing exact SPDX licence identifier")
            continue
        results.append({"component": label, "spdx_id": spdx_id})
        if spdx_id not in approved:
            errors.append(f"{label}: SPDX licence {spdx_id!r} is not on the approved allowlist")

    return {
        "schema_version": 1,
        "bom_format": "CycloneDX",
        "third_party_component_count": len(components),
        "checked_component_count": len(results),
        "passed": not errors,
        "components": results,
        "errors": errors,
        "limitations": [
            "Checks only components present in the supplied SBOM.",
            "Does not prove upstream licence claims or inspect licence text.",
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
        approved = load_policy(args.policy)
        sbom = json.loads(args.sbom.read_text(encoding="utf-8"))
        if not isinstance(sbom, dict):
            raise ValueError("SBOM root must be a JSON object")
        report = inspect_sbom(sbom, approved)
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
        f"PASS: {report['third_party_component_count']} SBOM components "
        f"checked against {len(approved)} explicitly approved SPDX IDs."
    )
    if not report["third_party_component_count"]:
        print("NOTE: SBOM contains zero third-party components; this is not proof of a complete runtime inventory.")
    print(f"Report: {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
