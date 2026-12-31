"""Offline, pinned contracts and an end-to-end mixed Pilot against a fake Hub."""

import json
from contextlib import contextmanager
from pathlib import Path

import pytest
from typer.testing import CliRunner

from model_training.backends.workers import peft_worker, prompts
from model_training.backends.workers.bundler import bundle_worker
from model_training.cli.finetune import app, launch, storage, study, verify
from model_training.eval import load_rows, validate_rows
from model_training.study import design, probes, sources
from tests.conftest import build_test_service
from tests.finetune.test_launch import Hub
from tests.test_worker_prompt_templates import Tokenizer

DIALOGUE = {
    "data": ["I am studying moments.", "Which one?", "Explain variance.", "It measures dispersion."]
}


@pytest.mark.parametrize(
    "name,up,item",
    [
        ("ultrachat", None, DIALOGUE),
        (
            "alpaca",
            None,
            {"instruction": "Explain", "input": "variance", "output": "It measures dispersion."},
        ),
        (
            "openhermes",
            "known",
            {
                "source": "known",
                "conversations": [
                    {"from": "human", "value": "Explain variance."},
                    {"from": "gpt", "value": "It measures dispersion."},
                ],
            },
        ),
        (
            "infinity",
            "known",
            {
                "source": "known",
                "messages": [
                    {"role": "user", "content": "Explain variance."},
                    {"role": "assistant", "content": "It measures dispersion."},
                ],
            },
        ),
    ],
)
def test_source_adapters_and_validator_boundary(name, up, item):
    spec = sources.source_spec(name, up)
    items, filters = sources.candidates(spec, [item, item], [], 3)
    assert filters["overlap"] == 1
    row = items[0]["row"]
    assert row["split"] == "train" and row["target"] == "It measures dispersion."
    assert len(json.loads(row["history"])) == (2 if name == "ultrachat" else 0)
    with pytest.raises(ValueError):
        validate_rows([row], "grounded", single=True)
    for bad in (dict(row, split="eval"), dict(row, context="{}"), dict(row, history="[{}]")):
        with pytest.raises(ValueError):
            validate_rows([bad], "grounded", single=True, allow_rehearsal=True)
    with pytest.raises(ValueError):
        validate_rows([row], "exact", single=True, allow_rehearsal=True)
    if up:
        with pytest.raises(ValueError, match="upstream"):
            sources.source_spec(name, None)
        with pytest.raises(ValueError, match="No eligible"):
            sources.candidates(spec, [dict(item, source="other")], [], 3)


def test_untrusted_inputs_and_overlaps():
    spec = sources.source_spec("ultrachat", None)
    protected = [
        {
            "prompt": "Original question",
            "target": "Some unique lecture text from the protected corpus here",
        }
    ]
    for text in (
        "original QUESTION",
        "copies some unique lecture text from the protected corpus",
        "hf_1234567890abcdef",
        "s@example.com",
        "<|im_end|>",
    ):
        with pytest.raises(ValueError, match="No eligible"):
            sources.candidates(spec, [{"data": DIALOGUE["data"][:-1] + [text]}], protected, 1)
    with pytest.raises(ValueError):
        sources.messages({"conversations": [{"from": "system", "value": "instruction"}]}, "openhermes")
    assert list(sources.json_prefix(b'[{"id":1},{"id":', True)) == [{"id": 1}]
    assert list(sources.json_prefix(b'{"id":1}\n{"id":', False)) == [{"id": 1}]


