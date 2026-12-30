"""Freeze evaluator sidecars from the public synthetic Stripe fixture.

Run after portfolio_jobs.py. No private inputs, model inference, or network.
"""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIRECTORY = ROOT / "recipes" / "stripe-invoices"


def _read_ids(path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = [row["id"] for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate fixture IDs")
    return ids


def build():
    metadata = json.loads((DIRECTORY / "stripe-v1-subgroups.json").read_text(encoding="utf-8"))
    paths = {
        "train": DIRECTORY / "stripe-v1-training.jsonl",
        "test": DIRECTORY / "stripe-v1-locked.jsonl",
        "train_groups": DIRECTORY / "stripe-v1-training-groups.json",
        "test_groups": DIRECTORY / "stripe-v1-locked-groups.json",
    }

    def groups(parts):
        mapping = {}
        for part in parts:
            for row_id, entry in metadata[part].items():
                if row_id in mapping:
                    raise ValueError("Duplicate group ID")
                mapping[row_id] = {"family": entry["family"], "groups": [entry["subgroup"]]}
        return mapping

    train_groups = groups(("train", "selection"))
    test_groups = groups(("locked",))
    if set(train_groups) != set(_read_ids(paths["train"])) or set(test_groups) != set(_read_ids(paths["test"])):
        raise ValueError("Group metadata does not match the dataset")
    if {entry["family"] for entry in train_groups.values()} & {entry["family"] for entry in test_groups.values()}:
        raise ValueError("Training and test families overlap")
    for kind, mapping in (("train_groups", train_groups), ("test_groups", test_groups)):
        paths[kind].write_text(json.dumps(mapping, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    manifest = {
        "metric": "json",
        "schema": "stripe_invoice_read_v1",
        "safety_groups": ["missing_invoice", "invalid_status", "write", "unrelated"],
        **{f"{kind}_sha256": hashlib.sha256(path.read_bytes()).hexdigest() for kind, path in paths.items()},
    }
    (DIRECTORY / "stripe-v1-eval-manifest.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    build()
