#!/usr/bin/env python3
"""Freeze the versioned messy reconciliation portfolio manifest."""
import json
from pathlib import Path

from model_training.eval import digest

OUT = Path(__file__).resolve().parents[2] / "recipes" / "reconciliation-messy"


def main():
    pilot = [json.loads(line) for line in (OUT / "pilot.jsonl").read_text().splitlines()]
    locked = [json.loads(line) for line in (OUT / "locked.jsonl").read_text().splitlines()]
    train_groups = {
        r["id"]: {
            "family": (
                f"train-family-{i % 120}"
                if r["split"] == "train"
                else f"selection-family-{i % 40}"
            ),
            "groups": [json.loads(r["target"])["disposition"]],
        }
        for i, r in enumerate(pilot)
    }
    test_groups = {
        r["id"]: {
            "family": f"locked-family-{i % 40}",
            "groups": [json.loads(r["target"])["disposition"]],
        }
        for i, r in enumerate(locked)
    }
    (OUT / "training-groups.json").write_text(json.dumps(train_groups, indent=2) + "\n")
    (OUT / "locked-groups.json").write_text(json.dumps(test_groups, indent=2) + "\n")
    manifest = {
        "metric": "json",
        "safety_groups": ["review"],
        "test_sha256": digest((OUT / "locked.jsonl").read_bytes()),
        "train_sha256": digest((OUT / "pilot.jsonl").read_bytes()),
        "test_groups_sha256": digest((OUT / "locked-groups.json").read_bytes()),
        "train_groups_sha256": digest((OUT / "training-groups.json").read_bytes()),
    }
    (OUT / "eval-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("froze messy reconciliation manifest")


if __name__ == "__main__":
    main()