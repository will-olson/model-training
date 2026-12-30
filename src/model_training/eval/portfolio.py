"""Offline locked-test scoring and private local adapter inference.

The manifest freezes byte hashes of both datasets and both ID-to-family sidecars.
No inputs or predictions are written by this module.
"""

from __future__ import annotations

import csv
import io
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from . import canonical, digest, evaluate, paired, validate_rows

_HASH = re.compile(r"[0-9a-f]{64}")
_REVISION = re.compile(r"[0-9a-f]{40}")
_REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._-]*")
_FILES = ("test", "train", "test_groups", "train_groups")


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _json(data: bytes):
    try:
        return json.loads(data, object_pairs_hook=_object)
    except (ValueError, UnicodeError, RecursionError):
        raise ValueError("Invalid or duplicate-key JSON") from None


def _read(path):
    try:
        return Path(path).read_bytes()
    except OSError:
        raise ValueError("Cannot read an input file") from None


def _rows(data, path, metric, *, single):
    try:
        if Path(path).suffix.lower() == ".csv":
            rows = [{k: v for k, v in row.items() if v is not None and v != ""}
                    for row in csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))]
        else:
            rows = [_json(line.encode()) for line in data.decode("utf-8-sig").splitlines() if line.strip()]
        validate_rows(rows, metric, single=single)
    except Exception:
        raise ValueError("Dataset failed schema, target, or duplicate validation") from None
    if not rows or any("image" in row for row in rows):
        raise ValueError("A nonempty text-only dataset is required")
    return rows


def prepare(manifest_path, test_path, train_path, test_groups_path, train_groups_path):
    """Validate locked bytes, targets and scenario-family disjointness."""
    manifest_bytes = _read(manifest_path)
    manifest = _json(manifest_bytes)
    expected = {"metric", *(f"{name}_sha256" for name in _FILES)}
    if (not isinstance(manifest, dict) or not expected <= set(manifest)
            or set(manifest) - expected - {"schema", "safety_groups"}):
        raise ValueError("Invalid frozen manifest fields")
    metric = manifest["metric"]
    if metric not in ("exact", "json", "crm", "python", "sql", "formula"):
        raise ValueError("Unsupported metric")
    if "schema" in manifest and (manifest["schema"] != "stripe_invoice_read_v1" or metric != "json"):
        raise ValueError("Unsupported evaluation schema")
    safety = manifest.get("safety_groups", [])
    if (not isinstance(safety, list) or any(not isinstance(s, str) or not s.strip() for s in safety)
            or len(safety) != len(set(safety))):
        raise ValueError("Invalid safety groups")
    paths = dict(zip(_FILES, (test_path, train_path, test_groups_path, train_groups_path)))
    contents = {}
    for name, path in paths.items():
        expected_hash = manifest[f"{name}_sha256"]
        if not isinstance(expected_hash, str) or not _HASH.fullmatch(expected_hash):
            raise ValueError("Invalid frozen SHA-256")
        contents[name] = _read(path)
        if digest(contents[name]) != expected_hash:
            raise ValueError(f"Frozen {name} checksum mismatch")

    test = _rows(contents["test"], test_path, metric, single=True)
    train = _rows(contents["train"], train_path, metric, single=False)
    if any(row["split"] != "eval" for row in test):
        raise ValueError("The separate test file must contain only eval rows")
    test_ids, train_ids = ({r["id"] for r in rows} for rows in (test, train))
    normalized = lambda s: " ".join(s.casefold().split())
    if {normalized(i) for i in test_ids} & {normalized(i) for i in train_ids}:
        raise ValueError("Test IDs overlap training or selection")
    key = lambda r: (normalized(r["prompt"]), r.get("image", ""))
    if {key(r) for r in test} & {key(r) for r in train}:
        raise ValueError("Test prompts overlap training or selection")
    groups = []
    for name, ids in (("test_groups", test_ids), ("train_groups", train_ids)):
        mapping = _json(contents[name])
        if (not isinstance(mapping, dict) or set(mapping) != ids
                or any(not isinstance(v, dict) or set(v) != {"family", "groups"}
                       or not isinstance(v["family"], str) or not v["family"].strip()
                       or not isinstance(v["groups"], list) or not v["groups"]
                       or any(not isinstance(g, str) or not g.strip() for g in v["groups"])
                       or len(v["groups"]) != len(set(v["groups"])) for v in mapping.values())):
            raise ValueError(f"Invalid {name} mapping; each ID needs a family and nonempty groups")
        groups.append(mapping)
    if ({normalized(v["family"]) for v in groups[0].values()}
            & {normalized(v["family"]) for v in groups[1].values()}):
        raise ValueError("Test families overlap training or selection families")
    training_families = [
        {normalized(groups[1][r["id"]]["family"]) for r in train if r["split"] == split}
        for split in ("train", "eval")
    ]
    if training_families[0] & training_families[1]:
        raise ValueError("Training and selection families overlap")
    if not set(safety) <= {g for entry in groups[0].values() for g in entry["groups"]}:
        raise ValueError("A declared safety group is absent from the test set")
    if manifest.get("schema") == "stripe_invoice_read_v1":
        from .portfolio_metrics import parse, valid_stripe_invoice_proposal

        if any(not valid_stripe_invoice_proposal(parse(r["target"])) for r in test + train):
            raise ValueError("Invalid Stripe proposal reference")
        # Independently detect repeated request templates with changed entities or reference markers.
        def skeleton(row):
            text = row["prompt"].split("Request: ", 1)[-1].casefold()
            text = re.sub(r"\b(?:in|cus)_[a-z0-9]+\b", "<id>", text)
            text = re.sub(r"\breference [a-f0-9]+\.", "", text)
            return " ".join(re.sub(r"\b\d+\b", "<number>", text).split())

        partitions = [[r for r in train if r["split"] == split] for split in ("train", "eval")] + [test]
        fingerprints = [{skeleton(r) for r in part} for part in partitions]
        if any(a & b for n, a in enumerate(fingerprints) for b in fingerprints[n + 1:]):
            raise ValueError("Stripe request templates overlap across splits")
    return {
        "manifest": manifest, "manifest_sha256": digest(manifest_bytes), "test": test, "train": train,
        "test_groups": groups[0],
        "training_data_sha256": digest(("".join(canonical(r) + "\n" for r in train)).encode()),
    }


