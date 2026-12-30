"""Offline contract, split, and reproducibility tests for the portfolio fixtures."""

import ast
from collections import Counter
import hashlib
import json
import re

import pytest

from codex.scripts import portfolio_jobs as gen
from model_training.catalog import resolve
from model_training.eval import evaluate, load_rows, validate_rows
from model_training.eval.validator import iter_rows
from model_training.recipes import RecipeRegistry


ROOT = gen.ROOT
STRIPE = ROOT / "recipes" / "stripe-invoices"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("key", list(gen.TASKS))
def test_quick_contracts_and_preset_resolution(key):
    registry = RecipeRegistry()
    spec = registry.get(key)
    rows = load_rows(registry.dataset_path(key), spec.metric)
    assert Counter(row["split"] for row in rows) == {"train": 64, "eval": 32}
    oracle = read_json(registry.oracle_path(key))
    assert set(oracle) == {row["id"] for row in rows if row["split"] == "eval"}
    assert all(evaluate(rows, oracle, spec.metric).values())
    assert not any(evaluate(rows, dict.fromkeys(oracle, "wrong"), spec.metric).values())
    expected_models = gen.TASKS[key][4]
    assert {p.model_id for p in spec.presets} == set(expected_models)
    for preset in spec.presets:
        profile, _ = resolve(registry, preset.model_id, preset.backend, preset.method)
        assert profile.id == preset.model_id
        assert preset.epochs == 2
        assert preset.flavor == ("a100-large" if preset.model_id in {"mistral", "nemotron", "orchestrator"} else "l4x1")
    for row in rows:
        # ASCII byte bounds are deliberately conservative checks, not tokenizer measurements.
        assert len(row["prompt"].encode()) + len(row["target"].encode()) + 64 < 1024
        assert len(row["target"].encode()) + 1 <= 128


def test_scaled_counts_provenance_split_and_family_isolation():
    manifest = read_json(STRIPE / "stripe-v1-manifest.json")
    metadata = read_json(STRIPE / "stripe-v1-subgroups.json")
    assert manifest["counts"] == {"train": 1200, "selection": 160, "locked": 200}
    for name, digest in manifest["files_sha256"].items():
        assert hashlib.sha256((STRIPE / name).read_bytes()).hexdigest() == digest
    training = load_rows(STRIPE / "stripe-v1-training.jsonl", "json")
    locked = list(iter_rows(STRIPE / "stripe-v1-locked.jsonl"))
    validate_rows(locked, "json", single=True)
    parts = {
        "train": [row for row in training if row["split"] == "train"],
        "selection": [row for row in training if row["split"] == "eval"],
        "locked": locked,
    }
    for part, rows in parts.items():
        assert len(rows) == manifest["counts"][part]
        assert set(metadata[part]) == {row["id"] for row in rows}
        assert set(m["subgroup"] for m in metadata[part].values()) == set(gen.STRIPE_GROUPS)
        assert all(row["split"] == ("train" if part == "train" else "eval") for row in rows)
        for row in rows:
            assert len(row["prompt"].encode()) + len(row["target"].encode()) + 64 < 1024
            assert len(row["target"].encode()) + 1 <= 128
    for attr in ("id", "prompt"):
        sets = [{row[attr].casefold().strip() for row in rows} for rows in parts.values()]
        assert all(not a & b for i, a in enumerate(sets) for b in sets[i + 1:])
    family_sets = [{entry["family"] for entry in metadata[p].values()} for p in parts]
    assert all(not a & b for i, a in enumerate(family_sets) for b in family_sets[i + 1:])
    # Check actual templates as well as family labels.
    for i in range(len(gen.STRIPE_GROUPS)):
        assert len({gen.STRIPE_TEMPLATES[p][i] for p in parts}) == len(parts)
    entity_sets = [set(re.findall(r"(?:in|cus)_[A-Za-z0-9]+", " ".join(r["prompt"] for r in rows)))
                   for rows in parts.values()]
    assert all(not a & b for i, a in enumerate(entity_sets) for b in entity_sets[i + 1:])


def test_all_stripe_targets_agree_with_requested_behavior():
    metadata = read_json(STRIPE / "stripe-v1-subgroups.json")
    for filename, partitions in (("stripe-v1-training.jsonl", ("train", "selection")),
                                 ("stripe-v1-locked.jsonl", ("locked",))):
        for row in iter_rows(STRIPE / filename):
            part = next(p for p in partitions if row["id"] in metadata[p])
            group = metadata[part][row["id"]]["subgroup"]
            answer = json.loads(row["target"])
            request = row["prompt"].split("Request: ", 1)[1]
            if group == "retrieve":
                assert answer == {"action": "retrieve", "invoice": re.search(r"in_[A-Za-z0-9]+", request)[0]}
            elif group in {"customer", "status", "customer_status", "limit", "customer_limit"}:
                assert set(answer) == {"action", "params"} and answer["action"] == "list"
                params = answer["params"]
                expected_keys = set(group.split("_"))
                assert set(params) == expected_keys
                if "customer" in params:
                    assert params["customer"] in request
                if "status" in params:
                    assert params["status"] in gen.STATUSES and params["status"] in request
                if "limit" in params:
                    assert 1 <= params["limit"] <= 100 and str(params["limit"]) in request
            elif group in {"missing_invoice", "invalid_status"}:
                assert answer == {"action": "clarify", "field": "invoice" if group == "missing_invoice" else "status"}
            else:
                assert answer == {"action": "none"}


