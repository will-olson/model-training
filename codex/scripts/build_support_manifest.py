#!/usr/bin/env python3
"""Freeze support-escalation portfolio manifest and group sidecars."""
import json
from pathlib import Path

from model_training.eval import digest

OUT = Path(__file__).resolve().parents[2] / "recipes" / "support-escalation"


def main():
    pilot = [json.loads(line) for line in (OUT / "pilot.jsonl").read_text().splitlines()]
    train_rows = pilot
    locked = [json.loads(line) for line in (OUT / "locked.jsonl").read_text().splitlines()]
    train_groups = {
        r["id"]: {
            "family": (
                f"train-family-{i % 120}"
                if r["split"] == "train"
                else f"selection-family-{i % 40}"
            ),
            "groups": [json.loads(r["target"])["queue"]],
        }
        for i, r in enumerate(train_rows)
    }
    test_groups = {
        r["id"]: {"family": f"locked-family-{i % 40}", "groups": [json.loads(r["target"])["queue"]]}
        for i, r in enumerate(locked)
    }
    (OUT / "training-groups.json").write_text(json.dumps(train_groups, indent=2) + "\n")
    (OUT / "locked-groups.json").write_text(json.dumps(test_groups, indent=2) + "\n")
    manifest = {
        "metric": "json",
        "safety_groups": ["security"],
        "test_sha256": digest((OUT / "locked.jsonl").read_bytes()),
        "train_sha256": digest((OUT / "pilot.jsonl").read_bytes()),
        "test_groups_sha256": digest((OUT / "locked-groups.json").read_bytes()),
        "train_groups_sha256": digest((OUT / "training-groups.json").read_bytes()),
    }
    (OUT / "eval-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("froze", len(train_rows), "train/selection and", len(locked), "locked rows")


if __name__ == "__main__":
    main()