"""Compare train and selection prompts without reading a locked test set.

This is a diagnostic for exact and word-trigram overlaps. It does not establish
semantic independence or predict whether an adapter generalizes.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from collections import defaultdict

from .common import iter_jsonl, jaccard, norm_text, word_ngrams


def compare(train_rows, selection_rows, *, threshold=0.7, include_matches=False):
    if not math.isfinite(threshold) or not 0 < threshold <= 1:
        raise ValueError("Threshold must be finite and between 0 and 1")
    if not train_rows or not selection_rows:
        raise ValueError("Both train and selection splits must contain rows")
    for name, rows in (("train", train_rows), ("selection", selection_rows)):
        ids = []
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"]:
                raise ValueError(f"Invalid {name} row ID")
            if not isinstance(row.get("prompt"), str) or not row["prompt"].strip():
                raise ValueError(f"Invalid {name} prompt")
            ids.append(row["id"])
        if len(ids) != len(set(ids)):
            raise ValueError(f"Duplicate {name} IDs")
    documents = [(row["id"], norm_text(row["prompt"]), word_ngrams(row["prompt"], 3)) for row in train_rows]
    train_ids = {row["id"] for row in train_rows}
    exact_index = defaultdict(list)
    postings = defaultdict(set)
    for index, (doc_id, prompt, grams) in enumerate(documents):
        if not grams:
            raise ValueError("Train prompt has no words for trigram comparison")
        exact_index[prompt].append(doc_id)
        for gram in grams:
            postings[gram].add(index)
    exact = 0
    near = 0
    same_ids = 0
    pairs = []
    for row in selection_rows:
        prompt = norm_text(row["prompt"])
        grams = word_ngrams(row["prompt"], 3)
        if not grams:
            raise ValueError("Selection prompt has no words for trigram comparison")
        same_ids += int(row["id"] in train_ids)
        candidates = set()
        for gram in grams:
            candidates.update(postings.get(gram, ()))
        best_score, best_id = 0.0, None
        # No shared trigram means zero similarity. Visit all shared-trigram
        # candidates so the threshold result is exact, with stable tie breaks.
        for index in sorted(candidates):
            doc_id, _, doc_grams = documents[index]
            score = jaccard(grams, doc_grams)
            if score > best_score:
                best_score, best_id = score, doc_id
        exact_ids = exact_index.get(prompt, ())
        exact += int(bool(exact_ids))
        near += int(best_score >= threshold)
        if include_matches and (exact_ids or best_score >= threshold):
            pairs.append({"selection_id": row["id"], "train_id": exact_ids[0] if exact_ids else best_id,
                          "exact": bool(exact_ids), "similarity": round(best_score, 6)})
    return {"train_rows": len(train_rows), "selection_rows": len(selection_rows),
            "same_id_rows": same_ids, "exact_prompt_rows": exact, "near_prompt_rows": near,
            "near_threshold": threshold, "metric": "word_trigram_jaccard",
            "matches": pairs if include_matches else None,
            "note": "Counts are diagnostics. Near duplicates and semantic overlap may be missed."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("train_file", type=Path)
    parser.add_argument("selection_file", type=Path)
    parser.add_argument("--threshold", type=float, default=0.7)
    parser.add_argument("--show-matches", action="store_true")
    args = parser.parse_args(argv)
    try:
        train = [row for row in iter_jsonl(args.train_file) if row.get("split") == "train"]
        selection = [row for row in iter_jsonl(args.selection_file) if row.get("split") in ("eval", "selection")]
        result = compare(train, selection, threshold=args.threshold, include_matches=args.show_matches)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Overlap check failed: {exc}\n")
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
