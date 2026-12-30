import json
from model_training.cli.finetune.baselines import reconcile_rules


def test_missing_values_take_precedence_and_use_reference_field_names():
    record = {"invoice": {"id": "A", "amount": None, "currency": "USD"},
              "payment": {"invoice_id": "B", "amount": 100, "currency": "USD"}}
    row = {"split": "eval", "prompt": "Record: " + json.dumps(record),
           "target": json.dumps({"decision": "insufficient", "fields": ["amount"]})}
    assert reconcile_rules([row])["correct"] == 1
    record["invoice"]["amount"] = 100
    row["prompt"] = "Record: " + json.dumps(record)
    row["target"] = json.dumps({"decision": "mismatch", "fields": ["invoice_id"]})
    assert reconcile_rules([row])["correct"] == 1
