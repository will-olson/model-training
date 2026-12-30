"""Vision-language profile, plan path and worker checks. No weights are downloaded."""

import json
from pathlib import Path

import pytest

from model_training.backends.workers import peft_worker
from model_training.catalog import ModelProfile, profiles


def _rows(image=True):
    rows = []
    for i, split in enumerate(["train", "train", "eval"]):
        row = {"id": f"r{i}", "split": split, "prompt": f"Extract page {i}", "target": '{"total": 1}'}
        if image:
            row["image"] = f"charts/page_{i}.png"
        rows.append(row)
    return rows


def _write(folder: Path, rows):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "data.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return path


def _png(folder: Path, rel: str):
    from PIL import Image

    path = folder / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (8, 8), "white").save(path)


def test_profile_accepts_vision_lm_and_defaults_to_causal_lm():
    assert ModelProfile(id="v", repo="org/model", architecture="vision_lm").architecture == "vision_lm"
    assert ModelProfile(id="t", repo="org/model").architecture == "causal_lm"
    with pytest.raises(ValueError):
        ModelProfile(id="x", repo="org/model", architecture="image_lm")


def test_vision_profile_loads_from_catalog_file(tmp_path):
    from model_training.recipes import RecipeRegistry

    models = tmp_path / "catalog" / "models"
    models.mkdir(parents=True)
    (models / "tiny-vlm.yaml").write_text("id: tiny-vlm\nrepo: org/tiny-vlm\narchitecture: vision_lm\n")
    registry = RecipeRegistry(tmp_path / "recipes")
    (tmp_path / "recipes").mkdir()
    assert profiles(registry)["tiny-vlm"].architecture == "vision_lm"


def _service(tmp_path):
    from tests.conftest import build_test_service

    return build_test_service(tmp_path)[0]


def test_plan_accepts_image_rows_only_for_vision_profiles(tmp_path, monkeypatch):
    svc = _service(tmp_path)
    data = _write(tmp_path / "ds", _rows())
    # Use an in-memory profile override instead of writing into the repo catalog.
    from model_training import catalog

    real = catalog.profiles

    def fake(registry):
        found = dict(real(registry))
        found["tiny-vlm"] = ModelProfile(id="tiny-vlm", repo="org/tiny-vlm", architecture="vision_lm")
        return found

    monkeypatch.setattr(catalog, "profiles", fake)
    with pytest.raises(ValueError, match="text-only rows"):
        svc.plan_job(recipe_key="doc-to-json", dataset_path=data, model_id="qwen-small", flavor="l4x1")
    plan = svc.plan_job(recipe_key="doc-to-json", dataset_path=data, model_id="tiny-vlm", flavor="l4x1")
    assert plan.manifest["settings"]["architecture"] == "vision_lm"
    assert plan.train_rows == 2
    text = _write(tmp_path / "text", _rows(image=False))
    assert svc.plan_job(recipe_key="doc-to-json", dataset_path=text, model_id="qwen-small", flavor="l4x1").train_rows == 2


class _Ids:
    def __init__(self, ids):
        self.ids = ids
        self.shape = (1, len(ids))

    def __getitem__(self, index):
        return self

    def tolist(self):
        return list(self.ids)


class _Tok:
    eos_token_id = 2
    eos_token = "<eos>"

    def encode(self, text, add_special_tokens=False):
        return [7] * len(text.split())


class _Processor:
    tokenizer = _Tok()

    def apply_chat_template(self, messages, tokenize=False, add_generation_prompt=True):
        return "USER " + messages[0]["content"][1]["text"] + " ASSISTANT "

    def __call__(self, text, images, return_tensors="pt"):
        # Prompt ends with "ASSISTANT "; the answer adds tokens after it.
        prompt, _, answer = text[0].partition(" ASSISTANT ")
        ids = [5, 6, 6, 6] + [len(prompt)] + ([8] * len(answer.split()) if answer else [])
        return {"input_ids": _Ids(ids), "pixel_values": "image-tensor"}


def test_vision_batches_mask_prompt_and_keep_image_inputs(tmp_path):
    rows = _rows()
    for r in rows:
        _png(tmp_path, r["image"])
    examples = peft_worker.vision_batches(rows, _Processor(), {"template": "chat"}, tmp_path)
    assert len(examples) == 2
    inputs, labels = examples[0]
    assert inputs["pixel_values"] == "image-tensor"
    assert labels[:5] == [-100] * 5
    assert len(labels) == len(inputs["input_ids"].tolist())
    assert all(v != -100 for v in labels[5:])