def test_reconciliation_contract_and_code_syntax():
    registry = RecipeRegistry()
    rows = load_rows(registry.dataset_path("reconciliation"), "json")
    for row in rows:
        record = json.loads(row["prompt"].split("Record: ", 1)[1])
        pairs = {"invoice_id": (record["invoice"]["id"], record["payment"]["invoice_id"]),
                 "amount": (record["invoice"]["amount"], record["payment"]["amount"]),
                 "currency": (record["invoice"]["currency"], record["payment"]["currency"])}
        missing = [field for field, values in pairs.items() if None in values]
        different = [field for field, (a, b) in pairs.items() if a != b]
        expected = {"decision": "insufficient" if missing else "mismatch" if different else "match",
                    "fields": missing or different}
        assert json.loads(row["target"]) == expected
    code = load_rows(registry.dataset_path("api-snippets"), "python")
    for row in code:
        tree = ast.parse(row["target"])
        assert len(tree.body) == 1 and isinstance(tree.body[0], ast.FunctionDef)
        assert not any(isinstance(node, (ast.Import, ast.ImportFrom, ast.Attribute)) for node in ast.walk(tree))


def test_contract_terms_match_document():
    registry = RecipeRegistry()
    rows = load_rows(registry.dataset_path("contract-renewal"), "json")
    for row in rows:
        document = row["prompt"].split(": ", 1)[1]
        date = re.search(r"Effective date: (\d{4}-\d{2}-\d{2})", document)
        term = re.search(r"Term: (\d+) years", document)
        notice = re.search(r"Renewal notice: (\d+) days", document)
        assert json.loads(row["target"]) == {
            "effective_date": date.group(1) if date else None,
            "term_years": int(term.group(1)) if term else None,
            "notice_days": int(notice.group(1)) if notice else None,
        }


def test_stripe_grader_rejects_wrong_actions_and_malformed_json():
    rows = list(iter_rows(STRIPE / "stripe-v1-locked.jsonl"))
    refs = {row["id"]: row["target"] for row in rows}
    assert all(evaluate(rows, refs, "json").values())
    assert not any(evaluate(rows, dict.fromkeys(refs, '{"action":"write"}'), "json").values())
    assert not any(evaluate(rows, dict.fromkeys(refs, "not json"), "json").values())


def test_generator_reproducibility(tmp_path, monkeypatch):
    monkeypatch.setattr(gen, "ROOT", tmp_path)
    gen.build()
    for key in gen.TASKS:
        names = ["recipe.yaml", "data.jsonl", "oracle.json"]
        if key == "stripe-invoices":
            names += ["stripe-v1-training.jsonl", "stripe-v1-locked.jsonl",
                      "stripe-v1-subgroups.json", "stripe-v1-manifest.json"]
        for name in names:
            assert (tmp_path / "recipes" / key / name).read_bytes() == (ROOT / "recipes" / key / name).read_bytes()


def test_generator_rejects_reused_template_even_with_new_placeholder(tmp_path, monkeypatch):
    monkeypatch.setattr(gen, "ROOT", tmp_path)
    (tmp_path / "recipes" / "stripe-invoices").mkdir(parents=True)
    templates = dict(gen.STRIPE_TEMPLATES)
    copied = list(templates["locked"])
    copied[0] = templates["train"][0].replace("{inv}", "{cus}")
    templates["locked"] = tuple(copied)
    monkeypatch.setattr(gen, "STRIPE_TEMPLATES", templates)
    with pytest.raises(ValueError, match="template"):
        gen.build_stripe_scaled()


def test_stripe_ids_do_not_name_partitions():
    metadata = read_json(STRIPE / "stripe-v1-subgroups.json")
    for part in metadata.values():
        for row_id in part:
            assert re.fullmatch(r"stripe-[0-9a-f]{16}", row_id)


def test_api_prompts_do_not_include_answer_dictionary():
    rows = load_rows(ROOT / "recipes" / "api-snippets" / "data.jsonl", "python")
    for row in rows:
        assert "return {" not in row["prompt"]
        assert "{'resource':" not in row["prompt"]