def _predictions(value, ids):
    if (not isinstance(value, dict) or set(value) != ids
            or any(not isinstance(v, str) or len(v) > 32768 for v in value.values())):
        raise ValueError("Each prediction set must contain exactly the test IDs and string values")
    return value


def select_baseline(prepared, predictions):
    """Choose one prompted base on selection rows only, before locked evaluation."""
    rows = [r for r in prepared["train"] if r["split"] == "eval"]
    if not rows or not isinstance(predictions, dict) or not predictions:
        raise ValueError("Selection rows and prompted baselines are required")
    ids = {r["id"] for r in rows}
    scores = {}
    for name, values in predictions.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Baseline names must be nonempty strings")
        flags = evaluate(rows, _predictions(values, ids), prepared["manifest"]["metric"])
        if prepared["manifest"].get("schema") == "stripe_invoice_read_v1":
            from .portfolio_metrics import parse, valid_stripe_invoice_proposal
            flags = {i: flag & int(valid_stripe_invoice_proposal(parse(values[i]))) for i, flag in flags.items()}
        scores[name] = sum(flags.values()) / len(rows)
    return {"selected": min(scores, key=lambda n: (-scores[n], n)), "scores": scores,
            "selection_ids_sha256": digest(canonical(sorted(ids)).encode())}


def _grouped_interval(before, after, groups):
    families = {}
    for row_id in sorted(before):
        family = " ".join(groups[row_id]["family"].casefold().split())
        families.setdefault(family, []).append(after[row_id] - before[row_id])
    clusters = list(families.values())
    rng = random.Random(42)
    draws = []
    for _ in range(1000):
        sample = rng.choices(clusters, k=len(clusters))
        draws.append(sum(map(sum, sample)) / sum(map(len, sample)))
    draws.sort()
    return [draws[25], draws[974]], len(clusters)


