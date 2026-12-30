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
    # P1/Q1 is also HOLD in queue.json under PHRASEBANK-P1 (READY = 0)
    p1_held = root / "out/high_roi_private/vespera_support/quick_matched.jsonl"
    assert hold_reason(p1_held), p1_held


def test_quality_report_marks_held_families_fail() -> None:
    root = Path(__file__).resolve().parents[2]
    report = (root / "trial/20261230/QUALITY_REPORT.md").read_text(encoding="utf-8")
    for family in (
        "kestrel_reconcile",
        "vespera_doc_to_json",
        "vespera_tools",
        "mm_purchase_orders",
        "mm_payroll_stubs",
        "mm_insurance_claims",
        "mm_medical_billing",
    ):
        line = next(ln for ln in report.splitlines() if ln.startswith(f"| `{family}`"))
        assert "**FAIL**" in line, line
        assert "manifest_hold" in line, line


def _invoke_train(args: list[str]):
    from typer.testing import CliRunner
    from model_training.cli.main import app
    return CliRunner().invoke(app, args)


def test_train_jobs_plan_cli_refuses_hold() -> None:
    held = _invoke_train([
        "jobs", "plan", "--preset", "mistral-reconciliation-messy-quick",
        "--dataset", "out/high_roi_private/kestrel_reconcile/quick_matched.jsonl", "--json",
    ])
    assert held.exit_code != 0
    assert "HOLD" in (held.stdout + held.stderr + str(held.exception or ""))
    q1 = _invoke_train([
        "jobs", "plan", "--preset", "llama-support-escalation-quick",
        "--dataset", "out/high_roi_private/vespera_support/quick_matched.jsonl", "--json",
    ])
    assert q1.exit_code != 0, q1.stdout + q1.stderr
    assert "HOLD" in (q1.stdout + q1.stderr + str(q1.exception or ""))


def test_train_jobs_run_preview_refuses_hold() -> None:
    held = _invoke_train([
        "jobs", "run", "--preset", "mistral-reconciliation-messy-quick",
        "--dataset", "out/high_roi_private/kestrel_reconcile/quick_matched.jsonl", "--json",
    ])
    assert held.exit_code != 0
    assert "HOLD" in (held.stdout + held.stderr + str(held.exception or ""))
    q1 = _invoke_train([
        "jobs", "run", "--preset", "llama-support-escalation-quick",
        "--dataset", "out/high_roi_private/vespera_support/quick_matched.jsonl", "--json",
    ])
    assert q1.exit_code != 0, q1.stdout + q1.stderr
    assert "HOLD" in (q1.stdout + q1.stderr + str(q1.exception or ""))


def test_cli_refuses_q1() -> None:
    dataset = "out/high_roi_private/vespera_support/quick_matched.jsonl"
    plan = _invoke_train([
        "jobs", "plan", "--preset", "llama-support-escalation-quick",
        "--dataset", dataset, "--json",
    ])
    assert plan.exit_code != 0, plan.stdout + plan.stderr
    assert "HOLD" in (plan.stdout + plan.stderr + str(plan.exception or ""))
    preview = _invoke_train([
        "jobs", "run", "--preset", "llama-support-escalation-quick",
        "--dataset", dataset, "--json",
    ])
    assert preview.exit_code != 0, preview.stdout + preview.stderr
    assert "HOLD" in (preview.stdout + preview.stderr + str(preview.exception or ""))
    manifest = json.loads(Path("out/high_roi_private/vespera_support/manifest.json").read_text(encoding="utf-8"))
    assert str(manifest.get("eligibility", "")).upper().startswith("HOLD")
    assert str(manifest.get("hold", "")).upper() == "HOLD"
