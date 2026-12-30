import json
from pathlib import Path

from generators.base_infer import main


def test_dry_run_plan_is_stable(tmp_path: Path, capsys) -> None:
    ds = tmp_path / "challenge.jsonl"
    ds.write_text(json.dumps({"id": "a", "split": "eval", "prompt": "p", "target": "{}"}) + "\n", encoding="utf-8")
    args = [
        "--task", "support-escalation",
        "--dataset", str(ds),
        "--model", "meta-llama/Llama-3.2-3B-Instruct",
        "--mode", "zero-shot",
        "--dry-run",
        "--json",
    ]
    assert main(args) == 0
    first = json.loads(capsys.readouterr().out)
    assert main(args) == 0
    second = json.loads(capsys.readouterr().out)
    assert first["idempotency_key"] == second["idempotency_key"]
    assert first["submitted"] is False
    assert first["inference_ran"] is False
    assert first["rows"] == 1


def test_policy_mode_differs(tmp_path: Path, capsys) -> None:
    ds = tmp_path / "challenge.jsonl"
    ds.write_text(json.dumps({"id": "a", "split": "eval", "prompt": "p", "target": "{}"}) + "\n", encoding="utf-8")
    base = ["--task", "support-escalation", "--dataset", str(ds), "--model", "m", "--dry-run", "--json"]
    assert main(base + ["--mode", "zero-shot"]) == 0
    zero = json.loads(capsys.readouterr().out)
    assert main(base + ["--mode", "policy-in-prompt"]) == 0
    policy = json.loads(capsys.readouterr().out)
    assert zero["idempotency_key"] != policy["idempotency_key"]


def test_without_dry_run_does_not_submit(tmp_path: Path, capsys) -> None:
    ds = tmp_path / "challenge.jsonl"
    ds.write_text("{}\n", encoding="utf-8")
    code = main(["--task", "support-escalation", "--dataset", str(ds), "--model", "m", "--mode", "zero-shot"])
    assert code == 2
    out = json.loads(capsys.readouterr().out)
    assert out["submitted"] is False
