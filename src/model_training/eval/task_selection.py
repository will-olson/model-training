"""Select among predeclared baseline predictions on the pilot selection split."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .task_graders import grade
from .task_locked import _json, _rows, _sha, prepare


def select(directory: Path, expected_manifest_sha256: str, candidates):
    """Rank selection predictions only; never read locked predictions."""
    pack = prepare(directory, expected_manifest_sha256)
    rows = [row for row in _rows((directory / "pilot.jsonl").read_bytes()) if row["split"] == "eval"]
    ids = {row["id"] for row in rows}
    if not isinstance(candidates, dict) or len(candidates) < 2:
        raise ValueError("Provide at least two named baseline prediction sets")
    scores, hashes = {}, {}
    for name, predictions in candidates.items():
        if (not isinstance(name, str) or not name.strip() or not isinstance(predictions, dict)
                or set(predictions) != ids
                or any(not isinstance(value, str) or len(value) > 32768 for value in predictions.values())):
            raise ValueError("Every baseline must contain exactly the selection IDs")
        flags = [grade(pack["task"], predictions[row["id"]], row["target"],
                       pack["metadata"][row["id"]]["context"]) for row in rows]
        scores[name] = sum(flags) / len(flags)
        hashes[name] = _sha(json.dumps(predictions, sort_keys=True, ensure_ascii=False).encode())
    return {
        "task": pack["task"], "n": len(rows),
        "selection_ids_sha256": _sha(json.dumps(sorted(ids), separators=(",", ":")).encode()),
        "manifest_sha256": pack["manifest_sha256"], "scores": scores,
        "prediction_sha256": hashes, "selected": min(scores, key=lambda name: (-scores[name], name)),
        "warnings": ["Best only among supplied candidates; model, prompt, and prediction provenance are unverified.",
                     "Selection score is not a locked test and is not evidence of improvement."],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--predictions", type=Path, required=True,
                        help="JSON object mapping candidate names to selection ID-to-string objects")
    args = parser.parse_args()
    print(json.dumps(select(args.pack, args.manifest_sha256, _json(args.predictions.read_bytes())), indent=2))


if __name__ == "__main__":
    main()
