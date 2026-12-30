"""Contract, isolation and frozen-input tests for public portfolio conversion."""

import hashlib
import json
import os
from pathlib import Path

import pytest

from codex.scripts import convert_public_import as conv
from codex.scripts.import_public_datasets import CUAD_CARD_REV, SOURCES, SPLITS
from model_training.eval import portfolio
from model_training.eval.validator import validate_rows


def ident(value):
    return hashlib.sha256(value.encode()).hexdigest()


def source_row(split, index, dataset="cuad", *, prompt=None, target=None, group=None):
    if prompt is None:
        prompt = (f"Question {split} {index}\nExcerpt: A quote." if dataset == "cuad"
                  else f"Schema: CREATE TABLE t{index}(id INT)\nQuestion {split} {index}")
    if target is None:
        target = {"quotes": []} if dataset == "cuad" else {"sql": f"SELECT id FROM t{index}"}
    return {"id": ident(f"{split}-{index}"), "group": ident(group or f"{split}-{index}"),
            "split": "train" if split == "train" else "eval", "prompt": prompt,
            "target": json.dumps(target)}


def make_source(path, dataset="cuad", extras=None):
    path.mkdir()
    repo, revision, files = SOURCES[dataset]
    parts = {split: [source_row(split, 0, dataset), source_row(split, 1, dataset)]
             for split in SPLITS}
    for split, rows in (extras or {}).items():
        parts[split].extend(rows)
    hashes = {}
    for split, rows in parts.items():
        data = "".join(conv.compact(r) + "\n" for r in rows).encode()
        (path / f"{split}.jsonl").write_bytes(data)
        hashes[f"{split}.jsonl"] = conv.sha(data)
    manifest = {
        "format": "public-dataset-import-v1", "dataset": dataset,
        "source": {"repo": repo, "revision": revision, "files_sha256": files,
                   "card_revision": CUAD_CARD_REV if dataset == "cuad" else revision,
                   "license": "CC-BY-4.0", "attribution": "Original authors",
                   "url": "https://example.test/data", "license_url": "https://example.test/license"},
        "notice": "Underlying contracts may have separate rights.",
        "counts": {s: len(rows) for s, rows in parts.items()},
        "groups": {s: len({r["group"] for r in rows}) for s, rows in parts.items()},
        "output_sha256": hashes,
    }
    (path / "manifest.json").write_bytes(conv.pretty(manifest))
    return parts


def prepared(path):
    return portfolio.prepare(path / "evaluation-manifest.json", path / "locked.jsonl",
                             path / "training.jsonl", path / "locked-groups.json",
                             path / "training-groups.json")


def test_cuad_converts_to_frozen_portfolio_and_preserves_rights(tmp_path):
    input_dir, output = tmp_path / "input", tmp_path / "pack"
    parts = make_source(input_dir)
    result = conv.convert(input_dir, output)
    data = prepared(output)
    assert result["counts"] == {"train": 2, "selection": 2, "locked": 2}
    assert len(data["train"]) == 4 and len(data["test"]) == 2
    assert data["manifest"]["metric"] == "json"
    assert data["manifest"]["safety_groups"] == ["not_found"]
    assert all(json.loads(row["target"]) == {"quotes": []} for row in data["test"])
    assert set(data["test_groups"]) == {r["id"] for r in parts["locked"]}
    provenance = json.loads((output / "provenance.json").read_text())
    assert provenance["import_manifest"]["notice"] == "Underlying contracts may have separate rights."
    assert provenance["conversion"]["tokenizer_validated"] is False
    bundle = json.loads((output / "bundle-manifest.json").read_text())
    assert all(conv.sha((output / name).read_bytes()) == digest
               for name, digest in bundle["files_sha256"].items())
    assert (output.stat().st_mode & 0o077) == 0
    assert ((output / "training.jsonl").stat().st_mode & 0o077) == 0
    baseline = {r["id"]: '{"quotes":[]}' for r in data["test"]}
    result = portfolio.score(data, baseline, baseline)
    assert result["baseline"] == 1
    assert result["gate"]["decision"] == "inconclusive"


def test_sql_execution_requires_fixtures_and_json_is_explicit(tmp_path):
    input_dir = tmp_path / "input"
    make_source(input_dir, "sql")
    for metric in (None, "sql"):
        output = tmp_path / ("no-fixtures-" + str(metric))
        with pytest.raises(ValueError, match="execution fixtures"):
            conv.convert(input_dir, output, metric)
        assert not output.exists()
    output = tmp_path / "reference-only"
    result = conv.convert(input_dir, output, "json")
    assert result["metric"] == "json" and result["sql_execution_scoring"] is False
    data = prepared(output)
    assert data["manifest"]["metric"] == "json"
    with pytest.raises(ValueError, match="Invalid reference target"):
        validate_rows(data["train"], "sql")
    provenance = json.loads((output / "provenance.json").read_text())
    assert "reference comparison" in provenance["conversion"]["scoring"]


