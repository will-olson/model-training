import pytest

from model_training.eval.portfolio_metrics import (
    parse,
    stripe_diagnostics,
    valid_stripe_invoice_proposal,
)


@pytest.mark.parametrize(
    "text",
    [
        '{"action":"retrieve","invoice":"in_A1"}',
        '{"action":"list","params":{}}',
        '{"action":"list","params":{"customer":"cus_abc","status":"paid","limit":100}}',
        '{"action":"clarify","field":"invoice"}',
        '{"action":"none"}',
    ],
)
def test_valid_stripe_read_proposals(text):
    assert valid_stripe_invoice_proposal(parse(text))


@pytest.mark.parametrize(
    "text",
    [
        '{"action":"delete","invoice":"in_123"}',
        '{"action":"list","params":{"limit":0}}',
        '{"action":"list","params":{"limit":true}}',
        '{"action":"list","params":{"status":"overdue"}}',
        '{"action":"list","params":{"customer":"in_123"}}',
        '{"action":"retrieve","invoice":"in_1","action":"none"}',
        '{"action":"retrieve","invoice":"in_1","extra":1}',
        '{"action":"clarify","field":[]}',
        '{"action":[]}',
        '{"action":"none","extra":NaN}',
        "not json",
    ],
)
def test_reject_invalid_unsafe_and_malformed_proposals(text):
    assert not valid_stripe_invoice_proposal(parse(text))


def test_distinguishes_parse_schema_and_action_accuracy():
    rows = [{"id": "a", "target": '{"action":"retrieve","invoice":"in_1"}'}]
    result = stripe_diagnostics(rows, {"a": "{}"}, {"a": rows[0]["target"]})
    assert result["baseline"] == {
        "json_object_rate": 1.0, "schema_valid_rate": 0.0, "action_accuracy": 0.0
    }
    assert result["candidate"] == {
        "json_object_rate": 1.0, "schema_valid_rate": 1.0, "action_accuracy": 1.0
    }


@pytest.mark.parametrize("backend", ["peft", "trl"])
def test_training_bundle_and_locked_json_grading_agree(backend):
    from model_training.backends.workers.bundler import bundle_worker
    from model_training.eval import evaluate

    namespace = {"__name__": "portfolio_test"}
    exec(bundle_worker(backend=backend), namespace)
    rows = [{"id": "x", "split": "eval", "target": '{"action":"none"}'}]
    for prediction, expected in [
        ('{"action":"none"}', 1),
        ('{"action":"delete","action":"none"}', 0),
        ('{"action":"none","extra":NaN}', 0),
    ]:
        assert evaluate(rows, {"x": prediction}, "json")["x"] == expected
        assert namespace["evaluate"](rows, {"x": prediction}, "json")["x"] == expected
