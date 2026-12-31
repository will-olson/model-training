"""Measure repeated synthetic support ticket texts on a train/selection file.

This uses the known format of the bundled support pack. It does not access a
locked set and does not establish generalization or model performance.
"""
import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

PREFIX = re.compile(r"^Ticket family [^\n:]+: (.+)$")


def audit(rows):
    groups = {"train": [], "eval": []}
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Expected a JSON object for each row")
        if row.get("split") not in groups:
            raise ValueError("Expected only train and eval rows")
        if not isinstance(row.get("id"), str) or row["id"] in seen:
            raise ValueError("Missing or duplicate row ID")
        seen.add(row["id"])
        prompt = row.get("prompt")
        if not isinstance(prompt, str):
            raise ValueError("Invalid prompt")
        match = PREFIX.fullmatch(prompt.split("\n")[-1])
        if not match:
            raise ValueError("Unexpected ticket format; no result produced")
        try:
            parsed_target = json.loads(row["target"])
            if not isinstance(parsed_target, dict):
                raise ValueError("Support target must be a JSON object")
            target = json.dumps(parsed_target, sort_keys=True, separators=(",", ":"))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("Invalid JSON target") from exc
        ticket = " ".join(match.group(1).casefold().split())
        groups[row["split"]].append((ticket, target))
    if not groups["train"] or not groups["eval"]:
        raise ValueError("Both train and eval splits are required")
    index = defaultdict(set)
    for ticket, target in groups["train"]:
        index[ticket].add(target)
    return {"train_rows": len(groups["train"]), "selection_rows": len(groups["eval"]),
            "train_unique_ticket_texts": len(index),
            "selection_unique_ticket_texts": len({ticket for ticket, _ in groups["eval"]}),
            "selection_text_overlap": sum(ticket in index for ticket, _ in groups["eval"]),
            "selection_text_and_target_overlap": sum(target in index[ticket] for ticket, target in groups["eval"]),
            "train_texts_with_multiple_targets": sum(len(targets) > 1 for targets in index.values())}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="Train/selection JSONL in bundled support format")
    args = parser.parse_args(argv)
    try:
        data = args.dataset.read_bytes()
        rows = [json.loads(line) for line in data.splitlines() if line.strip()]
        report = audit(rows)
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(2, f"Support selection audit failed: {exc}\n")
    report["source_sha256"] = hashlib.sha256(data).hexdigest()
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
