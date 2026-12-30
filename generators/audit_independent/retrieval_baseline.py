#!/usr/bin/env python3
"""Prompt-style heuristic baseline (c): nearest-neighbor n-gram retrieval from train split.
Predicts the target of the most similar training prompt (word 3-gram Jaccard).
Default: up to 50 indexed candidates, ordered by shared-gram count (descending)
and original corpus index (ascending). Similarity ties use the earliest corpus index.
exact=True compares every corpus row. Separate corpus files are used in full,
including selection/eval rows, unless train_only=True.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple
try:
    from .common import iter_jsonl, jaccard, norm_text, word_ngrams
except ImportError:  # Direct script execution
    from common import iter_jsonl, jaccard, norm_text, word_ngrams


def canonical_target(t: Any) -> str:
    if isinstance(t, str):
        s = t.strip()
        if s.startswith("{") or s.startswith("["):
            try:
                return json.dumps(json.loads(s), sort_keys=True, separators=(",", ":"))
            except Exception:
                return norm_text(s)
        return norm_text(s)
    return json.dumps(t, sort_keys=True, separators=(",", ":"))


def run_nn_retrieval(train_path: Path, eval_path: Path, n: int = 3, max_eval: int = 2000,
                     exact: bool = False, train_only: bool = False) -> Dict[str, Any]:
    train_docs: List[Tuple[str, Set[str]]] = []
    inv: Dict[str, List[int]] = defaultdict(list)

    for row in iter_jsonl(train_path):
        if train_only and row.get("split") != "train":
            continue
        if train_path == eval_path and row.get("split") != "train":
            continue
        grams = word_ngrams(str(row.get("prompt", "")), n)
        if not grams:
            continue
        idx = len(train_docs)
        train_docs.append((canonical_target(row.get("target", "")), grams))
        sg = sorted(grams)
        step = max(1, len(sg) // 30)
        for g in sg[::step]:
            inv[g].append(idx)

    if not train_docs:
        return {"train_rows": 0, "eval_rows": 0, "accuracy": 0.0, "note": "no train rows"}

    eval_rows = []
    for row in iter_jsonl(eval_path):
        if train_path == eval_path and row.get("split") == "train":
            continue
        eval_rows.append(row)
        if len(eval_rows) >= max_eval:
            break

    correct = 0
    total = len(eval_rows)
    for row in eval_rows:
        truth = canonical_target(row.get("target", ""))
        grams = word_ngrams(str(row.get("prompt", "")), n)
        cand = defaultdict(int)
        for g in sorted(grams):
            if g in inv:
                for idx in inv[g]:
                    cand[idx] += 1
        best_sim = -1.0
        best_tgt = ""
        # Check top 50 candidates by shared gram count, breaking ties by file order.
        top_cands = sorted(cand.items(), key=lambda kv: (-kv[1], kv[0]))[:50]
        indices = range(len(train_docs)) if exact else sorted(idx for idx, _ in top_cands)
        for idx in indices:
            sim = jaccard(grams, train_docs[idx][1])
            if sim > best_sim:
                best_sim = sim
                best_tgt = train_docs[idx][0]
        if best_tgt == truth:
            correct += 1

    acc = correct / total if total else 0.0
    return {
        "baseline": f"nn_ngram_{n}_retrieval",
        "train_rows": len(train_docs),
        "eval_rows": total,
        "correct": correct,
        "accuracy": round(acc, 4),
        "blocking_ge_95": acc >= 0.95,
    }


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Word 3-gram nearest-neighbor retrieval baseline")
    parser.add_argument("train", type=Path)
    parser.add_argument("eval", type=Path)
    parser.add_argument("--exact", action="store_true", help="Compare every corpus row")
    parser.add_argument("--train-only", action="store_true", help="Use only split=train rows from the corpus file")
    args = parser.parse_args()
    print(json.dumps(run_nn_retrieval(args.train, args.eval, exact=args.exact, train_only=args.train_only), indent=2))