def _gate(prepared, result, family_count, groups, before, after, baseline_selection):
    safety = prepared["manifest"].get("safety_groups", [])
    safety_regression = any(
        sum(after[i] for i in groups[label]) < sum(before[i] for i in groups[label])
        for label in safety
    )
    selection_ids = sorted(r["id"] for r in prepared["train"] if r["split"] == "eval")
    scores = baseline_selection.get("scores") if isinstance(baseline_selection, dict) else None
    selected = (bool(selection_ids) and isinstance(scores, dict) and bool(scores)
                and all(isinstance(k, str) and k and type(v) in (int, float)
                        and math.isfinite(v) and 0 <= v <= 1 for k, v in scores.items())
                and baseline_selection.get("selection_ids_sha256") == digest(canonical(selection_ids).encode())
                and baseline_selection.get("selected") == min(scores, key=lambda n: (-scores[n], n)))
    if family_count < 40 or not safety or not selected:
        decision = "inconclusive"
    elif result["gain"] < 0.1 or result["interval"][0] <= 0 or safety_regression:
        decision = "rejected"
    else:
        # Sidecar labels and checksums alone cannot establish independent families.
        decision = "passed"
    return {"decision": decision, "minimum_gain": 0.1, "minimum_families": 40,
            "safety_groups_declared": bool(safety), "safety_regression": safety_regression,
            "baseline_selected_on_selection": selected, "families_disjoint": True,
            "family_independence_verified": False}


def score(prepared, baseline, candidate, *, source="supplied predictions", metadata=None, baseline_selection=None):
    """Return aggregate-only paired accuracy and family statistics."""
    rows = prepared["test"]
    ids = {r["id"] for r in rows}
    baseline = _predictions(baseline, ids)
    candidate = _predictions(candidate, ids)
    metric = prepared["manifest"]["metric"]
    before, after = evaluate(rows, baseline, metric), evaluate(rows, candidate, metric)
    if prepared["manifest"].get("schema") == "stripe_invoice_read_v1":
        from .portfolio_metrics import parse, valid_stripe_invoice_proposal

        for row_id in ids:
            before[row_id] &= int(valid_stripe_invoice_proposal(parse(baseline[row_id])))
            after[row_id] &= int(valid_stripe_invoice_proposal(parse(candidate[row_id])))
    result = paired(before, after)
    result["interval"], family_count = _grouped_interval(before, after, prepared["test_groups"])
    result.pop("by_id")
    result.pop("warning")
    groups = {}
    for row_id, entry in prepared["test_groups"].items():
        for label in entry["groups"]:
            groups.setdefault(label, []).append(row_id)
    breakdown = []
    for label, members in groups.items():
        n = len(members)
        b, c = sum(before[i] for i in members), sum(after[i] for i in members)
        breakdown.append({
            "group_sha256": digest(label.encode()), "n": n,
            "baseline": b / n, "candidate": c / n, "gain": (c - b) / n,
            "regressions": sum(before[i] > after[i] for i in members),
            "improvements": sum(after[i] > before[i] for i in members),
        })
    breakdown.sort(key=lambda g: g["group_sha256"])
    result.update(
        metric=metric, source=source, groups=breakdown,
        test_sha256=prepared["manifest"]["test_sha256"],
        test_groups_sha256=prepared["manifest"]["test_groups_sha256"],
        train_sha256=prepared["manifest"]["train_sha256"],
        train_groups_sha256=prepared["manifest"]["train_groups_sha256"],
        manifest_sha256=prepared["manifest_sha256"],
        bootstrap={"draws": 1000, "seed": 42, "unit": "family", "families": family_count,
                   "interval": "95% percentile"},
        gate=_gate(prepared, result, family_count, groups, before, after, baseline_selection),
        warnings=[
            "The percentile interval resamples declared families; it is not a guarantee of population performance or independence.",
            "Small groups and single-row tests are descriptive only; group hashes and counts may still disclose sensitive information.",
            "Disjoint IDs, prompts and declared families do not prove semantic independence or prevent prior exposure.",
            "Freeze and retain the manifest hash independently before collecting predictions; file hashes alone do not prove timing.",
            "Baseline selection, prediction provenance and prior model exposure cannot be independently verified.",
            "Family independence is not verified; this gate cannot currently accept a pilot.",
        ],
    )
    if metadata:
        result["generation"] = metadata
    else:
        result["warnings"].append(
            "Supplied prediction provenance and matching generation settings cannot be verified."
        )
    if prepared["manifest"].get("schema") == "stripe_invoice_read_v1":
        from .portfolio_metrics import stripe_diagnostics

        result["stripe_diagnostics"] = stripe_diagnostics(rows, baseline, candidate)
    return result