def test_missing_image_fails_closed(tmp_path):
    pytest.importorskip("PIL")
    with pytest.raises(ValueError, match="Missing image"):
        peft_worker.load_image(tmp_path, {"id": "a", "image": "charts/none.png"})
    with pytest.raises(ValueError, match="need an image"):
        peft_worker.load_image(tmp_path, {"id": "b"})


def _vision_plan(tmp_path, monkeypatch):
    from model_training import catalog

    svc = _service(tmp_path)
    real = catalog.profiles

    def fake(registry):
        found = dict(real(registry))
        found["tiny-vlm"] = ModelProfile(id="tiny-vlm", repo="org/tiny-vlm", architecture="vision_lm")
        return found

    monkeypatch.setattr(catalog, "profiles", fake)
    data = _write(tmp_path / "ds", _rows())
    plan = svc.plan_job(recipe_key="doc-to-json", dataset_path=data, model_id="tiny-vlm", flavor="l4x1")
    return svc, plan


def test_vision_warm_start_is_rejected_when_planning(tmp_path, monkeypatch):
    from model_training.cli.finetune import warmstart

    svc, plan = _vision_plan(tmp_path, monkeypatch)

    def unexpected(*args, **kwargs):
        raise AssertionError("Adapter source should not be read for vision_lm")

    monkeypatch.setattr(warmstart, "_load_source", unexpected)
    with pytest.raises(ValueError, match="Warm-start .*not supported for vision_lm"):
        warmstart.resolve_init_adapter(svc, plan, "org/adapter")
    assert "init_adapter" not in plan.manifest


@pytest.mark.parametrize("location", ["settings", "manifest"])
def test_vision_warm_start_is_rejected_before_submission(tmp_path, monkeypatch, location):
    from decimal import Decimal

    svc, plan = _vision_plan(tmp_path, monkeypatch)
    settings = {"architecture": "vision_lm"}
    adapter = {"repo": "org/adapter"}
    if location == "settings":
        settings["init_adapter"] = adapter
    else:
        settings["manifest"] = {"init_adapter": adapter}
    with pytest.raises(ValueError, match="Warm-start .*not supported for vision_lm"):
        svc.provider.submit_adapter(
            object(), "unused", svc.registry.get(plan.recipe), _rows(), settings,
            minutes=30, budget=Decimal("5"),
        )


def test_text_warm_start_still_reads_adapter_source(tmp_path, monkeypatch):
    from model_training.cli.finetune import warmstart

    svc = _service(tmp_path)
    data = _write(tmp_path / "text", _rows(image=False))
    plan = svc.plan_job(recipe_key="doc-to-json", dataset_path=data, model_id="qwen-small", flavor="l4x1")

    def reached(*args, **kwargs):
        raise RuntimeError("reached adapter source")

    monkeypatch.setattr(warmstart, "_load_source", reached)
    with pytest.raises(RuntimeError, match="reached adapter source"):
        warmstart.resolve_init_adapter(svc, plan, "org/adapter")


def test_vision_worker_rejects_warm_start_before_loading(tmp_path):
    config = {"architecture": "vision_lm", "init_adapter": {"repo": "org/adapter"}}
    with pytest.raises(ValueError, match="Warm-start .*not supported for vision_lm"):
        peft_worker.base_model(config)
    with pytest.raises(ValueError, match="Warm-start .*not supported for vision_lm"):
        peft_worker.train_vision(None, None, [], config, tmp_path / "out", tmp_path)
    assert not (tmp_path / "out").exists()


def test_vision_worker_reports_missing_pillow(tmp_path, monkeypatch):
    import sys

    monkeypatch.setitem(sys.modules, "PIL", None)
    config = {"architecture": "vision_lm"}
    with pytest.raises(ValueError, match="Pillow.*requirements-train.txt"):
        peft_worker.base_model(config)
    with pytest.raises(ValueError, match="Pillow.*requirements-train.txt"):
        peft_worker.train_vision(None, None, [], config, tmp_path / "out", tmp_path)
    with pytest.raises(ValueError, match="Pillow.*requirements-train.txt"):
        peft_worker.load_image(tmp_path, {"id": "a", "image": "charts/a.png"})
