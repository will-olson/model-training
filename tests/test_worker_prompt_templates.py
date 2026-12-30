"""Offline checks for worker prompt formatting and per-preset configuration."""

import sys
from contextlib import nullcontext
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from model_training.backends.workers import peft_worker, trl_worker
from model_training.backends.workers.bundler import bundle_worker
from model_training.backends.workers.prompts import configure_prompt
from model_training.core.models import JobPreset
from tests.conftest import build_test_service


class Tokenizer:
    eos_token_id = 999
    chat_template = "{% if enable_thinking %}thinking{% endif %}"

    def __init__(self):
        self.calls = []

    def apply_chat_template(self, messages, **kwargs):
        self.calls.append((messages, kwargs))
        return "CHAT:" + messages[0]["content"] + ":ASSISTANT"

    def encode(self, text, *, add_special_tokens):
        assert add_special_tokens is False
        return [ord(c) for c in text]

    def decode(self, tokens, *, skip_special_tokens):
        assert skip_special_tokens is True
        return "ok"


@pytest.mark.parametrize("backend", ["peft", "trl"])
def test_legacy_task_and_chat_generation_parity(backend, monkeypatch):
    tok = Tokenizer()
    worker = peft_worker if backend == "peft" else trl_worker

    class Model:
        device = "cpu"

        def __init__(self):
            self.inputs = []

        def eval(self):
            return self

        def generate(self, *, input_ids, **kwargs):
            self.inputs.append(input_ids[0])
            return [input_ids[0] + [42]]

    class Output:
        def __getitem__(self, key):
            row, part = key
            return self.rows[row][part]

        def __init__(self, rows):
            self.rows = rows

    model = Model()
    original_generate = model.generate
    model.generate = lambda **kwargs: Output(original_generate(**kwargs))
    monkeypatch.setitem(
        sys.modules, "torch",
        SimpleNamespace(tensor=lambda rows, device: rows, ones_like=lambda x: x, inference_mode=nullcontext),
    )

    configure_prompt(tok, {"model": "Qwen/Qwen3-0.6B"})
    assert worker.generate(model, tok, "hello") == "ok"
    expected_task = tok.encode("### Task\nhello\n### Answer\n", add_special_tokens=False)
    assert model.inputs[-1] == expected_task
    assert tok.calls == []

    configure_prompt(tok, {"model": "Qwen/Qwen3-0.6B", "template": "chat"})
    assert worker.generate(model, tok, "hello") == "ok"
    assert worker.generate(model, tok, "hello") == "ok"
    assert model.inputs[-2] == model.inputs[-1] == tok.encode("CHAT:hello:ASSISTANT", add_special_tokens=False)
    assert all(call[1]["enable_thinking"] is False for call in tok.calls)
    if backend == "peft":
        rows = [{"split": "train", "prompt": "hello", "target": "answer"}]
        ids, labels = peft_worker.batches(rows, tok)[0]
        head = model.inputs[-1]
        assert ids[:len(head)] == head
        assert labels[:len(head)] == [-100] * len(head)
    else:
        assert trl_worker.format_prompt(tok, "hello") == "CHAT:hello:ASSISTANT"


def test_qwen_thinking_option_is_not_sent_to_other_models():
    tok = Tokenizer()
    configure_prompt(tok, {"model": "meta-llama/Llama-3.2-3B-Instruct", "template": "chat"})
    trl_worker.format_prompt(tok, "hi")
    assert "enable_thinking" not in tok.calls[-1][1]
    configure_prompt(tok, {"model": "Qwen/Qwen2.5-0.5B-Instruct", "template": "chat"})
    trl_worker.format_prompt(tok, "hi")
    assert "enable_thinking" not in tok.calls[-1][1]


def test_qwen_missing_thinking_switch_fails_closed():
    tok = Tokenizer()
    tok.chat_template = "{{ messages }}"
    configure_prompt(tok, {"model": "Qwen/Qwen3-1.7B", "template": "chat"})
    with pytest.raises(ValueError, match="enable_thinking"):
        peft_worker.encode(tok, "hello")


@pytest.mark.parametrize("backend", ["peft", "trl"])
def test_bundled_worker_contains_same_prompt_implementation(backend):
    namespace = {"__name__": "standalone"}
    exec(bundle_worker(backend=backend), namespace)
    tok = Tokenizer()
    namespace["configure_prompt"](tok, {"model": "Qwen/Qwen3-1.7B", "template": "chat"})
    assert namespace["encode_prompt"](tok, "hello") == tok.encode("CHAT:hello:ASSISTANT", add_special_tokens=False)
    assert tok.calls[-1][1]["enable_thinking"] is False


def test_preset_template_override_is_sealed_in_plan(tmp_path, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr("model_training.core.auth.hf_get_cached_token", lambda: None)
    svc, api = build_test_service(tmp_path)
    preset = svc.registry.find_preset("qwen-small-intent")[1]
    assert svc.plan_job(preset_id=preset.id).manifest["settings"]["template"] == "task"
    preset.template = "chat"
    chat_plan = svc.plan_job(preset_id=preset.id)
    assert chat_plan.manifest["settings"]["template"] == "chat"
    assert chat_plan.plan_id != svc.plan_job(recipe_key="qwen", model_id="qwen-small").plan_id
    assert not api.submitted_jobs
    with pytest.raises(ValidationError):
        JobPreset(id="bad", name="bad", summary="bad", template="invalid")
