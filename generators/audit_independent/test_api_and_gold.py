"""Pytest suite for importable independent checker API and GOLD sets."""
import json
from pathlib import Path
import pytest

from generators.audit_independent.api import API_VERSION, CHECKER_REGISTRY, CheckResult, SPEC_PINS, rederive

GOLD_DIR = Path(__file__).resolve().parents[2] / "trial" / "20261230" / "audit" / "gold"


def test_api_version_and_registry():
    assert API_VERSION == "1.1.0"
    for fam in ("vespera_doc_to_json", "kestrel_reconcile", "vespera_tools", "vespera_support",
                "lecture_advisor", "support_escalation", "reconciliation_messy", "api_snippets",
                "tool_router", "sql_challenge"):
        assert fam in CHECKER_REGISTRY
    assert len(SPEC_PINS) >= 5


def test_unknown_family_raises():
    with pytest.raises(KeyError):
        rederive("nonexistent_family_xyz", {})


@pytest.mark.parametrize("gold_file", sorted(GOLD_DIR.glob("*.jsonl")), ids=lambda p: p.stem)
def test_every_gold_row_rederives_to_gold_label(gold_file: Path):
    family = gold_file.stem
    rows = [json.loads(line) for line in gold_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) >= 50, f"{family} gold set has fewer than 50 rows ({len(rows)})"
    for row in rows:
        assert "gold_meta" in row and row["gold_meta"].get("rationale")
        res = rederive(family, row)
        assert isinstance(res, CheckResult)
        assert res.agrees, f"{family}::{row['id']} failed re-derivation: {res.reason}"

def test_new_policy_judgment_and_support_v2_registered():
    for fam in ("insurance_claim_triage", "kestrel_refund_adjudication", "vespera_access_approval", "vespera_support_v2", "vespera_support_v3"):
        assert fam in CHECKER_REGISTRY
        assert fam in SPEC_PINS


def test_new_policy_judgment_checkers_smoke():
    r_ins = rederive("insurance_claim_triage", {
        "prompt": "Claim handoff prepared by A concerning B. Premiums had stopped before the loss happened. Nobody involved needed medical attention. The desk first heard about the loss two days afterward. The responding officer left a written account with the file. The file lists three earlier losses. Parts of the story conflict with the photos.\nTriage under Insurance Claim Triage Policy v1.0 and return strict JSON.",
        "target": '{"category":"deny","needs_human":false,"priority":"P3","queue":"policy-deny","sla_hours":24}',
    })
    assert r_ins.agrees and r_ins.rule_ids == ("inactive_policy",)

    r_kes = rederive("kestrel_refund_adjudication", {
        "prompt": "Adjudication handoff prepared by A concerning B. The item quit as soon as it was opened. The relationship desk treats this buyer as a regular account. There is no earlier settlement of this capture. The carrier record has no handoff. The request landed twenty-eight days after the charge. The buyer has zero earlier settlements on other orders. The capture totals 4800.00.\nAdjudicate under Kestrel Refund Policy v1.0 and return strict JSON.",
        "target": '{"category":"manual_review","needs_human":true,"priority":"P1","queue":"policy-review","sla_hours":4}',
    })
    assert r_kes.agrees and r_kes.rule_ids == ("defective_window", "high_value_review")

    r_acc = rederive("vespera_access_approval", {
        "prompt": "Access handoff prepared by A concerning B. The person asking is still engaged. The ask comes from a supplier representative. The requested area is the room only cleared operators may enter. The extra sign-in step is not in place. The line manager gave the go-ahead. The required course was completed. No staff member is standing behind the ask. The ask is an ordinary request.\nDecide under Vespera Access Policy v1.0 and return strict JSON.",
        "target": '{"category":"deny","needs_human":false,"priority":"P3","queue":"policy-deny","sla_hours":24}',
    })
    assert r_acc.agrees and r_acc.rule_ids == ("restricted_non_employee",)

    r_v2 = rederive("vespera_support_v2", {
        "prompt": "Escalation handoff for B under account STD-60873: A reported that someone outside our staff began acting as the workspace owner and changed who is trusted to sign people in. An earlier note on the same ticket said: prorated seat credit has still not settled into our corporate checking account. The earlier note does not control if a higher-priority clause is present.\nClassify and route under Vespera Support Policy v3.0 as strict JSON.",
        "target": '{"category":"security","needs_human":true,"priority":"P0","queue":"secops-incident","sla_hours":1}',
    })
    assert r_v2.agrees
