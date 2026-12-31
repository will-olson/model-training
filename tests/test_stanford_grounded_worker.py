"""Grounded worker checks are bounded diagnostics, not semantic judges."""

import json

import pytest

from model_training.backends.workers.bundler import bundle_worker
from model_training.eval.bootstrap import evaluate
from model_training.eval.task_graders import grade, validated_context
from model_training.eval.validator import validate_rows


EXCERPT = "Gradient descent takes steps controlled by the learning rate."
CITATION = "cs229-l02"


def context(kind="check", terms=None):
    return {"excerpt": EXCERPT, "citation": CITATION, "kind": kind, "required_terms": terms or []}


def value(verdict="supported", quote=EXCERPT, citation=CITATION):
    return json.dumps({"verdict": verdict, "quote": quote, "citation": citation})


def test_check_validates_verdict_quote_citation_and_abstention():
    ctx = context()
    expected = value()
    assert grade("lecture-grounded", expected, expected, ctx)
    assert not grade("lecture-grounded", value("contradicted"), expected, ctx)
    assert not grade("lecture-grounded", value(quote="fabricated quote"), expected, ctx)
    assert not grade("lecture-grounded", value(citation="another-lecture"), expected, ctx)
    assert not grade("lecture-grounded", value(quote=""), expected, ctx)
    missing = value("not_covered", "")
    assert grade("lecture-grounded", missing, missing, ctx)
    assert not grade("lecture-grounded", value("not_covered"), missing, ctx)
    assert not grade("lecture-grounded", value("not_covered"), value("not_covered"), ctx)


def test_advisor_lexical_checks_do_not_claim_semantic_correctness():
    ctx = context("advisor", ["learning rate"])
    target = json.dumps({"answer": "The learning rate controls the step size.",
                         "quote": EXCERPT, "citation": CITATION})
    assert grade("lecture-grounded", target, target, ctx)
    missing_term = json.dumps({"answer": "It controls step size.", "quote": EXCERPT, "citation": CITATION})
    assert not grade("lecture-grounded", missing_term, target, ctx)
    # This passes lexical diagnostics despite being wrong: a human must score meaning.
    false_answer = json.dumps({"answer": "The learning rate never controls steps.",
                               "quote": EXCERPT, "citation": CITATION})
    assert grade("lecture-grounded", false_answer, target, ctx)


def test_not_covered_requires_reference_abstention():
    ctx = context("advisor")
    target = json.dumps({"answer": "The excerpt does not say.", "quote": "", "citation": CITATION})
    invented = json.dumps({"answer": "The answer is 42.", "quote": "", "citation": CITATION})
    assert grade("lecture-grounded", target, target, ctx)
    assert not grade("lecture-grounded", invented, target, ctx)


def test_dataset_requires_exact_grounding_in_prompt():
    row = {"id": "test", "split": "eval", "prompt": f"Source {CITATION}: {EXCERPT}",
           "target": value(), "context": json.dumps(context())}
    assert validate_rows([row], "grounded", single=True) == [row]
    assert evaluate([row], {"test": value()}, "grounded") == {"test": 1}
    with pytest.raises(ValueError, match="Invalid reference"):
        validate_rows([dict(row, prompt="An unrelated question")], "grounded", single=True)
    with pytest.raises(ValueError):
        validated_context("grounded", json.dumps(dict(context(), required_terms=["x", "X"])))


@pytest.mark.parametrize("backend", ["peft", "trl"])
def test_grounded_metric_is_bundled(backend):
    namespace = {"__name__": "standalone"}
    exec(bundle_worker(backend=backend), namespace)
    row = {"id": "x", "split": "eval", "prompt": f"{CITATION}: {EXCERPT}",
           "target": value(), "context": json.dumps(context())}
    assert namespace["validate_rows"]([row], "grounded", single=True) == [row]
    assert namespace["evaluate"]([row], {"x": value()}, "grounded") == {"x": 1}