def test_collision_filter_keeps_splits_isolated(tmp_path):
    input_dir = tmp_path / "input"
    extras = {
        "train": [
            source_row("train", 2, prompt="Repeated Prompt\nExcerpt: A quote."),
            source_row("train", 3, prompt="Same prompt\nExcerpt: A quote."),
            source_row("train", 4, prompt="same   prompt\nExcerpt: A quote."),
            source_row("train", 5, prompt="Conflict\nExcerpt: A quote.", target={"quotes": []}),
            source_row("train", 6, prompt="conflict\nExcerpt: A quote.", target={"quotes": ["A quote."]}),
        ],
        "locked": [source_row("locked", 2, prompt="  repeated  prompt\nExcerpt: A quote.")],
    }
    make_source(input_dir, extras=extras)
    output = tmp_path / "pack"
    result = conv.convert(input_dir, output)
    assert result["excluded"] == {"cross_split_prompt": 2, "same_split_duplicate": 1,
                                  "conflicting_normalized_prompt": 2}
    data = prepared(output)
    assert len(data["train"]) == 5 and len(data["test"]) == 2
    assert not any("Repeated" in row["prompt"] for row in data["train"])


def test_leaked_group_fails_without_output(tmp_path):
    path = tmp_path / "input"
    extras = {"locked": [source_row("locked", 4, group="train-0")]}
    make_source(path, extras=extras)
    with pytest.raises(ValueError, match="Group leakage"):
        conv.convert(path, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_tampering_and_no_overwrite(tmp_path):
    path, output = tmp_path / "input", tmp_path / "output"
    make_source(path)
    conv.convert(path, output)
    existing = (output / "training.jsonl").read_bytes()
    with pytest.raises(FileExistsError):
        conv.convert(path, output)
    assert (output / "training.jsonl").read_bytes() == existing
    with (path / "train.jsonl").open("ab") as stream:
        stream.write(b"\n")
    with pytest.raises(ValueError, match="checksum mismatch"):
        conv.convert(path, tmp_path / "other")
    with (output / "locked.jsonl").open("ab") as stream:
        stream.write(b"\n")
    with pytest.raises(ValueError, match="checksum mismatch"):
        prepared(output)


def test_bad_provenance_bad_quotes_and_recipe_guard(tmp_path, monkeypatch):
    path = tmp_path / "input"
    extras = {"selection": [source_row("selection", 5, target={"quotes": ["not in excerpt"]})]}
    make_source(path, extras=extras)
    with pytest.raises(ValueError, match="not present"):
        conv.convert(path, tmp_path / "out")
    monkeypatch.setattr(conv, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="recipes"):
        conv.convert(path, tmp_path / "recipes" / "new")
    with pytest.raises(ValueError, match="inside"):
        conv.convert(path, path / "new")
    manifest = json.loads((path / "manifest.json").read_text())
    manifest["source"]["revision"] = "0" * 40
    (path / "manifest.json").write_bytes(conv.pretty(manifest))
    with pytest.raises(ValueError, match="provenance"):
        conv.convert(path, tmp_path / "out")


def test_duplicate_json_keys_are_rejected():
    with pytest.raises(ValueError, match="Duplicate JSON key"):
        conv.strict_json('{"quotes": [], "quotes": ["x"]}')


@pytest.mark.parametrize("dataset", ["cuad", "sql"])
def test_real_portfolio_pack_when_requested(dataset):
    root = os.environ.get("PUBLIC_PORTFOLIO_PACKS_ROOT")
    if not root:
        pytest.skip("Set PUBLIC_PORTFOLIO_PACKS_ROOT to test real local packs")
    path = Path(root) / f"public-portfolio-{dataset}-2026-12-29"
    pack = prepared(path)
    provenance = json.loads((path / "provenance.json").read_text())
    counts = provenance["conversion"]["counts"]
    assert len(pack["test"]) == counts["locked"]
    assert len(pack["train"]) == counts["train"] + counts["selection"]
    bundle = json.loads((path / "bundle-manifest.json").read_text())
    assert all(conv.sha((path / name).read_bytes()) == digest
               for name, digest in bundle["files_sha256"].items())