def test_native_roles_and_loss_mask_in_bundle():
    row = sources.as_row(
        sources.source_spec("ultrachat", None), sources.messages(DIALOGUE, "ultrachat")
    )
    worker = {"__name__": "test"}
    exec(bundle_worker(), worker)  # noqa: S102 - run only our bundled, local worker
    for batches in (worker["batches"], peft_worker.batches):
        tok = Tokenizer()
        prompts.configure_prompt(tok, {"model": "Qwen/Qwen3-1.7B", "template": "chat"})
        ids, labels = batches([row], tok, answer_limit=256)[0]
        messages, kwargs = tok.calls[-1]
        assert [m["role"] for m in messages] == ["user", "assistant", "user"]
        assert messages[-1]["content"] == row["prompt"] and not kwargs["enable_thinking"]
        target = tok.encode(row["target"], add_special_tokens=False) + [tok.eos_token_id]
        assert labels == [-100] * (len(ids) - len(target)) + target
        with pytest.raises(ValueError, match="answer"):
            batches([row], tok, answer_limit=4)


def test_token_budget_fails_closed():
    rows = [{"split": "train", "id": f"{i}--question"} for i in range(100)]
    lengths = {r["id"]: [200, 80] for r in rows}
    aux = [{"id": "aux", "split": "train"}]
    with pytest.raises(ValueError, match="drift"):
        design.substitute(rows, aux, dict(lengths, aux=[840, 80]))
    with pytest.raises(ValueError, match="drift"):
        design.substitute(rows, aux, dict(lengths, aux=[200, 250]))
    with pytest.raises(ValueError, match="share"):
        design.substitute(rows, aux * 11, dict(lengths, aux=[200, 80]))


@pytest.fixture
def system(tmp_path, monkeypatch):
    svc, hub = build_test_service(tmp_path, Hub())
    svc.auth_set("hf_fakeintegration123456", persist="memory")
    for module in (study, app):
        monkeypatch.setattr(module, "get_service", lambda: svc)
    monkeypatch.setattr(launch, "tty", lambda: True)
    monkeypatch.setattr(launch, "check_machine", lambda *args: True)
    root = svc.registry.recipe_dir("lecture-advisor")
    rows = load_rows(root / "pilot.jsonl", "grounded")
    locked = [json.loads(line) for line in (root / "locked.jsonl").read_text().splitlines()]
    audit = {
        "pilot_rows_sha256": design.data_hash(rows),
        "locked_rows_sha256": design.data_hash(locked),
        "locked_reviewed": 0,
        "card_splits": {"locked": 150},
        "review_status": "draft",
        "license": "NC",
    }
    monkeypatch.setattr(design, "check", lambda *args: audit)
    from model_training.cli.finetune import corpus

    monkeypatch.setattr(corpus, "check", lambda *args: audit)
    monkeypatch.setattr(sources, "fetch", lambda *args: [DIALOGUE])
    monkeypatch.setattr(
        design.tokenizer, "measure", lambda svc, repo, rev, rows: {r["id"]: [200, 80] for r in rows}
    )
    return svc, hub


def cli(*args, stdin="", success=True):
    result = CliRunner().invoke(app.app, list(args), input=stdin, catch_exceptions=False)
    assert (result.exit_code == 0) == success, result.output
    return result.output


