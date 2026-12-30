"""Check that historical audit specifications match the checkers' declared pins.

These checks verify file bytes only. They do not establish that checker logic
faithfully implements the specification or that its labels are independent.
"""
from hashlib import sha256
from pathlib import Path

from .api import SPEC_PINS

SPEC_FILES = {
    "vespera_doc_to_json": "doc_schema_v2.yaml",
    "vespera_tools": "private_tool_catalog_v2.yaml",
    "kestrel_reconcile": "historical/reconcile_house_rules_v2.yaml",
    "vespera_support": "support_policy_v2.yaml",
    "api_snippets": "internal_sdk_v2.yaml",
    "insurance_claim_triage": "insurance_triage_policy_v1.yaml",
    "kestrel_refund_adjudication": "kestrel_refund_policy_v1.yaml",
    "vespera_access_approval": "vespera_access_policy_v1.yaml",
    "vespera_support_v2": "support_policy_v2.yaml",
    "vespera_support_v3": "support_policy_v3.yaml",
}


def check_spec_pins(root=None):
    """Return declared and observed digests, including missing files."""
    root = Path(root) if root is not None else Path(__file__).resolve().parents[1] / "rule_specs"
    if set(SPEC_FILES) != set(SPEC_PINS):
        raise ValueError("Specification pin registry is incomplete")
    result = {}
    for family, relpath in SPEC_FILES.items():
        path = root / relpath
        try:
            observed = sha256(path.read_bytes()).hexdigest()
        except FileNotFoundError:
            observed = None
        result[family] = {"path": relpath, "expected": SPEC_PINS[family],
                          "observed": observed, "matches": observed == SPEC_PINS[family]}
    return result


if __name__ == "__main__":
    import json
    import sys

    checks = check_spec_pins()
    print(json.dumps(checks, indent=2, sort_keys=True))
    sys.exit(0 if all(row["matches"] for row in checks.values()) else 1)
