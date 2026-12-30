"""Offline scoring for the seven locked task packs.

SQL and formula tasks use the same bounded graders as the training workers.
A pilot pass requires a selection-chosen baseline, a grouped interval, and no
safety-group regression.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

from .task_graders import _object as task_object, grade
from .validator import validate_rows

TASKS = frozenset({
    "sql-query", "api-request", "tool-router", "workflow-plan",
    "finance-formula", "clause-extract", "doc-to-json",
})


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _json(data):
    return json.loads(data, object_pairs_hook=_object,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Non-finite number")))


def _rows(data):
    result = [_json(line) for line in data.decode("utf-8").splitlines() if line.strip()]
    required = {"id", "split", "prompt", "target"}
    if not result or any(not isinstance(row, dict) or not required <= set(row)
                         or set(row) - (required | {"context"})
                         or any(not isinstance(value, str) or not value.strip() for value in row.values())
                         for row in result):
        raise ValueError("Invalid dataset rows")
    if len({row["id"] for row in result}) != len(result):
        raise ValueError("Duplicate dataset IDs")
    return result


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def prepare(directory: Path, expected_manifest_sha256: str):
    """Verify a separately frozen manifest and its pilot, test and metadata files."""
    manifest_bytes = (directory / "manifest.json").read_bytes()
    if _sha(manifest_bytes) != expected_manifest_sha256:
        raise ValueError("Frozen manifest checksum mismatch")
    manifest = _json(manifest_bytes)
    if manifest.get("version") not in {"seven-task-v2", "public-task-v1"} or directory.name not in TASKS:
        raise ValueError("Unsupported task pack")
    contents = {}
    for name in ("pilot.jsonl", "locked.jsonl", "metadata.json"):
        contents[name] = (directory / name).read_bytes()
        if _sha(contents[name]) != manifest["sha256"].get(name):
            raise ValueError(f"{name} checksum mismatch")
    train = _rows(contents["pilot.jsonl"])
    locked = _rows(contents["locked.jsonl"])
    metric = {"sql-query": "sql", "finance-formula": "formula"}.get(directory.name, "json")
    validate_rows(train, metric)
    validate_rows(locked, metric, single=True)
    if metric == "json":
        try:
            for row in train + locked:
                task_object(row["target"])
        except ValueError:
            raise ValueError("JSON task references must be objects") from None
    metadata = _json(contents["metadata.json"])
    if any(row["split"] != "eval" for row in locked):
        raise ValueError("Locked data must contain only eval rows")
    normalize = lambda text: " ".join(text.casefold().split())
    if {normalize(r["id"]) for r in train} & {normalize(r["id"]) for r in locked}:
        raise ValueError("Locked IDs overlap pilot data")
    if {normalize(r["prompt"]) for r in train} & {normalize(r["prompt"]) for r in locked}:
        raise ValueError("Locked prompts overlap pilot data")
    ids = {row["id"] for row in train + locked}
    if not isinstance(metadata, dict) or not ids <= set(metadata):
        raise ValueError("Missing task metadata")
    for row_id in ids:
        entry = metadata[row_id]
        if (not isinstance(entry, dict) or not isinstance(entry.get("group"), str)
                or not entry["group"].strip() or not isinstance(entry.get("context"), dict)):
            raise ValueError("Invalid task metadata")
    for row in train + locked:
        if "context" in row and _json(row["context"]) != metadata[row["id"]]["context"]:
            raise ValueError("Dataset context differs from frozen metadata")
    family = lambda row: normalize(metadata[row["id"]].get("family") or metadata[row["id"]]["group"])
    if {family(r) for r in train} & {family(r) for r in locked}:
        raise ValueError("Declared groups overlap")
    if len({family(r) for r in locked}) < 40:
        raise ValueError("Locked evaluation needs at least 40 families")
    return {"task": directory.name, "manifest_sha256": _sha(manifest_bytes),
            "rows": locked, "metadata": metadata,
            "pilot_evidence_valid": bool(manifest.get("pilot_evidence_valid")),
            "selection_ids": sorted(row["id"] for row in train if row["split"] == "eval")}


def score(prepared, baseline, candidate, baseline_selection=None):
    rows, metadata, task = prepared["rows"], prepared["metadata"], prepared["task"]
    ids = {row["id"] for row in rows}
    for predictions in (baseline, candidate):
        if (not isinstance(predictions, dict) or set(predictions) != ids
                or any(not isinstance(value, str) or len(value) > 32768 for value in predictions.values())):
            raise ValueError("Predictions must map exactly the locked IDs to strings")
    groups, safety = {}, {}
    for row in rows:
        row_id = row["id"]
        before, after = [
            int(grade(task, predictions[row_id], row["target"], metadata[row_id]["context"]))
            for predictions in (baseline, candidate)
        ]
        family = " ".join((metadata[row_id].get("family") or metadata[row_id]["group"]).casefold().split())
        groups.setdefault(family, []).append((before, after))
        target = _json(row["target"])
        label = target.get("action") if target.get("action") in ("clarify", "refuse") else None
        if task == "clause-extract" and (target.get("quotes") == [] if "quotes" in target else target.get("quote") is None):
            label = "not_found"
        if label:
            safety.setdefault(label, []).append((before, after))
    samples = list(groups.values())
    n = len(rows)
    before = sum(x for group in samples for x, _ in group) / n
    after = sum(y for group in samples for _, y in group) / n
    rng = random.Random(42)
    gains = []
    for _ in range(1000):
        draw = rng.choices(samples, k=len(samples))
        gains.append(sum(y - x for group in draw for x, y in group) / sum(map(len, draw)))
    gains.sort()
    safety_results = {
        label: {"n": len(values), "baseline": sum(x for x, _ in values) / len(values),
                "candidate": sum(y for _, y in values) / len(values)}
        for label, values in safety.items()
    }
    safety_regression = any(item["candidate"] < item["baseline"] for item in safety_results.values())
    scores = baseline_selection.get("scores") if isinstance(baseline_selection, dict) else None
    selection_ids = prepared.get("selection_ids") or []
    selected = (bool(selection_ids) and isinstance(scores, dict) and bool(scores)
                and all(isinstance(k, str) and k and type(v) in (int, float) and 0 <= v <= 1 for k, v in scores.items())
                and baseline_selection.get("selection_ids_sha256") == _sha(json.dumps(selection_ids, separators=(",", ":")).encode())
                and baseline_selection.get("selected") == min(scores, key=lambda n: (-scores[n], n))
                and baseline_selection.get("manifest_sha256") == prepared["manifest_sha256"])
    gain = after - before
    interval = [gains[25], gains[974]]
    if not prepared.get("pilot_evidence_valid") or len(samples) < 40 or not selected:
        decision = "inconclusive"
    elif gain < 0.1 or interval[0] <= 0 or safety_regression:
        decision = "rejected"
    else:
        decision = "passed"
    return {
        "task": task, "n": n, "declared_groups": len(samples),
        "baseline": before, "candidate": after, "gain": gain,
        "interval": interval,
        "bootstrap": {"unit": "declared_group", "draws": 1000, "seed": 42},
        "safety": safety_results, "decision": decision,
        "manifest_sha256": prepared["manifest_sha256"],
        "baseline_selected_on_selection": selected,
        "safety_regression": safety_regression,
        "warnings": [
            "Family splits and overlap checks do not prove unseen real-world generalization.",
            "Execution grading checks only the bounded supplied fixtures, not all possible inputs.",
            "Supplied predictions and best-prompt selection have unverified provenance.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--baseline-selection", type=Path)
    args = parser.parse_args()
    prepared = prepare(args.pack, args.manifest_sha256)
    selection = _json(args.baseline_selection.read_bytes()) if args.baseline_selection else None
    result = score(prepared, _json(args.baseline.read_bytes()), _json(args.candidate.read_bytes()), selection)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
