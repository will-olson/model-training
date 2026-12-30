"""Unit tests for independent audit toolkit (generators/audit_independent)."""
import json
import sys
from pathlib import Path

AUDIT_DIR = Path(__file__).resolve().parent
if str(AUDIT_DIR) not in sys.path:
    sys.path.insert(0, str(AUDIT_DIR))

import common
import retrieval_baseline
import schema_check
import shortcut_probes


def test_prompt_skeleton_masks_entities_and_numbers():
    a = common.prompt_skeleton("Invoice INV-1001 for $1,234.56 dated 2026-12-30 from alice@acme.com")
    b = common.prompt_skeleton("Invoice INV-9999 for $9,876.54 dated 2025-01-02 from bob@beta.io")
    assert a == b
    assert "<id>" in a and "<amt>" in a and "<date>" in a and "<email>" in a


def test_diversity_metrics_basic():
    rows = [
        {"id": "1", "split": "train", "prompt": "Look up account ACC-100", "target": '{"a": 1}'},
        {"id": "2", "split": "train", "prompt": "Look up account ACC-200", "target": '{"a": 1}'},
        {"id": "3", "split": "eval", "prompt": "Refund invoice INV-300 for $50", "target": '{"a": 2}'},
    ]
    m = common.diversity_metrics(rows)
    assert m["rows"] == 3
    assert m["unique_skeletons"] == 2
    assert m["distinct_targets"] == 2
    assert abs(m["top_skeleton_share"] - round(2 / 3, 4)) < 1e-6


def test_schema_check_detects_extra_columns_and_dups(tmp_path):
    p = tmp_path / "sample.jsonl"
    rows = [
        {"id": "r1", "split": "train", "prompt": "Hello world", "target": "ok"},
        {"id": "r1", "split": "eval", "prompt": "hello   world", "target": "ok", "extra": 123},
    ]
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    res = schema_check.check_schema(p)
    assert res["rows"] == 2
    assert res["dup_ids"] == 1
    assert res["dup_normalized_prompts"] == 1
    assert res["extra_columns"] == {"extra": 1}


def test_shortcut_probes_majority_empty_and_not_covered(tmp_path):
    p = tmp_path / "chall.jsonl"
    rows = [
        {"id": "1", "split": "eval", "prompt": "p1", "target": '{"answer":"Not covered.","quote":"","citation":""}'},
        {"id": "2", "split": "eval", "prompt": "p2", "target": '{"answer":"Not covered.","quote":"","citation":""}'},
        {"id": "3", "split": "eval", "prompt": "p3", "target": '{"quotes":[]}'},
        {"id": "4", "split": "eval", "prompt": "p4", "target": '{"answer":"Yes","quote":"exact span","citation":"cs106a l01"}'},
    ]
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    res = shortcut_probes.probe_file(p, task="lecture_advisor")
    assert res["majority_target_rate"] == 0.5
    assert res["empty_output_rate"] == 0.25
    assert res["always_not_covered_semantic_rate"] == 0.5


def test_retrieval_baseline_flags_trivial_dataset(tmp_path):
    train = tmp_path / "train.jsonl"
    chall = tmp_path / "chall.jsonl"
    train_rows = [
        {"id": f"t{i}", "split": "train", "prompt": f"eventcode evt_alpha compliance none ticket {i}", "target": '{"q":"sec"}'}
        for i in range(5)
    ] + [
        {"id": f"b{i}", "split": "train", "prompt": f"eventcode evt_beta compliance hipaa ticket {i}", "target": '{"q":"bill"}'}
        for i in range(5)
    ]
    chall_rows = [
        {"id": "c1", "split": "eval", "prompt": "eventcode evt_alpha compliance none ticket 999", "target": '{"q":"sec"}'},
        {"id": "c2", "split": "eval", "prompt": "eventcode evt_beta compliance hipaa ticket 999", "target": '{"q":"bill"}'},
    ]
    train.write_text("\n".join(json.dumps(r) for r in train_rows) + "\n", encoding="utf-8")
    chall.write_text("\n".join(json.dumps(r) for r in chall_rows) + "\n", encoding="utf-8")
    res = retrieval_baseline.run_nn_retrieval(train, chall)
    assert res["accuracy"] == 1.0
    assert res["blocking_ge_95"] is True
