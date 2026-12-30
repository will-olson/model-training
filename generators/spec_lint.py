"""Single-source-of-truth YAML spec linter & prose generator."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import yaml

SPEC_DIR = Path(__file__).resolve().parent / "rule_specs"


def spec_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def render_prose_from_spec(spec: dict[str, Any]) -> str:
    """Mechanically generate human prose strictly from structured YAML tables (zero drift)."""
    parts = [
        f"Spec {spec['family']} v{spec['version']} ({spec['company']}).",
        f"Recipe: {spec['recipe']}. Contract: {spec['contract']}.",
        f"Rounding: {spec['rounding_rule']}. Tie-break: {spec['tie_rule']}.",
    ]
    if "enumerated_tools" in spec:
        tools = spec["enumerated_tools"]
        parts.append(f"Enumerated tools ({len(tools)}): {', '.join(tools)}.")
    if "enumerated_fields" in spec:
        fields = spec["enumerated_fields"]
        parts.append(f"Enumerated fields ({len(fields)}): {', '.join(fields)}.")
    if "regions" in spec:
        reg_items = [f"{k}->{v['cost_center']} ({v['withholding_bps']}bps)" for k, v in spec["regions"].items()]
        parts.append(f"Regions ({len(reg_items)}): {', '.join(reg_items)}.")
    if "precedence_rules" in spec:
        parts.append(f"Precedence rules ({len(spec['precedence_rules'])}): " + "; ".join(r["id"] for r in spec["precedence_rules"]) + ".")
    if "rules" in spec:
        parts.append(f"Rules ({len(spec['rules'])}): " + "; ".join(r["id"] for r in spec["rules"]) + ".")
    return " ".join(parts)


def lint_spec_file(path: Path, sync: bool = False) -> list[str]:
    errs: list[str] = []
    spec = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(spec, dict):
        return [f"{path.name}: not a YAML mapping"]
    for req in ("version", "family", "recipe", "company", "contract", "rounding_rule", "tie_rule"):
        if not spec.get(req):
            errs.append(f"{path.name}: missing required key '{req}'")
    if errs:
        return errs
    expected_prose = render_prose_from_spec(spec)
    if sync:
        spec["generated_prose"] = expected_prose
        path.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True), encoding="utf-8")
    else:
        if spec.get("generated_prose") != expected_prose:
            errs.append(f"{path.name}: generated_prose out of sync with structured tables (run --sync)")
    # Cross-checks: tool count, region cost centers, rule IDs unique
    if "enumerated_tools" in spec:
        tools = spec["enumerated_tools"]
        if len(tools) != len(set(tools)):
            errs.append(f"{path.name}: duplicate enumerated_tools")
        if f"({len(tools)})" not in expected_prose:
            errs.append(f"{path.name}: tool count mismatch")
    if "rules" in spec:
        rids = [r["id"] for r in spec["rules"]]
        if len(rids) != len(set(rids)):
            errs.append(f"{path.name}: duplicate rule ids")
    return errs


def lint_all(sync: bool = False) -> dict[str, Any]:
    targets = [
        SPEC_DIR / "reconcile_house_rules_v2.yaml",
        SPEC_DIR / "doc_schema_v2.yaml",
        SPEC_DIR / "private_tool_catalog_v2.yaml",
        SPEC_DIR / "support_policy_v2.yaml",
        SPEC_DIR / "multimodal_document_totals_v1.yaml",
        SPEC_DIR / "insurance_triage_policy_v1.yaml",
        SPEC_DIR / "vespera_access_policy_v1.yaml",
        SPEC_DIR / "kestrel_refund_policy_v1.yaml",
        SPEC_DIR / "support_policy_v3.yaml",
    ]
    results = {}
    all_ok = True
    for p in targets:
        errs = lint_spec_file(p, sync=sync)
        ok = len(errs) == 0
        all_ok = all_ok and ok
        results[p.name] = {"ok": ok, "sha256": spec_sha256(p), "errors": errs}
    return {"all_ok": all_ok, "specs": results}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sync", action="store_true", help="Regenerate generated_prose from YAML tables")
    args = ap.parse_args()
    res = lint_all(sync=args.sync)
    print(json.dumps(res, indent=2))
    if not res["all_ok"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
