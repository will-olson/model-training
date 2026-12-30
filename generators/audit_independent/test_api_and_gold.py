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