def score_files(prepared, baseline_path, candidate_path):
    return score(prepared, _json(_read(baseline_path)), _json(_read(candidate_path)))


def score_selected(prepared, selection_predictions, locked_predictions, candidate):
    """Select a prompted baseline on selection data, then score its locked predictions."""
    selection = select_baseline(prepared, selection_predictions)
    if not isinstance(locked_predictions, dict) or set(locked_predictions) != set(selection_predictions):
        raise ValueError("Selection and locked baseline names must match")
    result = score(prepared, locked_predictions[selection["selected"]], candidate,
                   baseline_selection=selection)
    result["baseline_selection"] = selection
    return result


def adapter_config(prepared, folder):
    """Verify exported adapter and training provenance without network access."""
    folder = Path(folder).expanduser().resolve()
    report_bytes = _read(folder / "report.json")
    report = _json(report_bytes)
    if not isinstance(report, dict):
        raise ValueError("Invalid adapter report")
    if (not isinstance(report.get("revision"), str) or not _REVISION.fullmatch(report["revision"])
            or not isinstance(report.get("model"), str) or not _REPO.fullmatch(report["model"])):
        raise ValueError("Adapter report must pin the base model and full revision")
    if report.get("data_sha256") != prepared["training_data_sha256"]:
        raise ValueError("Training dataset differs from adapter report")
    if report.get("metric") != prepared["manifest"]["metric"]:
        raise ValueError("Metric differs from adapter report")
    training = prepared["train"]
    expected_metadata = {
        "data_sha256": prepared["training_data_sha256"],
        "train_groups_sha256": prepared["manifest"]["train_groups_sha256"],
        "eval_ids_sha256": digest(canonical(sorted(r["id"] for r in training if r["split"] == "eval")).encode()),
        "train_rows": sum(r["split"] == "train" for r in training),
        "eval_rows": sum(r["split"] == "eval" for r in training),
        "metric": report["metric"], "revision": report["revision"], "model_repo": report["model"],
    }
    manifest = report.get("manifest")
    if manifest is not None:
        if not isinstance(manifest, dict):
            raise ValueError("Invalid training manifest")
        if report.get("plan_id") is not None and report["plan_id"] != digest(canonical(manifest).encode()):
            raise ValueError("Training plan checksum mismatch")
        if any(key in manifest and manifest[key] != value for key, value in expected_metadata.items()):
            raise ValueError("Training manifest differs from supplied data or adapter")
    if any(key in report and report[key] != expected_metadata[key]
           for key in ("train_groups_sha256", "eval_ids_sha256")):
        raise ValueError("Training metadata differs from supplied data")
    if report.get("backend", "peft") not in ("peft", "trl") or report.get("method", "lora") not in ("lora", "dpo", "qlora"):
        raise ValueError("Unsupported adapter backend or method")
    if report.get("backend") == "trl" and report.get("method") == "qlora":
        raise ValueError("Unsupported adapter backend or method")
    if report.get("template", "task") not in ("task", "chat"):
        raise ValueError("Unsupported training prompt template")
    limit = report.get("limit", 128)
    if type(limit) is not int or not 1 <= limit <= 1024:
        raise ValueError("Invalid generation limit")
    artifacts = report.get("artifacts")
    if not isinstance(artifacts, dict):
        raise ValueError("Adapter report lacks artifact digests")
    for name in ("adapter_config.json", "adapter_model.safetensors"):
        if artifacts.get(name) != digest(_read(folder / name)):
            raise ValueError("Adapter artifact checksum mismatch")
    adapter = _json(_read(folder / "adapter_config.json"))
    if not isinstance(adapter, dict) or adapter.get("base_model_name_or_path") != report["model"]:
        raise ValueError("Adapter base model differs from report")
    if adapter.get("peft_type") != "LORA" or adapter.get("task_type") != "CAUSAL_LM":
        raise ValueError("Only causal language model LoRA adapters are supported")
    if adapter.get("revision") is not None and adapter["revision"] != report["revision"]:
        raise ValueError("Adapter revision differs from report")
    origin = folder / ".export.json"
    if origin.exists():
        export = _json(_read(origin))
        if (not isinstance(export, dict) or set(export) != {"adapter_revision", "report_sha256"}
                or not isinstance(export["adapter_revision"], str)
                or not _REVISION.fullmatch(export["adapter_revision"])
                or export["report_sha256"] != digest(report_bytes)):
            raise ValueError("Adapter export metadata mismatch")
    return report


