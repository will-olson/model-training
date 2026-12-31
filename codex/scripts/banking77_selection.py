"""Build a reproducible BANKING77 training/selection research split.

Requires PyArrow. The published test split is neither read nor downloaded.
"""
import argparse
import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path

SOURCE_SHA256 = "8dc89b87a188509c42cce5a086e8f7c1ff4a225bdd9ae3f23e6cdfa5806e363a"
REVISION = "1846984189f2bc0ac51c6fc3a600fa9e1714e0c6"


def build_rows(records, seed=42):
    grouped = defaultdict(list)
    for i, row in enumerate(records):
        text, label = row["text"], row["label"]
        if not isinstance(text, str) or not text.strip() or type(label) is not int:
            raise ValueError("Invalid BANKING77 training row")
        grouped[label].append((i, text))
    if set(grouped) != set(range(77)):
        raise ValueError("Expected all 77 labels")
    rng = random.Random(seed)
    for entries in grouped.values():
        rng.shuffle(entries)
    selection = []
    training = []
    for label in sorted(grouped):
        count = 3 if label < 6 else 2
        if len(grouped[label]) < count + 16:
            raise ValueError("Not enough rows for the requested split")
        selection.extend((index, text, label) for index, text in grouped[label][:count])
        grouped[label] = grouped[label][count:]
    while len(training) < 1200:
        for label in sorted(grouped):
            if len(training) == 1200:
                break
            index, text = grouped[label].pop()
            training.append((index, text, label))
    return [{"id": f"banking77-train-source-{index}", "split": split, "prompt": text, "target": str(label)}
            for split, entries in (("train", training), ("eval", selection))
            for index, text, label in entries]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="Pinned training parquet file")
    parser.add_argument("--out", required=True, type=Path, help="New JSONL file")
    args = parser.parse_args()
    if args.out.exists() or args.out.is_symlink():
        parser.error("Output already exists")
    data = args.source.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        parser.error("Training source hash mismatch")
    try:
        import pyarrow.parquet as pq
    except ImportError:
        parser.error("Install PyArrow in a research environment to read parquet")
    records = pq.read_table(args.source, columns=["text", "label"]).to_pylist()
    rows = build_rows(records)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    print(json.dumps({"source_revision": REVISION, "source_sha256": SOURCE_SHA256,
                      "output_sha256": hashlib.sha256(args.out.read_bytes()).hexdigest(),
                      "train": 1200, "selection": 160, "seed": 42,
                      "published_test_used": False}))


if __name__ == "__main__":
    main()
