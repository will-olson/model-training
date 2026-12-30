"""Diversity, dedupe, near-duplicate leakage, label agreement, and shortcut probes."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
from typing import Any

NUM_RE = re.compile(r"\b\d+(?:[.,]\d+)*\b")
HEX_ID_RE = re.compile(r"\b(?:INV|PAY|ACC|TKT|ORD|TXN|CUST|USR|ORG|SYN|REQ|DOC|CLM|POL|REF)[-_]?[A-Za-z0-9]{3,}\b", re.I)
ISO_DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}[/.]\d{1,2}[/.]\d{2,4}\b")
MONEY_RE = re.compile(r"(?:[$€£]|USD|EUR|GBP|CAD|AUD|CHF|JPY)\s*-?[\d.,]+|-?[\d.,]+\s*(?:USD|EUR|GBP|CAD|AUD|CHF|JPY)")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
WS_RE = re.compile(r"\s+")


def normalize_text(text: str) -> str:
    return WS_RE.sub(" ", text.casefold().strip())


def prompt_skeleton(text: str) -> str:
    s = EMAIL_RE.sub("<EMAIL>", text)
    s = MONEY_RE.sub("<MONEY>", s)
    s = ISO_DATE_RE.sub("<DATE>", s)
    s = HEX_ID_RE.sub("<ID>", s)
    s = NUM_RE.sub("<NUM>", s)
    s = WS_RE.sub(" ", s).strip()
    return s


def char_ngrams(text: str, n: int = 5) -> set[str]:
    norm = normalize_text(text)
    if len(norm) < n:
        return {norm}
    return {norm[i : i + n] for i in range(len(norm) - n + 1)}


def token_ngrams(text: str, n: int = 3) -> set[str]:
    toks = normalize_text(text).split()
    if len(toks) < n:
        return {" ".join(toks)}
    return {" ".join(toks[i : i + n]) for i in range(len(toks) - n + 1)}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    if inter == 0:
        return 0.0
    return inter / (len(a) + len(b) - inter)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def load_all_locked_prompts(repo_root: Path) -> list[tuple[str, str, str]]:
    """Return list of (locked_file_relpath, prompt_norm, target_norm) across every locked jsonl."""
    out: list[tuple[str, str, str]] = []
    for p in sorted((repo_root / "recipes").glob("*/*locked*.jsonl")):
        rel = str(p.relative_to(repo_root))
        for row in load_jsonl(p):
            pr = normalize_text(str(row.get("prompt", "")))
            tg = normalize_text(str(row.get("target", "")))
            out.append((rel, pr, tg))
    return out


def audit_dataset(
    *,
    task: str,
    train_eval_rows: list[dict[str, Any]],
    challenge_rows: list[dict[str, Any]],
    sidecar_rows: list[dict[str, Any]],
    repo_root: Path,
    label_check_passed: int | None = None,
    label_check_total: int | None = None,
    coverage_cells_filled: int | None = None,
    coverage_cells_total: int | None = None,
) -> dict[str, Any]:
    train_rows = [r for r in train_eval_rows if r.get("split") == "train"]
    sel_rows = [r for r in train_eval_rows if r.get("split") == "eval"]

    # 1. Diversity on train
    train_skels = [prompt_skeleton(r["prompt"]) for r in train_rows]
    skel_counts = Counter(train_skels)
    n_train = max(len(train_rows), 1)
    skeletons_per_row = len(skel_counts) / n_train
    top_skel, top_skel_n = skel_counts.most_common(1)[0] if skel_counts else ("", 0)
    top_skeleton_share = top_skel_n / n_train

    all_targets = [r["target"] for r in train_rows + sel_rows + challenge_rows]
    distinct_targets = len(set(all_targets))
    train_distinct_targets = len({r["target"] for r in train_rows})
    challenge_distinct_targets = len({r["target"] for r in challenge_rows})

    # 2. Exact dedupe across splits
    split_hashes: dict[str, set[str]] = defaultdict(set)
    for name, subset in [("train", train_rows), ("selection", sel_rows), ("challenge", challenge_rows)]:
        for r in subset:
            split_hashes[name].add(hashlib.sha256(normalize_text(r["prompt"]).encode()).hexdigest())
    cross_split_exact = (
        len(split_hashes["train"] & split_hashes["selection"])
        + len(split_hashes["train"] & split_hashes["challenge"])
        + len(split_hashes["selection"] & split_hashes["challenge"])
    )

    # 3. Family disjointness from sidecar
    fam_by_split: dict[str, set[str]] = defaultdict(set)
    for sc in sidecar_rows:
        fam_by_split[str(sc.get("split", ""))].add(str(sc.get("family", "")))
    fam_overlap = (
        len(fam_by_split["train"] & fam_by_split["selection"])
        + len(fam_by_split["train"] & fam_by_split["challenge"])
        + len(fam_by_split["selection"] & fam_by_split["challenge"])
    )

    # 4. Leakage vs every locked set (exact + near-dup via token 3-gram inverted index)
    locked = load_all_locked_prompts(repo_root)
    locked_prompt_hashes = {hashlib.sha256(pr.encode()).hexdigest(): rel for rel, pr, _ in locked}
    locked_pair_hashes = {hashlib.sha256((pr + "|" + tg).encode()).hexdigest(): rel for rel, pr, tg in locked}

    exact_locked_leaks = 0
    for r in train_rows + sel_rows + challenge_rows:
        np_ = normalize_text(r["prompt"])
        nt_ = normalize_text(r["target"])
        ph = hashlib.sha256(np_.encode()).hexdigest()
        pth = hashlib.sha256((np_ + "|" + nt_).encode()).hexdigest()
        if ph in locked_prompt_hashes or pth in locked_pair_hashes:
            exact_locked_leaks += 1

    # Build lightweight inverted index over locked token 3-grams (rare-ish grams) for fast near-dup check
    locked_t3 = [(rel, pr, token_ngrams(pr, 3)) for rel, pr, _ in locked]
    inv: dict[str, list[int]] = defaultdict(list)
    for idx, (_, _, grams) in enumerate(locked_t3):
        # Sample up to 24 deterministic grams per locked prompt for candidate generation
        for g in sorted(grams)[:24]:
            inv[g].append(idx)

    near_dup_locked: list[dict[str, Any]] = []
    # Check all challenge + selection rows and a 1000-row deterministic stride of train rows
    check_rows = sel_rows + challenge_rows + train_rows[:1000]
    for r in check_rows:
        pr = normalize_text(r["prompt"])
        t3 = token_ngrams(pr, 3)
        cand_counts: Counter[int] = Counter()
        for g in sorted(t3)[:24]:
            for idx in inv.get(g, ()):
                cand_counts[idx] += 1
        for idx, hit in cand_counts.most_common(5):
            if hit < 3:
                continue
            rel, lpr, lt3 = locked_t3[idx]
            tj = jaccard(t3, lt3)
            if tj >= 0.85:
                near_dup_locked.append({"id": r["id"], "locked_file": rel, "token3_jaccard": round(tj, 4)})
                break
            if tj >= 0.55:
                cj = jaccard(char_ngrams(pr, 5), char_ngrams(lpr, 5))
                if cj >= 0.80:
                    near_dup_locked.append({"id": r["id"], "locked_file": rel, "char5_jaccard": round(cj, 4)})
                    break

    # 5. Shortcut probes on challenge set
    ch_targets = [r["target"] for r in challenge_rows]
    n_ch = max(len(ch_targets), 1)
    maj_target, maj_n = Counter(ch_targets).most_common(1)[0] if ch_targets else ("", 0)
    empty_n = sum(1 for t in ch_targets if t in ("", "{}", '{"quotes":[]}'))
    not_cov_n = sum(1 for t in ch_targets if "not_covered" in t or '"action":"refuse"' in t or '"decision":"review"' in t)

    # 6. Skeleton overlap train vs challenge
    ch_skels = {prompt_skeleton(r["prompt"]) for r in challenge_rows}
    skel_overlap = len(set(train_skels) & ch_skels)

    label_rate = (
        round(label_check_passed / label_check_total, 4)
        if label_check_passed is not None and label_check_total
        else None
    )
    cov_rate = (
        round(coverage_cells_filled / coverage_cells_total, 4)
        if coverage_cells_filled is not None and coverage_cells_total
        else None
    )

    report = {
        "task": task,
        "counts": {"train": len(train_rows), "selection": len(sel_rows), "challenge": len(challenge_rows)},
        "diversity": {
            "train_distinct_skeletons": len(skel_counts),
            "skeletons_per_row": round(skeletons_per_row, 4),
            "top_skeleton_share": round(top_skeleton_share, 4),
            "distinct_targets_all": distinct_targets,
            "distinct_targets_train": train_distinct_targets,
            "distinct_targets_challenge": challenge_distinct_targets,
            "families_per_split": {k: len(v) for k, v in sorted(fam_by_split.items())},
            "coverage_rate": cov_rate,
            "train_challenge_skeleton_overlap": skel_overlap,
        },
        "leakage": {
            "cross_split_exact_duplicates": cross_split_exact,
            "cross_split_family_overlap": fam_overlap,
            "exact_locked_leaks": exact_locked_leaks,
            "near_dup_locked_count": len(near_dup_locked),
            "near_dup_locked_examples": near_dup_locked[:10],
        },
        "labels": {
            "re_derived_passed": label_check_passed,
            "re_derived_total": label_check_total,
            "agreement_rate": label_rate,
        },
        "shortcut_probes_challenge": {
            "majority_target_accuracy": round(maj_n / n_ch, 4),
            "empty_output_accuracy": round(empty_n / n_ch, 4),
            "always_refuse_or_review_accuracy": round(not_cov_n / n_ch, 4),
        },
        "thresholds_passed": {
            "skeletons_per_row_ge_0_5": skeletons_per_row >= 0.5,
            "top_skeleton_le_0_05": top_skeleton_share <= 0.05,
            "leakage_zero": exact_locked_leaks == 0 and len(near_dup_locked) == 0 and cross_split_exact == 0 and fam_overlap == 0,
            "label_agreement_ge_0_98": (label_rate is None) or (label_rate >= 0.98),
            "coverage_ge_0_90": (cov_rate is None) or (cov_rate >= 0.90),
        },
    }
    return report
