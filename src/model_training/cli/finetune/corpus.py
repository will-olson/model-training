"""Lecture corpus and card readiness gate for lecture-advisor.

Fails closed if the pinned corpus, frozen cards, or derived rows are missing,
stale, or tampered. Returns the provenance needed for plan/receipt lineage.
"""

from __future__ import annotations

import json
from pathlib import Path

from model_training.core.config import RESOURCE_ROOT
from model_training.eval import canonical, digest
from model_training.stanford.cards import derive_rows
from model_training.stanford.corpus import DEFAULT_OUTPUT, validate_import
from model_training.stanford.workspace import frozen

CARDS_PIN = RESOURCE_ROOT / "recipes" / "stanford-cards" / "manifest.sha256"
CARDS_MANIFEST = RESOURCE_ROOT / "recipes" / "stanford-cards" / "manifest.json"


def check(svc, task, *, require_reviewed=False):
    """Validate corpus + cards + derived lecture-advisor rows.

    Returns a provenance dict. Raises ValueError with an actionable recovery
    command when anything is missing or stale.
    """
    try:
        imported = validate_import(DEFAULT_OUTPUT)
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
        "locked_reviewed": reviewed,
        "review_status": "human_verified" if reviewed == 150 else "ai_drafted_not_human_verified",
        "license": "CC BY-NC-SA 4.0",
        "pilot_rows_sha256": digest(("\n".join(map(canonical, rows)) + "\n").encode()),
        "quick_rows_sha256": digest(("\n".join(map(canonical, quick)) + "\n").encode()),
        "locked_rows_sha256": digest(("\n".join(map(canonical, locked)) + "\n").encode()),
    }