"""Long-answer checks for the Stanford advisor and existing text workers."""

import pytest
from pydantic import ValidationError

from codex.scripts.preflight import check_rows
from model_training.backends.workers import peft_worker, trl_worker
from model_training.core.models import RecipeSpec


class CharacterTokenizer:
    eos_token_id = 1

    def encode(self, text, *, add_special_tokens):
        assert add_special_tokens is False
        return list(text.encode())


def example(length):
    return {"id": "one", "split": "train", "prompt": "Explain.", "target": "a" * length}


def test_long_answer_is_opt_in_for_both_workers():
    tok = CharacterTokenizer()
    row = example(200)
    with pytest.raises(ValueError, match="answer"):
        peft_worker.batches([row], tok)
    with pytest.raises(ValueError, match="answer"):
        trl_worker.check_lengths([row], tok)

    assert len(peft_worker.batches([row], tok, answer_limit=256)) == 1
    trl_worker.check_lengths([row], tok, answer_limit=256)
    check_rows(tok, [row], 256)

    with pytest.raises(ValueError, match="answer"):
        peft_worker.batches([example(256)], tok, answer_limit=256)
    with pytest.raises(ValueError, match="answer"):
        trl_worker.check_lengths([example(256)], tok, answer_limit=256)


def test_long_answer_still_respects_context_and_rejected_limits():
    tok = CharacterTokenizer()
    row = dict(example(20), prompt="x" * 1000)
    with pytest.raises(ValueError, match="context"):
        peft_worker.batches([row], tok, answer_limit=256)
    with pytest.raises(ValueError, match="context"):
        trl_worker.check_lengths([row], tok, answer_limit=256)
    with pytest.raises(ValueError, match="answer"):
        trl_worker.check_lengths([dict(example(20), rejected="x" * 256)], tok, answer_limit=256)


def test_recipe_limit_is_bounded():
    values = dict(key="advisor", name="Advisor", repo="example/model", logo="task.svg",
                  domain="Education", metric="exact", task="Explain", goal="Explain", note="Example")
    assert RecipeSpec(**values).generation_limit == 128
    assert RecipeSpec(**values, generation_limit=256).generation_limit == 256
    with pytest.raises(ValidationError):
        RecipeSpec(**values, generation_limit=257)
