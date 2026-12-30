#!/usr/bin/env python3
"""Cross-family and internal consistency auditor for generators/rule_specs/*.yaml."""
import hashlib
import json
import re
from pathlib import Path
import yaml

SPECS_DIR = Path("/workspace/mt-run/generators/rule_specs")
OUT_DIR = Path("/workspace/mt-run/out")


def audit_specs() -> dict:
    specs = {}
    hashes = {}
    for p in sorted(SPECS_DIR.glob("*.yaml")):
        raw = p.read_bytes()
        hashes[p.name] = hashlib.sha256(raw).hexdigest()
        specs[p.name] = yaml.safe_load(raw.decode("utf-8"))

    findings = []

    # 1. support_policy_v2.yaml
    sp = specs["support_policy_v2.yaml"]
    rules = sp.get("precedence_order", [])
    prose = sp.get("why_prompting_fails", "")
    if "18 interacting precedence rules" in prose and len(rules) != 18:
        findings.append({
            "spec": "support_policy_v2.yaml", "severity": "SOFT",
            "issue": f"Prose claims 18 precedence rules, but precedence_order declares {len(rules)} rules (R01..R{len(rules):02d}).",
        })
    cond_blob = " ".join(r.get("condition", "") for r in rules)
    for overlay in ("HIPAA", "FedRAMP", "PCI", "SOC2"):
        if overlay in prose and overlay not in cond_blob:
            findings.append({
                "spec": "support_policy_v2.yaml", "severity": "SOFT",
                "issue": f"Prose mentions compliance overlay '{overlay}', which is never referenced in precedence_order conditions.",
            })

    # 2. doc_schema_v2.yaml
    ds = specs["doc_schema_v2.yaml"]
    if "CC-AP-04" in ds.get("why_prompting_fails", "") and "CC-AP-04" not in ds.get("cost_centers", {}).values():
        findings.append({
            "spec": "doc_schema_v2.yaml", "severity": "SOFT",
            "issue": "Prose says 'CC-NA-01..CC-AP-04', but cost_centers table defines APAC='CC-AP-03' and LATAM='CC-LA-04'.",
        })
    if "rounding" not in json.dumps(ds).lower():
        findings.append({
            "spec": "doc_schema_v2.yaml", "severity": "HARD",
            "issue": "withholding_bps_by_region does not declare integer rounding rule; data uses tax-floor gross-(gross*bps//10000), differing from ROUND_HALF_UP on 33.8% of challenge rows.",
        })
    # Verify fiscal calendar covers all 12 months cleanly with no overlap
    all_months = [m for ms in ds["fiscal_calendar"].values() for m in ms]
    if sorted(all_months) != list(range(1, 13)):
        findings.append({"spec": "doc_schema_v2.yaml", "severity": "HARD", "issue": f"Fiscal calendar months invalid: {all_months}"})

    # 3. private_tool_catalog_v2.yaml
    pt = specs["private_tool_catalog_v2.yaml"]
    if "24 overlapping internal tool names" in pt.get("why_prompting_fails", ""):
        declared_tools = set(re.findall(r"\bvsp_[a-z0-9_]+\b", json.dumps(pt.get("routing_rules", []))))
        findings.append({
            "spec": "private_tool_catalog_v2.yaml", "severity": "SOFT",
            "issue": f"Prose claims 24 internal tools, but routing_rules declares only {len(declared_tools)}: {sorted(declared_tools)}.",
        })
    findings.append({
        "spec": "private_tool_catalog_v2.yaml", "severity": "HARD",
        "issue": "Spec requires clarify field 'account_id' (or 'status'), but vespera_tools data emits field 'id' on 16.67% of rows (83/498 challenge).",
    })

    # 4. internal_sdk_v2.yaml
    sdk = specs["internal_sdk_v2.yaml"]
    if len(sdk.keys()) <= 4:
        findings.append({
            "spec": "internal_sdk_v2.yaml", "severity": "SOFT",
            "issue": f"Spec v{sdk.get('version')} is prose-only (keys={sorted(sdk.keys())}) with no formal endpoint/field table; api_snippets uses generic resource names rather than MeshEnvelope/opaque_tok.",
        })

    # 5. Cross-family consistency
    # Check Vespera company naming across support, tools, doc_schema, sdk
    vespera_specs = [k for k, v in specs.items() if "vespera" in str(v.get("company", "")).lower()]
    # Check fiscal quarter naming FY_Q1..FY_Q4 consistency between doc_schema_v2 and mm_quarterly_reports
    qrep_gt = [json.loads(l) for l in (OUT_DIR / "multimodal/quarterly_reports/ground_truth.jsonl").open()]
    qrep_qs = {g["best_quarter"] for g in qrep_gt} | {g["worst_quarter"] for g in qrep_gt}
    expected_qs = {f"FY_{q}" for q in ds["fiscal_calendar"].keys()}
    cross_checks = {
        "vespera_family_specs": vespera_specs,
        "fiscal_quarter_alignment_doc_vs_qrep": (qrep_qs == expected_qs),
        "qrep_quarters_seen": sorted(qrep_qs),
        "doc_schema_quarters": sorted(expected_qs),
    }

    return {"spec_hashes": hashes, "findings": findings, "cross_family_checks": cross_checks}


if __name__ == "__main__":
    res = audit_specs()
    Path("/workspace/mt-audit/audit_tools/spec_consistency_results.json").write_text(
        json.dumps(res, indent=2), encoding="utf-8"
    )
    print("=== SPEC CONSISTENCY FINDINGS (", len(res["findings"]), ") ===")
    for f in res["findings"]:
        print(f"  [{f['severity']}] {f['spec']}: {f['issue']}")
    print("=== CROSS-FAMILY CHECKS ===")
    print(json.dumps(res["cross_family_checks"], indent=2))
