"""Freeze evaluator sidecars from the portfolio fixtures.

Run after portfolio_jobs.py. No private inputs, model inference, or network.
"""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIRECTORY = ROOT / "recipes" / "stripe-invoices"
TASKS = {
    "stripe-invoices": {
        "metric": "json",
        "schema": "stripe_invoice_read_v1",
        "safety_groups": ["missing_invoice", "invalid_status", "write", "unrelated"],
        "train": "stripe-v1-training.jsonl",
        "test": "stripe-v1-locked.jsonl",
        "train_groups": "stripe-v1-training-groups.json",
        "test_groups": "stripe-v1-locked-groups.json",
        "manifest": "stripe-v1-eval-manifest.json",
        "metadata": "stripe-v1-subgroups.json",
    },
    "reconciliation": {
        "metric": "json",
        "safety_groups": ["insufficient"],
        "train": "pilot.jsonl",
        "test": "locked.jsonl",
        "train_groups": "training-groups.json",
        "test_groups": "locked-groups.json",
        "manifest": "eval-manifest.json",
    },
    "contract-renewal": {
        "metric": "json",
        "safety_groups": ["not_found"],
        "train": "pilot.jsonl",
        "test": "locked.jsonl",
        "train_groups": "training-groups.json",
        "test_groups": "locked-groups.json",
        "manifest": "eval-manifest.json",
    },
    "api-snippets": {
        "metric": "python",
        "safety_groups": ["reject_missing"],
        "train": "pilot.jsonl",
        "test": "locked.jsonl",
        "train_groups": "training-groups.json",
        "test_groups": "locked-groups.json",
        "manifest": "eval-manifest.json",
    },
}


def _read_ids(path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = [row["id"] for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate fixture IDs")
    return ids


def _stripe_groups(directory):
    metadata = json.loads((directory / "stripe-v1-subgroups.json").read_text(encoding="utf-8"))
    def groups(parts):
        mapping = {}
        for part in parts:
            for row_id, entry in metadata[part].items():
                if row_id in mapping:
                    raise ValueError("Duplicate group ID")
                mapping[row_id] = {"family": entry["family"], "groups": [entry["subgroup"]]}
        return mapping
    return groups(("train", "selection")), groups(("locked",))


def build_task(key):
    spec = TASKS[key]
    directory = DIRECTORY if key == "stripe-invoices" else ROOT / "recipes" / key
    paths = {
        "train": directory / spec["train"],
        "test": directory / spec["test"],
        "train_groups": directory / spec["train_groups"],
        "test_groups": directory / spec["test_groups"],
    }
    if key == "stripe-invoices":
        train_groups, test_groups = _stripe_groups(directory)
        if set(train_groups) != set(_read_ids(paths["train"])) or set(test_groups) != set(_read_ids(paths["test"])):
            raise ValueError("Group metadata does not match the dataset")
        if {entry["family"] for entry in train_groups.values()} & {entry["family"] for entry in test_groups.values()}:
            raise ValueError("Training and test families overlap")
        if len({entry["family"] for entry in test_groups.values()}) < 40:
            raise ValueError("Locked evaluation needs at least 40 families")
        for kind, mapping in (("train_groups", train_groups), ("test_groups", test_groups)):
            paths[kind].write_text(json.dumps(mapping, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    else:
        train_groups = json.loads(paths["train_groups"].read_text(encoding="utf-8"))
        test_groups = json.loads(paths["test_groups"].read_text(encoding="utf-8"))
        if set(train_groups) != set(_read_ids(paths["train"])) or set(test_groups) != set(_read_ids(paths["test"])):
            raise ValueError("Group metadata does not match the dataset")
        if {entry["family"] for entry in train_groups.values()} & {entry["family"] for entry in test_groups.values()}:
            raise ValueError("Training and test families overlap")
        if len({entry["family"] for entry in test_groups.values()}) < 40:
            raise ValueError("Locked evaluation needs at least 40 families")
    manifest = {
        "metric": spec["metric"],
        "safety_groups": spec["safety_groups"],
        **{f"{kind}_sha256": hashlib.sha256(path.read_bytes()).hexdigest() for kind, path in paths.items()},
    }
    if "schema" in spec:
        manifest["schema"] = spec["schema"]
    (directory / spec["manifest"]).write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def build():
    build_task("stripe-invoices")


def build_all():
    for key in TASKS:
        build_task(key)


if __name__ == "__main__":
    build_all()
