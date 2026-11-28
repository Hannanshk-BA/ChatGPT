#!/usr/bin/env python3
"""Fail-closed validation for the toolkit's curated OSI licence catalogue.

This checks local catalogue metadata against a deliberately small, reviewed
SPDX-ID allowlist. It does not fetch upstream repositories, verify release
licences, inspect transitive dependencies, or replace legal/human review.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.parse import urlparse

APPROVED_OSI_IDS = {
    "MIT",
    "Apache-2.0",
    "MPL-2.0",
}

CATALOGUE = Path(__file__).resolve().parents[1] / "catalogue" / "tools.json"


def is_https_url(value: object) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlparse(value)
    return parsed.scheme == "https" and bool(parsed.netloc)


def validate(data: dict) -> list[str]:
    errors: list[str] = []
    tools = data.get("tools")

    if data.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    if not isinstance(tools, list) or not tools:
        return errors + ["tools must be a non-empty list"]

    seen_ids: set[str] = set()
    for index, tool in enumerate(tools):
        prefix = f"tools[{index}]"
        if not isinstance(tool, dict):
            errors.append(f"{prefix} must be an object")
            continue

        tool_id = tool.get("id")
        if not isinstance(tool_id, str) or not tool_id.strip():
            errors.append(f"{prefix}.id is required")
        elif tool_id in seen_ids:
            errors.append(f"{prefix}.id is duplicated: {tool_id}")
        else:
            seen_ids.add(tool_id)

        for field in ("name", "category", "evaluation_use"):
            if not isinstance(tool.get(field), str) or not tool[field].strip():
                errors.append(f"{prefix}.{field} is required")

        if not is_https_url(tool.get("repository")):
            errors.append(f"{prefix}.repository must be an HTTPS URL")

        license_info = tool.get("license")
        if not isinstance(license_info, dict):
            errors.append(f"{prefix}.license must be an object")
            continue

        spdx_id = license_info.get("spdx_id")
        if spdx_id not in APPROVED_OSI_IDS:
            errors.append(
                f"{prefix} uses unapproved or unreviewed SPDX id: {spdx_id!r}"
            )
        if license_info.get("osi_approved") is not True:
            errors.append(f"{prefix}.license.osi_approved must be true")
        if not is_https_url(license_info.get("evidence")):
            errors.append(f"{prefix}.license.evidence must be an HTTPS URL")

        if tool.get("status") != "candidate":
            errors.append(f"{prefix}.status must be candidate pending project review")

    return errors


def main() -> int:
    try:
        data = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot load catalogue: {exc}", file=sys.stderr)
        return 2

    errors = validate(data)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print(f"OK: validated {len(data['tools'])} catalogue candidates")
    print("NOTE: this is metadata validation, not upstream licence verification.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
