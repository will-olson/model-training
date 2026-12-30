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
    base = ["--task", "support-escalation", "--dataset", str(ds), "--model", "meta-llama/Llama-3.2-3B-Instruct", "--dry-run", "--json"]
    assert main(base + ["--mode", "zero-shot"]) == 0
    zero = json.loads(capsys.readouterr().out)
    assert main(base + ["--mode", "policy-in-prompt"]) == 0
    policy = json.loads(capsys.readouterr().out)
    assert zero["idempotency_key"] != policy["idempotency_key"]


def test_without_dry_run_does_not_submit(tmp_path: Path, capsys) -> None:
    ds = tmp_path / "challenge.jsonl"
    ds.write_text("{}\n", encoding="utf-8")
    code = main(["--task", "support-escalation", "--dataset", str(ds), "--model", "meta-llama/Llama-3.2-3B-Instruct", "--mode", "zero-shot"])
    assert code == 2
    out = json.loads(capsys.readouterr().out)
    assert out["submitted"] is False


def test_policy_plan_records_policy_and_renders(tmp_path: Path, capsys) -> None:
    ds = tmp_path / "challenge.jsonl"
    ds.write_text(json.dumps({"id": "a", "split": "eval", "prompt": "p", "target": "{}"}) + "\n", encoding="utf-8")
    out = tmp_path / "preds.json"
    code = main([
        "--task", "support-escalation", "--dataset", str(ds),
        "--model", "meta-llama/Llama-3.2-3B-Instruct",
        "--mode", "policy-in-prompt", "--out", str(out), "--dry-run", "--json",
    ])
    assert code == 0
    plan = json.loads(capsys.readouterr().out)
    assert plan["policy_path"].endswith("support_policy_v2.yaml")
    assert len(plan["policy_sha256"]) == 64
    rendered = Path(plan["rendered_prompts_path"]).read_text(encoding="utf-8")
    assert rendered.startswith('{"id": "a"')
    assert "POLICY:" in rendered


def test_rejects_unknown_task_model_and_bad_rows(tmp_path: Path, capsys) -> None:
    ds = tmp_path / "challenge.jsonl"
    ds.write_text(json.dumps({"id": "a", "split": "eval", "prompt": "p", "target": "{}"}) + "\n", encoding="utf-8")
    common = ["--dataset", str(ds), "--mode", "zero-shot", "--dry-run", "--json"]
    assert main(["--task", "nope", "--model", "meta-llama/Llama-3.2-3B-Instruct", *common]) == 2
    assert main(["--task", "support-escalation", "--model", "nope", *common]) == 2
    bad = tmp_path / "bad.jsonl"
    bad.write_text("not-json\n", encoding="utf-8")
    assert main(["--task", "support-escalation", "--dataset", str(bad), "--model", "meta-llama/Llama-3.2-3B-Instruct", "--mode", "zero-shot", "--dry-run"]) == 2
    empty = tmp_path / "empty.jsonl"
    empty.write_text("", encoding="utf-8")
    assert main(["--task", "support-escalation", "--dataset", str(empty), "--model", "meta-llama/Llama-3.2-3B-Instruct", "--mode", "zero-shot", "--dry-run"]) == 2
    train = tmp_path / "train.jsonl"
    train.write_text(json.dumps({"id": "a", "split": "train", "prompt": "p", "target": "{}"}) + "\n", encoding="utf-8")
    assert main(["--task", "support-escalation", "--dataset", str(train), "--model", "meta-llama/Llama-3.2-3B-Instruct", "--mode", "zero-shot", "--dry-run"]) == 2
