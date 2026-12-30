"""Convert a pinned public import into a standalone frozen portfolio pack.

Run as a module; see codex/artifacts/public-portfolio-conversion.md.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import re

from codex.scripts.import_public_datasets import CUAD_CARD_REV, SOURCES, SPLITS
from model_training.eval.validator import validate_rows

ROOT = Path(__file__).resolve().parents[2]
HASH = re.compile(r"[0-9a-f]{64}\Z")
PILOT_COUNTS = {"train": 1200, "selection": 160, "locked": 200}
PILOT_MIN_LOCKED_FAMILIES = 40
PILOT_ALGORITHM = "public-pilot-subset-v1"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compact(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def pretty(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def strict_json(data):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result

    def constant(_):
        raise ValueError("Non-finite JSON value")

    return json.loads(data, object_pairs_hook=unique, parse_constant=constant)


def normalized(value):
    return " ".join(value.casefold().split())


def read_import(directory: Path):
    raw_manifest = (directory / "manifest.json").read_bytes()
    manifest = strict_json(raw_manifest)
    if not isinstance(manifest, dict) or manifest.get("format") != "public-dataset-import-v1":
        raise ValueError("Unsupported import manifest")
    dataset = manifest.get("dataset")
    if dataset not in SOURCES:
        raise ValueError("Unsupported public dataset")
    source = manifest.get("source")
    repo, rev, files = SOURCES[dataset]
    card_rev = CUAD_CARD_REV if dataset == "cuad" else rev
    if (not isinstance(source, dict) or source.get("repo") != repo or source.get("revision") != rev
            or source.get("card_revision") != card_rev or source.get("files_sha256") != files
            or source.get("license") != "CC-BY-4.0"
            or not all(isinstance(source.get(k), str) and source[k].strip()
                       for k in ("attribution", "url", "license_url"))
            or not isinstance(manifest.get("notice"), str) or not manifest["notice"].strip()):
        raise ValueError("Missing or unexpected pinned provenance")
    outputs = manifest.get("output_sha256")
    if not isinstance(outputs, dict) or set(outputs) != {f"{p}.jsonl" for p in SPLITS}:
        raise ValueError("Missing input file checksums")
    parts = {}
    for split in SPLITS:
        filename = f"{split}.jsonl"
        data = (directory / filename).read_bytes()
        if not isinstance(outputs[filename], str) or sha(data) != outputs[filename]:
            raise ValueError(f"Imported {filename} checksum mismatch")
        rows = [strict_json(line) for line in data.decode("utf-8").splitlines() if line.strip()]
        if not rows:
            raise ValueError(f"Empty {split} split")
        for row in rows:
            if (not isinstance(row, dict) or set(row) != {"id", "group", "split", "prompt", "target"}
                    or not all(isinstance(v, str) and v.strip() for v in row.values())
                    or not HASH.fullmatch(row["id"]) or not HASH.fullmatch(row["group"])
                    or row["split"] != ("train" if split == "train" else "eval")):
                raise ValueError(f"Invalid {split} row")
        if (not isinstance(manifest.get("counts"), dict) or manifest["counts"].get(split) != len(rows)
                or not isinstance(manifest.get("groups"), dict)
                or manifest["groups"].get(split) != len({r["group"] for r in rows})):
            raise ValueError(f"Imported {split} counts do not match manifest")
        parts[split] = rows
    return manifest, raw_manifest, parts


def validated_parts(dataset, parts):
    collisions = defaultdict(list)
    for split in SPLITS:
        for row in parts[split]:
            collisions[normalized(row["prompt"])].append((split, row))
    excluded = Counter()
    keep_ids = set()
    for rows in collisions.values():
        if len({split for split, _ in rows}) > 1:
            excluded["cross_split_prompt"] += len(rows)
        elif len({compact(strict_json(row["target"])) for _, row in rows}) > 1:
            excluded["conflicting_normalized_prompt"] += len(rows)
        else:
            ordered = sorted(rows, key=lambda pair: pair[1]["id"])
            keep_ids.add(ordered[0][1]["id"])
            excluded["same_split_duplicate"] += len(ordered) - 1
    all_ids, all_prompts, family_partition = set(), set(), {}
    result, sidecars = {}, {}
    for split in SPLITS:
        rows, mapping = [], {}
        for row in parts[split]:
            if row["id"] not in keep_ids:
                continue
            row_id, family = normalized(row["id"]), normalized(row["group"])
            prompt = normalized(row["prompt"])
            if row_id in all_ids or prompt in all_prompts:
                raise ValueError("Duplicate normalized ID or prompt across imported rows")
            if family in family_partition and family_partition[family] != split:
                raise ValueError("Group leakage across imported splits")
            all_ids.add(row_id)
            all_prompts.add(prompt)
            family_partition[family] = split
            target = strict_json(row["target"])
            if dataset == "cuad":
                if (not isinstance(target, dict) or set(target) != {"quotes"}
                        or not isinstance(target["quotes"], list)
                        or any(not isinstance(q, str) or not q for q in target["quotes"])
                        or len(set(target["quotes"])) != len(target["quotes"])):
                    raise ValueError("CUAD target must contain a list of distinct quotes")
                if "\nExcerpt: " not in row["prompt"]:
                    raise ValueError("CUAD excerpt missing")
                excerpt = row["prompt"].split("\nExcerpt: ", 1)[1]
                if any(q not in excerpt for q in target["quotes"]):
                    raise ValueError("CUAD quote not present in excerpt")
                label = "found" if target["quotes"] else "not_found"
            else:
                if (not isinstance(target, dict) or set(target) != {"sql"}
                        or not isinstance(target["sql"], str) or not target["sql"].strip()):
                    raise ValueError("SQL target must contain a SQL string")
                label = "all"
            rows.append({k: row[k] for k in ("id", "split", "prompt", "target")})
            mapping[row["id"]] = {"family": row["group"], "groups": [label]}
        result[split], sidecars[split] = rows, mapping
        if not rows:
            raise ValueError(f"No {split} rows remain after deduplication")
    # Enforce the actual project's validator across all partitions, not just each file.
    validate_rows(result["train"] + result["selection"] + result["locked"], "json")
    validate_rows(result["train"] + result["selection"], "json")
    validate_rows(result["locked"], "json", single=True)
    return result, sidecars, dict(sorted((k, v) for k, v in excluded.items() if v))


def outcome_quotas(counts, size):
    """Approximate source proportions, keeping each available outcome."""
    total = sum(counts.values())
    quotas = {label: min(count, max(1, count * size // total))
              for label, count in counts.items()}
    if len(quotas) > size:
        raise ValueError("Too many outcome groups for the requested subset")
    while sum(quotas.values()) > size:
        candidates = [label for label in quotas if quotas[label] > 1]
        if not candidates:
            raise ValueError("Cannot represent available outcome groups")
        label = max(candidates, key=lambda x: (quotas[x] * total - counts[x] * size, x))
        quotas[label] -= 1
    while sum(quotas.values()) < size:
        candidates = [label for label in quotas if quotas[label] < counts[label]]
        if not candidates:
            raise ValueError("Insufficient rows for requested outcome quotas")
        label = max(candidates, key=lambda x: (counts[x] * size - quotas[x] * total, x))
        quotas[label] += 1
    return quotas


def pilot_subset(parts, groups):
    """Select rows reproducibly without moving groups between partitions."""
    selected_parts, selected_groups, summary = {}, {}, {}
    for split in SPLITS:
        rows, mapping, size = parts[split], groups[split], PILOT_COUNTS[split]
        if len(rows) < size:
            raise ValueError(f"{split} needs {size} rows after validation; found {len(rows)}")
        families = {mapping[row["id"]]["family"] for row in rows}
        if split == "locked" and len(families) < PILOT_MIN_LOCKED_FAMILIES:
            raise ValueError(f"locked needs at least {PILOT_MIN_LOCKED_FAMILIES} distinct families")

        def rank(row):
            return (sha(f"{PILOT_ALGORITHM}:{split}:{row['id']}".encode()), row["id"])

        ordered = sorted(rows, key=rank)
        outcome = lambda row: mapping[row["id"]]["groups"][0]
        available = Counter(outcome(row) for row in rows)
        quotas = outcome_quotas(available, size)
        chosen, chosen_ids, chosen_families, chosen_outcomes = [], set(), set(), Counter()

        def add(row):
            if row["id"] not in chosen_ids and len(chosen) < size:
                chosen.append(row)
                chosen_ids.add(row["id"])
                chosen_families.add(mapping[row["id"]]["family"])
                chosen_outcomes[outcome(row)] += 1

        # Ensure each available outcome, before prioritizing family diversity.
        for label in sorted(available):
            add(next(row for row in ordered if outcome(row) == label))

        if split == "locked":
            # Meet approximate outcome quotas where possible, then fall back
            # to any remaining family if those quotas constrain diversity.
            for respect_quota in (True, False):
                for row in ordered:
                    if len(chosen_families) >= PILOT_MIN_LOCKED_FAMILIES:
                        break
                    if mapping[row["id"]]["family"] in chosen_families:
                        continue
                    if respect_quota and chosen_outcomes[outcome(row)] >= quotas[outcome(row)]:
                        continue
                    add(row)
            if len(chosen_families) < PILOT_MIN_LOCKED_FAMILIES:
                raise ValueError("Cannot construct a locked subset with 40 distinct families")

        for row in ordered:
            if chosen_outcomes[outcome(row)] < quotas[outcome(row)]:
                add(row)
        for row in ordered:
            add(row)
        if len(chosen) != size or set(chosen_outcomes) != set(available):
            raise ValueError(f"Cannot construct representative {split} subset")
        selected_parts[split] = sorted(chosen, key=lambda row: row["id"])
        selected_groups[split] = {row["id"]: mapping[row["id"]] for row in selected_parts[split]}
        summary[split] = {"available_rows": len(rows), "selected_rows": len(chosen),
                          "available_outcomes": dict(sorted(available.items())),
                          "selected_outcomes": dict(sorted(chosen_outcomes.items())),
                          "selected_families": len(chosen_families)}

    family_sets = [{v["family"] for v in selected_groups[split].values()} for split in SPLITS]
    if any(a & b for i, a in enumerate(family_sets) for b in family_sets[i + 1:]):
        raise ValueError("Subset families overlap across partitions")
    validate_rows(selected_parts["train"] + selected_parts["selection"] + selected_parts["locked"], "json")
    validate_rows(selected_parts["train"] + selected_parts["selection"], "json")
    validate_rows(selected_parts["locked"], "json", single=True)
    return selected_parts, selected_groups, summary


def convert(input_dir: Path, output_dir: Path, sql_metric: str | None = None, *, pilot: bool = False):
    input_dir = input_dir.resolve(strict=True)
    if os.path.lexists(output_dir):
        raise FileExistsError(f"Refusing to overwrite {output_dir}")
    output_dir = output_dir.resolve()
    recipes = (ROOT / "recipes").resolve()
    if output_dir == recipes or recipes in output_dir.parents:
        raise ValueError("Output must not be in recipes/")
    if output_dir == input_dir or input_dir in output_dir.parents:
        raise ValueError("Output must not be inside the input import")
    if not output_dir.parent.is_dir():
        raise ValueError("Output parent directory must already exist")
    manifest, raw_manifest, source_parts = read_import(input_dir)
    dataset = manifest["dataset"]
    if dataset == "sql" and sql_metric != "json":
        raise ValueError("SQL execution scoring requires per-row execution fixtures, which this import "
                         "does not contain; pass --sql-metric json to explicitly use reference-only scoring")
    if dataset != "sql" and sql_metric is not None:
        raise ValueError("--sql-metric is only applicable to SQL imports")
    parts, groups, excluded = validated_parts(dataset, source_parts)
    subset_summary = None
    if pilot:
        parts, groups, subset_summary = pilot_subset(parts, groups)
    train = parts["train"] + parts["selection"]
    test = parts["locked"]
    train_groups = {**groups["train"], **groups["selection"]}
    test_groups = groups["locked"]
    files = {
        "training.jsonl": "".join(compact(r) + "\n" for r in train).encode("utf-8"),
        "locked.jsonl": "".join(compact(r) + "\n" for r in test).encode("utf-8"),
        "training-groups.json": pretty(train_groups),
        "locked-groups.json": pretty(test_groups),
    }
    evaluation = {
        "metric": "json",
        "train_sha256": sha(files["training.jsonl"]),
        "test_sha256": sha(files["locked.jsonl"]),
        "train_groups_sha256": sha(files["training-groups.json"]),
        "test_groups_sha256": sha(files["locked-groups.json"]),
    }
    if dataset == "cuad" and any(v["groups"] == ["not_found"] for v in test_groups.values()):
        evaluation["safety_groups"] = ["not_found"]
    files["evaluation-manifest.json"] = pretty(evaluation)
    provenance = {
        "import_manifest_sha256": sha(raw_manifest),
        "import_manifest": manifest,
        "conversion": {
            "dataset": dataset,
            "scoring": ("Exact JSON reference comparison; SQL execution fixtures are unavailable."
                        if dataset == "sql" else
                        "Exact JSON reference comparison for the quotes array, including array order."),
            "counts": {name: len(parts[name]) for name in SPLITS},
            "excluded": excluded,
            "groups": {name: len(groupset) for name, groupset in (
                (name, {v["family"] for v in groups[name].values()}) for name in SPLITS)},
            "tokenizer_validated": False,
            "rights_notice": ("CUAD creators make no warranty about rights in underlying contracts."
                              if dataset == "cuad" else
                              "Review source and upstream WikiSQL/Spider terms before redistribution."),
        },
    }
    if pilot:
        provenance["conversion"]["subset"] = {
            "algorithm": PILOT_ALGORITHM, "min_locked_families": PILOT_MIN_LOCKED_FAMILIES,
            "partitions": subset_summary,
        }
    files["provenance.json"] = pretty(provenance)
    bundle = {
        "format": "public-portfolio-pack-v1",
        "files_sha256": {name: sha(data) for name, data in sorted(files.items())},
        "warning": "Keep this hash independently before collecting predictions; hashes do not prove timing.",
    }
    files["bundle-manifest.json"] = pretty(bundle)
    # Create one new private directory; exclusive file creation never overwrites.
    output_dir.mkdir(mode=0o700, exist_ok=False)
    for name, data in files.items():
        fd = os.open(output_dir / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
    return {"dataset": dataset, "counts": {name: len(parts[name]) for name in SPLITS},
            "excluded": excluded,
            "evaluation_manifest_sha256": sha(files["evaluation-manifest.json"]),
            "bundle_manifest_sha256": sha(files["bundle-manifest.json"]),
            "metric": "json", "sql_execution_scoring": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sql-metric", choices=("json", "sql"), default=None,
                        help="SQL requires explicit json reference-only scoring; sql needs unavailable fixtures")
    parser.add_argument("--pilot-subset", action="store_true",
                        help="Select deterministic 1200/160/200 rows with at least 40 locked families")
    args = parser.parse_args()
    print(json.dumps(convert(args.input, args.output, args.sql_metric, pilot=args.pilot_subset),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
