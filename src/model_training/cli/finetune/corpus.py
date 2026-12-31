"""Lecture corpus and card readiness gate for lecture-advisor.

Fails closed if the pinned corpus, frozen cards, or derived rows are missing,
stale, or tampered. Returns the provenance needed for plan/receipt lineage.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from model_training.core.config import RESOURCE_ROOT
from model_training.eval import canonical, digest
from model_training.stanford.cards import derive_rows
from model_training.stanford.corpus import COMMIT, DEFAULT_OUTPUT, PINNED_SHA256, REPOSITORY, validate_import
from model_training.stanford.workspace import frozen

CARDS_PIN = RESOURCE_ROOT / "recipes" / "stanford-cards" / "manifest.sha256"
CARDS_MANIFEST = RESOURCE_ROOT / "recipes" / "stanford-cards" / "manifest.json"


def source_bindings(cards, chunks):
    """Match each excerpt to an independently validated source lecture."""
    source_chunks = {}
    for chunk in chunks:
        key = (chunk["course_id"], f"l{int(chunk['lecture']):02d}")
        source_chunks.setdefault(key, []).append(chunk)
    quarantine_counts, issue_counts = Counter(), Counter()
    flagged_cards = defaultdict(list)
    flagged_by_split = defaultdict(Counter)
    for card in cards:
        lecture_chunks = source_chunks.get((card["course"], card["lecture"]), [])
        matches = [chunk for chunk in lecture_chunks if card["source"]["text"] in chunk["text"]]
        if not matches:
            raise ValueError(f"Card {card['id']} is not verbatim in its pinned source lecture.")
        quarantine = {flag for chunk in matches for flag in chunk.get("quarantine", [])}
        issues = {flag for chunk in matches for flag in chunk.get("issues", [])}
        quarantine_counts.update(quarantine)
        issue_counts.update(issues)
        for flag in quarantine:
            flagged_cards[flag].append(card["id"])
            flagged_by_split[flag][card["split"]] += 1
    return {"quarantine_flags_by_card": dict(sorted(quarantine_counts.items())),
            "issue_flags_by_card": dict(sorted(issue_counts.items())),
            "quarantine_by_split": {flag: dict(sorted(counts.items()))
                                    for flag, counts in sorted(flagged_by_split.items())},
            "quarantine_card_ids": {flag: sorted(ids) for flag, ids in sorted(flagged_cards.items())}}


def cross_split_overlap(cards, threshold=0.8):
    """Count normalized exact and trigram-near excerpt pairs across splits."""
    seen, postings, exact_index = {}, defaultdict(set), defaultdict(list)
    exact = near = 0
    for index, card in enumerate(cards):
        text = " ".join(card["source"]["text"].casefold().split())
        exact += sum(split != card["split"] for split in exact_index[text])
        words = re.findall(r"\w+", text)
        grams = set(zip(words, words[1:], words[2:]))
        candidates = set()
        for gram in grams:
            candidates.update(postings[gram])
        for other in candidates:
            _, old_grams, old_split = seen[other]
            if old_split == card["split"]:
                continue
            union = len(grams | old_grams)
            if union and len(grams & old_grams) / union >= threshold:
                near += 1
        seen[index] = (text, grams, card["split"])
        exact_index[text].append(card["split"])
        for gram in grams:
            postings[gram].add(index)
    return {"exact_pairs": exact, "near_pairs": near, "threshold": threshold,
            "metric": "word trigram Jaccard", "scope": "card excerpts only"}


def check(svc, task, *, require_reviewed=False):
    """Validate corpus + cards + derived lecture-advisor rows.

    Returns a provenance dict. Raises ValueError with an actionable recovery
    command when anything is missing or stale.
    """
    try:
        imported = validate_import(DEFAULT_OUTPUT, expected_sha256=PINNED_SHA256)
    except Exception as exc:
        raise ValueError(
            f"Lecture corpus is not ready: {exc}. Run `uv run train stanford import --json`."
        ) from None
    pin_path = CARDS_PIN
    if not pin_path.is_file():
        raise ValueError(
            "Stanford cards are not built. Run `uv run train stanford build --json`."
        )
    try:
        cards, chunks, splits, manifest, pin = frozen()
    except Exception as exc:
        raise ValueError(
            f"Stanford cards are not ready: {exc}. Run `uv run train stanford build --json`."
        ) from None
    if pin != pin_path.read_text().strip():
        raise ValueError(
            "Stanford card manifest differs from the frozen pin. "
            "Run `uv run train stanford check --json` and review changes."
        )
    if len(cards) != 615:
        raise ValueError(f"Expected 615 cards, found {len(cards)}.")
    for card in cards:
        source = card["source"]
        if (source["revision"] != COMMIT or source["repository"] != REPOSITORY
                or source["document_sha256"] != PINNED_SHA256["chunks.jsonl"]):
            raise ValueError(f"Card {card['id']} has incorrect pinned source provenance.")
    source_flags = source_bindings(cards, [json.loads(line) for line in
                                           (DEFAULT_OUTPUT / "chunks.jsonl").read_text(encoding="utf-8").splitlines()])
    rows = derive_rows(cards, chunks, splits, manifest, pin, task=task.recipe, purpose="pilot")
    quick = [r for r in rows if r["split"] == "train"][:64] + [
        r for r in rows if r["split"] == "eval"
    ][:32]
    locked = derive_rows(cards, chunks, splits, manifest, pin, task=task.recipe, purpose="locked")
    for row in rows + locked:
        context = json.loads(row["context"])
        target = json.loads(row["target"])
        if context["excerpt"] not in row["prompt"]:
            raise ValueError(f"Row {row['id']} lost its source excerpt.")
        if target["citation"] not in row["prompt"]:
            raise ValueError(f"Row {row['id']} lost its citation.")
        if target["quote"] and target["quote"] not in context["excerpt"]:
            raise ValueError(f"Row {row['id']} quote is not verbatim source text.")
    reviewed = sum(
        card["review"]["status"] == "approved"
        for card in cards
        if card["split"] == "locked"
    )
    if require_reviewed and reviewed < 150:
        raise ValueError(
            f"Only {reviewed}/150 locked cards are human-reviewed. "
            "Review in Stanford mode before claiming verified results."
        )
    return {
        "corpus_commit": json.loads(CARDS_MANIFEST.read_text()).get("source_commit"),
        "corpus_chunks": imported["chunk_count"],
        "corpus_lectures": sum(imported["lecture_counts"].values()),
        "card_manifest_sha256": pin,
        "cards": len(cards),
        "card_splits": {name: sum(c["split"] == name for c in cards)
                        for name in ("train", "selection", "locked")},
        "pinned_source_sha256": dict(PINNED_SHA256),
        "source_bound_cards": len(cards),
        "source_binding": "verbatim excerpt within validated lecture chunk",
        "source_flags": source_flags,
        "cross_split_excerpt_overlap": cross_split_overlap(cards),
        "limitations": ["Transcript correctness and semantic fidelity require human review.",
                        "Exact source binding does not establish near-duplicate independence."],
        "locked_reviewed": reviewed,
        "review_status": "human_verified" if reviewed == 150 else "ai_drafted_not_human_verified",
        "license": "CC BY-NC-SA 4.0",
        "pilot_rows_sha256": digest(("\n".join(map(canonical, rows)) + "\n").encode()),
        "quick_rows_sha256": digest(("\n".join(map(canonical, quick)) + "\n").encode()),
        "locked_rows_sha256": digest(("\n".join(map(canonical, locked)) + "\n").encode()),
    }
