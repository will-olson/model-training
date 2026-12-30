import pytest

from codex.scripts.preflight import check_rows
from model_training.backends.workers.prompts import configure_prompt


class FakeTokenizer:
    eos_token_id = 1
    chat_template = "enable_thinking"

    def apply_chat_template(self, messages, *, tokenize, add_generation_prompt, **kwargs):
        assert not tokenize and add_generation_prompt
        assert kwargs["enable_thinking"] is False
        return "user: " + messages[0]["content"] + "\nassistant:"

    def encode(self, text, *, add_special_tokens):
        assert not add_special_tokens
        return list(text.encode())


def test_preflight_uses_native_prompt_and_checks_answer_limit():
    tok = FakeTokenizer()
    configure_prompt(tok, {"model": "Qwen/Qwen3-0.6B", "template": "chat"})
    assert check_rows(tok, [{"prompt": "hello", "target": "ok"}], 8) == (25, 3)
    with pytest.raises(ValueError, match="generation limit"):
        check_rows(tok, [{"prompt": "hello", "target": "x" * 8}], 8)


def test_preflight_rejects_long_context():
    tok = FakeTokenizer()
    configure_prompt(tok, {"model": "Qwen/Qwen3-0.6B", "template": "chat"})
    with pytest.raises(ValueError, match="context"):
        check_rows(tok, [{"prompt": "x" * 1024, "target": "ok"}], 128)
