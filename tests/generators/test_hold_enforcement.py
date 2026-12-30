import json
from pathlib import Path

from generators.gold_gate import _family_hold_reason
from generators.jobs_plan import hold_reason, main as plan_main


def test_gate_treats_uppercase_hold_as_hold(tmp_path: Path) -> None:
    (tmp_path / "manifest.json").write_text(json.dumps({"eligibility": "HOLD"}), encoding="utf-8")
    assert _family_hold_reason(tmp_path) is not None


def test_gate_ignores_ready_manifest(tmp_path: Path) -> None:
    (tmp_path / "manifest.json").write_text(json.dumps({"eligibility": "READY"}), encoding="utf-8")
    assert _family_hold_reason(tmp_path) is None


def test_planner_refuses_held_family(tmp_path: Path, capsys) -> None:
    family = tmp_path / "kestrel_reconcile"
    family.mkdir()
    (family / "manifest.json").write_text(json.dumps({"eligibility": "HOLD", "hold": "HOLD"}), encoding="utf-8")
    ds = family / "quick_matched.jsonl"
    ds.write_text("{}\n", encoding="utf-8")
    code = plan_main(["--dataset", str(ds), "--preset", "mistral-reconciliation-messy-quick", "--json"])
    assert code == 2
    out = json.loads(capsys.readouterr().out)
    assert out["hold"] is True
    assert out["planned"] is False


def test_planner_hold_reason_for_repo_held_families() -> None:
    root = Path(__file__).resolve().parents[2]
    held = [
        root / "out/high_roi_private/kestrel_reconcile/quick_matched.jsonl",
        root / "out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl",
        root / "out/high_roi_private/vespera_tools/quick_matched.jsonl",
        root / "out/multimodal/insurance_claims/train_eval.jsonl",
        root / "out/multimodal/purchase_orders/train_eval.jsonl",
        root / "out/multimodal/payroll_stubs/train_eval.jsonl",
        root / "out/multimodal/medical_billing/train_eval.jsonl",
    ]
    for path in held:
        assert hold_reason(path), path
    ready = root / "out/high_roi_private/vespera_support/quick_matched.jsonl"
    assert hold_reason(ready) is None