def test_study_end_to_end(system, monkeypatch):
    svc, hub = system
    matrix = json.loads(cli("study", "matrix", "--json"))["data"]
    assert matrix["local_verification_generations"] == 1350 and matrix["selection"]["lectures"] == 25
    assert len(matrix["train"]["courses"]) == 9
    assert "ultrachat" in cli("study", "sources")
    flags = ["lecture-advisor", "--tier", "pilot", "--model", "qwen", "--seed", "43"]
    mix = ["--mix", "ultrachat"]
    cli("study", "stage", "ultrachat")
    cli("study", "review", "ultrachat", stdin="n\n")
    cli("quote", *flags, *mix, success=False)
    cli("quote", "lecture-advisor", *mix, success=False)
    cli("run", *flags, *mix, "--init-adapter", "org/repo", success=False)
    cli("study", "review", "ultrachat", stdin="y\ntester\nreview-123\ny\n")
    out = json.loads(cli("quote", *flags, *mix, "--json"))["data"]
    assert out["train_rows"] == 1170 and out["eval_rows"] == 225
    assert out["manifest"]["settings"]["lecture_study"]["examples"] == 1
    assert "review-123" not in json.dumps(out)
    assert "No job submitted" in cli("run", *flags, *mix, stdin="n\n")
    assert not hub.created_repos and not hub.submitted_jobs
    cli("run", *flags, stdin="y\nb\n")
    control = svc.list_runs()[0].run_id
    cli("run", *flags, *mix, stdin="y\nb\n")
    assert len(hub.submitted_jobs) == 2
    record = next(r for r in svc.list_runs() if r.run_id != control)
    assert record.config["seed"] == 43 and "lecture_study" in record.config
    assert launch.result(svc, record.run_id)["examples_verified"]
    task, _, approved = verify.bound(svc, record)
    prepared = verify.evaluation_rows(svc, task, approved)
    assert len(prepared["selection"]) == 225 and len(prepared["rows"]) == 450
    compared = json.loads(cli("study", "compare", control, record.run_id, "--json"))["data"]
    assert compared["delta"] == 0 and compared["interval_95"] is None
    assert compared["candidate"]["recorded_usd"] is None
    assert "Preview only" in cli("study", "probe", record.run_id, "--course", "cs229")

    @contextmanager
    def session(*args, **kwargs):
        def send(batch):
            assert len(batch["base"]) == 3
            assert all(len(turn["history"]) == 2 for turn in batch["base"].values())
            return {"outputs": {k: dict.fromkeys(batch["base"], k) for k in ("base", "adapter")}}

        yield send

    monkeypatch.setattr(probes.replay, "worker_session", session)
    cli("study", "probe", record.run_id, "--local", "--course", "cs229", stdin="y\n")
    folder = next((svc.store.run_dir(record.run_id) / "finetune/probes").iterdir())
    packet = storage.read(folder / "packet.json")
    assert len(packet["cases"]) == 3 and "base_label" not in packet
    assert (folder / "key.json").stat().st_mode & 0o077 == 0
    path = design.folder(svc, "qwen", "ultrachat") / "candidates.json"
    data = storage.read(path)
    data["items"][0]["row"]["target"] = "tampered"
    storage.write(path, data)
    cli("quote", *flags, *mix, success=False)
    assert len(hub.submitted_jobs) == 2


def test_probes_are_selection_only():
    rows = load_rows(Path("recipes/lecture-advisor/pilot.jsonl"), "grounded")
    suite = probes.prompts(rows)
    assert len(suite) == 27 and len(probes.prompts(rows, "cs229")) == 3
    assert all("qubit" not in t["prompt"] for t in suite.values())
    with pytest.raises(ValueError):
        probes.prompts(rows, "unknown")


def test_inspect_only_lists_supported_sources(monkeypatch):
    sample = {
        "source": "alpha",
        "conversations": [
            {"from": "user", "value": "Explain."},
            {"from": "assistant", "value": "private contents"},
        ],
    }
    monkeypatch.setattr(
        sources, "fetch", lambda *args: [sample, {}, dict(sample, source="hf_12345678901234")]
    )
    result = sources.inspect_source(None, "infinity")
    assert result["labels"] == {"alpha": 1} and "private contents" not in str(result)
    monkeypatch.setattr(sources, "fetch", lambda *args: [{}])
    with pytest.raises(ValueError, match="supported"):
        sources.inspect_source(None, "infinity")


def test_worker_checks_approved_token_budget():
    tok = Tokenizer()
    prompts.configure_prompt(tok, {"model": "Qwen/Qwen3-1.7B", "template": "chat"})
    row = sources.as_row(
        sources.source_spec("ultrachat", None), sources.messages(DIALOGUE, "ultrachat")
    )
    head, tail = prompts.training_tokens(tok, row)
    counts = [len(head) + len(tail), len(tail)]
    budget = {"examples": 1, "mixed_tokens": counts, "public_tokens": counts}
    assert peft_worker.batches([row], tok, study=budget)
    with pytest.raises(ValueError, match="token counts"):
        peft_worker.batches([row], tok, study=dict(budget, mixed_tokens=[1, 2]))