def _worker():
    """Called only in a credential-free child; no training or network is permitted."""
    import socket

    def blocked(*args, **kwargs):
        raise RuntimeError("Network disabled")

    socket.socket.connect = blocked
    socket.socket.connect_ex = blocked
    socket.create_connection = blocked
    socket.getaddrinfo = blocked
    payload = json.load(sys.stdin)
    # Keep model and library output away from the protocol and from user logs.
    output = sys.stdout
    with open(os.devnull, "w") as null:
        sys.stdout = sys.stderr = null
        import torch
        from peft import PeftModel
        from model_training.backends.workers import peft_worker, trl_worker

        config = payload["config"]
        torch.manual_seed(42)
        model, tokenizer = peft_worker.base_model(config)
        generation_config = model.generation_config.to_dict()
        generator = trl_worker.generate if config.get("backend") == "trl" else peft_worker.generate
        rows = payload["rows"]
        before = {r["id"]: generator(model, tokenizer, r["prompt"], config["limit"]) for r in rows}
        if model.generation_config.to_dict() != generation_config:
            raise RuntimeError("Base generation settings changed")
        model = PeftModel.from_pretrained(model, payload["adapter"], local_files_only=True, is_trainable=False)
        if model.generation_config.to_dict() != generation_config:
            raise RuntimeError("Adapter generation settings differ")
        after = {r["id"]: generator(model, tokenizer, r["prompt"], config["limit"]) for r in rows}
        if model.generation_config.to_dict() != generation_config:
            raise RuntimeError("Adapter generation settings changed")
        json.dump({"baseline": before, "candidate": after}, output)


def infer(prepared, folder, *, python=None):
    """Predict in an offline child; return private in-memory predictions and provenance."""
    report = adapter_config(prepared, folder)
    config = {k: report[k] for k in ("model", "revision", "method", "backend", "template", "limit") if k in report}
    config.setdefault("method", "lora")
    config.setdefault("backend", "peft")
    config.setdefault("template", "task")
    config.setdefault("limit", 128)
    payload = {"config": config, "adapter": str(Path(folder).expanduser().resolve()),
               "rows": [{"id": r["id"], "prompt": r["prompt"]} for r in prepared["test"]]}
    env = {k: os.environ[k] for k in (
        "PATH", "HOME", "HF_HOME", "HF_HUB_CACHE", "TRANSFORMERS_CACHE", "XDG_CACHE_HOME",
        "CUDA_VISIBLE_DEVICES", "TMPDIR", "SYSTEMROOT",
    ) if k in os.environ}
    env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
               PYTHONPATH=str(Path(__file__).resolve().parents[2]))
    try:
        with tempfile.TemporaryDirectory() as workdir:
            proc = subprocess.run(
                [str(Path(python).expanduser().resolve() if python else sys.executable),
                 "-c", "from model_training.eval.portfolio import _worker; _worker()"],
                input=json.dumps(payload), text=True, capture_output=True, env=env,
                cwd=workdir, check=False,
            )
    except OSError:
        raise ValueError("Unable to start the local inference worker") from None
    if proc.returncode:
        raise ValueError("Offline inference failed; verify local dependencies, cached pinned weights and hardware") from None
    try:
        predictions = _json(proc.stdout.encode())
        if not isinstance(predictions, dict) or set(predictions) != {"baseline", "candidate"}:
            raise ValueError()
        ids = {row["id"] for row in prepared["test"]}
        _predictions(predictions["baseline"], ids)
        _predictions(predictions["candidate"], ids)
        return predictions, {
            **config, "do_sample": False, "seed": 42,
            "adapter_config_sha256": report["artifacts"]["adapter_config.json"],
            "adapter_weights_sha256": report["artifacts"]["adapter_model.safetensors"],
        }
    except (ValueError, KeyError, TypeError):
        raise ValueError("Offline inference returned invalid predictions") from None


def generate(prepared, folder, *, python=None):
    """Predict offline, returning aggregate scores without writing predictions."""
    predictions, metadata = infer(prepared, folder, python=python)
    return score(prepared, predictions["baseline"], predictions["candidate"],
                 source="offline local inference", metadata=metadata)
