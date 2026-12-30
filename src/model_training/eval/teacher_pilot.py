"""Prepare paired tool-router pilot datasets from offline teacher answers.

See ``python -m model_training.eval.teacher_pilot --help`` and
``codex/artifacts/offline-teacher-import.md``. No model or service is called.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from .task_graders import grade
from .teacher_import import _answer, _canonical, _json, _key, _rows, _sha, _text
from .validator import validate_rows

_HASH = re.compile(r"[0-9a-f]{64}")


def _jsonl(rows):
    return "".join(_canonical(row) + "\n" for row in rows).encode("utf-8")


def prepare(pack: Path, manifest_sha256: str, answers: bytes, teacher_metadata: bytes):
    """Return two matched JSONL datasets and a provenance report, all as bytes.

    The independently supplied manifest digest anchors a single in-memory
    snapshot of the pack. Teacher answers must cover exactly the training IDs.
    Invalid answers fall back to their original labels, never removing rows.
    """
    pack = Path(pack)
    if pack.name != "tool-router" or not isinstance(manifest_sha256, str) or not _HASH.fullmatch(manifest_sha256):
        raise ValueError("A tool-router pack and frozen manifest SHA-256 are required")
    manifest_bytes = (pack / "manifest.json").read_bytes()
    if _sha(manifest_bytes) != manifest_sha256:
        raise ValueError("Frozen manifest checksum mismatch")
    manifest = _json(manifest_bytes)
    if not isinstance(manifest, dict) or manifest.get("version") != "seven-task-synthetic-v1":
        raise ValueError("Unsupported pack manifest")
    hashes = manifest.get("sha256")
    if not isinstance(hashes, dict):
        raise ValueError("Missing frozen input hashes")
    contents = {}
    for name in ("pilot.jsonl", "locked.jsonl", "metadata.json"):
        contents[name] = (pack / name).read_bytes()
        if hashes.get(name) != _sha(contents[name]):
            raise ValueError(f"{name} checksum mismatch")

    pilot = _rows(contents["pilot.jsonl"], "pilot")
    locked = _rows(contents["locked.jsonl"], "locked")
    validate_rows(pilot, "json")
    validate_rows(locked, "json", single=True)
    if any(row["split"] != "eval" for row in locked):
        raise ValueError("Locked rows must use eval split")
    counts = manifest.get("counts")
    if (not isinstance(counts, dict)
            or sum(row["split"] == "train" for row in pilot) != counts.get("train")
            or sum(row["split"] == "eval" for row in pilot) != counts.get("selection")
            or len(locked) != counts.get("locked")):
        raise ValueError("Pack row counts differ from frozen manifest")
    metadata = _json(contents["metadata.json"])
    if not isinstance(metadata, dict):
        raise ValueError("Invalid metadata")
    ids, prompts, groups = set(), set(), {}
    partitions = [(row, row["split"]) for row in pilot] + [(row, "locked") for row in locked]
    for row, partition in partitions:
        row_id, prompt = _key(row["id"]), _key(row["prompt"])
        if row_id in ids or prompt in prompts:
            raise ValueError("Duplicate ID or prompt across splits")
        ids.add(row_id)
        prompts.add(prompt)
        entry = metadata.get(row["id"])
        if (not isinstance(entry, dict) or not _text(entry.get("group"))
                or not isinstance(entry.get("context"), dict)):
            raise ValueError("Missing or invalid row metadata")
        group = _key(entry["group"])
        if group in groups and groups[group] != partition:
            raise ValueError("Declared group overlaps splits")
        groups[group] = partition
        try:
            _answer(row["target"])
        except ValueError:
            raise ValueError("Invalid frozen reference") from None
        if not grade("tool-router", row["target"], row["target"], entry["context"]):
            raise ValueError("Reference rejected by task grader")

    teacher = _json(teacher_metadata)
    if (not isinstance(teacher, dict) or set(teacher) != {"model", "revision", "source", "answers_sha256"}
            or not all(_text(teacher[name]) for name in ("model", "revision", "source"))
            or teacher["answers_sha256"] != _sha(answers)):
        raise ValueError("Invalid teacher provenance or answer checksum")
    training = {row["id"]: row for row in pilot if row["split"] == "train"}
    seen, submissions = set(), {}
    for item in _rows(answers, "teacher answers"):
        if not isinstance(item, dict) or set(item) != {"id", "prompt_sha256", "answer"} or not _text(item["id"]):
            raise ValueError("Invalid teacher answer fields")
        key = _key(item["id"])
        if key in seen:
            raise ValueError("Duplicate teacher ID")
        seen.add(key)
        if item["id"] not in training:
            raise ValueError("Teacher ID is not an exact training ID")
        row = training[item["id"]]
        if item["prompt_sha256"] != _sha(row["prompt"].encode("utf-8")):
            raise ValueError("Teacher prompt checksum mismatch")
        submissions[item["id"]] = item["answer"]
    if set(submissions) != set(training):
        raise ValueError("Teacher answers must cover every training ID")

    result, labels = [], []
    for row in pilot:
        candidate = dict(row)
        if row["split"] == "train":
            answer = submissions[row["id"]]
            try:
                # JSON equality is deliberately at least as strict as the task grader.
                valid = (_answer(answer) == _answer(row["target"])
                         and grade("tool-router", answer, row["target"], metadata[row["id"]]["context"]))
            except ValueError:
                valid = False
            if valid:
                candidate["target"] = answer
            labels.append({
                "id": row["id"], "source": "teacher" if valid else "original_fallback",
                "text_changed": valid and answer != row["target"],
            })
        result.append(candidate)
    validate_rows(result, "json")
    baseline_bytes, teacher_bytes = _jsonl(pilot), _jsonl(result)
    report = {
        "task": "tool-router", "manifest_sha256": manifest_sha256,
        "pack_sha256": {name: _sha(data) for name, data in contents.items()},
        "teacher": teacher, "teacher_metadata_sha256": _sha(teacher_metadata),
        "evaluator": "strict-json-object-reference-equality-and-task-grader-v1",
        "datasets_sha256": {"baseline.jsonl": _sha(baseline_bytes), "teacher.jsonl": _sha(teacher_bytes)},
        "training_rows": len(training), "selection_rows": sum(row["split"] == "eval" for row in pilot),
        "accepted": sum(label["source"] == "teacher" for label in labels),
        "fallback": sum(label["source"] == "original_fallback" for label in labels),
        "text_changed": sum(label["text_changed"] for label in labels),
        "labels": labels,
        "limitations": [
            "Frozen targets and teacher provenance are trusted assertions; hashes do not independently verify them.",
            "Organization groups are disjoint, but all splits reuse templates and are not semantically independent.",
            "These fixtures are wiring checks and cannot establish generalization or pilot evidence.",
            "Label comparison is descriptive and is not model performance or evidence of improvement.",
            "Strict reference equality can reject valid alternative answers.",
        ],
    }
    return baseline_bytes, teacher_bytes, (_canonical(report) + "\n").encode("utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=("Writes baseline.jsonl, teacher.jsonl and provenance.json into a NEW output directory. "
                "See codex/artifacts/offline-teacher-import.md for formats and safety limitations."),
    )
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True, help="Independently frozen pack manifest SHA-256")
    parser.add_argument("--answers", type=Path, required=True)
    parser.add_argument("--teacher-metadata", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        output = args.output_dir.resolve()
        pack = args.pack.resolve()
        if output == pack or pack in output.parents:
            raise ValueError("Output must be outside the pack")
        result = prepare(pack, args.manifest_sha256, args.answers.read_bytes(), args.teacher_metadata.read_bytes())
        output.mkdir(mode=0o700)
        for name, data in zip(("baseline.jsonl", "teacher.jsonl", "provenance.json"), result):
            with (output / name).open("xb") as file:
                file.write(data)
    except (OSError, ValueError, RecursionError):
        print("Import failed: check inputs, frozen hashes, split isolation and output directory.", file=sys.stderr)
        return 1
    print("Prepared matched datasets and provenance; label differences are not model performance.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
