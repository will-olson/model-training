
import json
from pathlib import Path

from generators.gold_gate import evaluate_family
from generators.spec_lint import lint_all


def _results(bar: str = "strict") -> dict:
    lint = lint_all()
    families = [
        "vespera_support",
        "vespera_support_v3",
        "kestrel_refund_adjudication",
        "vespera_access_approval",
        "insurance_claim_triage",
    ]
    return {name: evaluate_family(name, lint, bar=bar) for name in families}


def test_strict_gate_fails_pinned_support_phrasebank() -> None:
    row = _results()["vespera_support"]
    assert row["passed"] is False
    joined = " ".join(row["reasons"])
    assert "phrasebank_p1" in joined or "manifest_hold" in joined


def test_strict_gate_fails_prompt_spec_parser_candidates() -> None:
    rows = _results()
    for name in (
        "vespera_support_v3",
        "kestrel_refund_adjudication",
        "vespera_access_approval",
        "insurance_claim_triage",
    ):
        row = rows[name]
        assert row["passed"] is False, name
        assert any(reason.startswith("prompt_spec_parser_ge_70pct") for reason in row["reasons"]), row["reasons"]
        assert row["prompt_spec_parser_challenge"] >= 0.70


def test_missing_checker_is_hard_fail(monkeypatch) -> None:
    import generators.gold_gate as gg

    def unavailable(family, rows):
        return {"available": False, "reason": "no checker"}

    monkeypatch.setattr(gg, "independent_agreement", unavailable)
    lint = lint_all()
    row = gg.evaluate_family("lecture_advisor", lint, bar="strict")
    assert row["passed"] is False
    assert "no_independent_checker" in row["reasons"]
    assert row["independent_note"] == "no checker"
