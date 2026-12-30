"""Local Stanford workspace: cards, search, review and derived datasets."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from model_training.core.config import REPO_ROOT
from model_training.eval.validator import validate_rows
from model_training.stanford.cards import (
    card_sha256,
    derive_rows,
    freeze_manifest,
    review_card,
    rows_jsonl,
)
from model_training.stanford.corpus import DEFAULT_OUTPUT, validate_import
from model_training.stanford.draft import CARDS_PATH

CARDS_DIR = REPO_ROOT / "recipes" / "stanford-cards"
REVIEW_PATH = DEFAULT_OUTPUT / "reviews.json"
TOKEN = re.compile(r"[A-Za-z0-9']{3,}")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_cards(path: Path = CARDS_PATH) -> list[dict]:
    if not path.is_file():
        raise FileNotFoundError("Stanford cards are missing. Run `uv run train stanford build --json`.")
    cards = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    reviews = load_reviews()
    for index, card in enumerate(cards):
        saved = reviews.get(card["id"])
        if saved:
            cards[index] = saved
    return cards


def load_reviews() -> dict[str, dict]:
    if not REVIEW_PATH.is_file():
        return {}
    return json.loads(REVIEW_PATH.read_text(encoding="utf-8"))


def chunks_for(cards: list[dict]) -> dict[str, dict]:
    return {card["source"]["chunk_id"]: card["source"] for card in cards}


def lecture_splits(cards: list[dict]) -> dict[str, str]:
    return {f'{card["course"]}/{card["lecture"]}': card["split"] for card in cards}


def frozen(cards: list[dict] | None = None):
    cards = cards or load_cards()
    chunks = chunks_for(cards)
    splits = lecture_splits(cards)
    manifest, pin = freeze_manifest(cards, chunks, splits, allow_ai_drafts=True)
    return cards, chunks, splits, manifest, pin


def check_cards(cards: list[dict] | None = None) -> dict:
    cards, chunks, splits, manifest, pin = frozen(cards)
    counts = {"train": 0, "selection": 0, "locked": 0}
    for card in cards:
        counts[card["split"]] += 1
        if card["quote"] not in card["source"]["text"]:
            raise ValueError(f"Quote missing from excerpt: {card['id']}")
        if "[inaudible]" in card["quote"].casefold():
            raise ValueError(f"Inaudible quote: {card['id']}")
    rows = {}
    for task in ("lecture-check", "lecture-advisor"):
        pilot = derive_rows(cards, chunks, splits, manifest, pin, task=task, purpose="pilot")
        locked = derive_rows(cards, chunks, splits, manifest, pin, task=task, purpose="locked")
        validate_rows(pilot, "grounded")
        validate_rows(locked, "grounded", single=True)
        rows[task] = {"pilot": len(pilot), "locked": len(locked)}
    reviewed = sum(card["review"]["status"] == "approved" for card in cards if card["split"] == "locked")
    return {
        "cards": len(cards),
        "counts": counts,
        "manifest_sha256": pin,
        "rows": rows,
        "locked_approved": reviewed,
        "review_status": "human_verified" if reviewed == 150 else "ai_drafted_not_human_verified",
        "machine_agree": sum(card["machine_review"]["status"] == "agree" for card in cards),
    }


def write_datasets(cards: list[dict] | None = None) -> dict:
    cards, chunks, splits, manifest, pin = frozen(cards)
    report = {"manifest_sha256": pin, "tasks": {}}
    for task, limit in (("lecture-check", 128), ("lecture-advisor", 256)):
        folder = REPO_ROOT / "recipes" / task
        folder.mkdir(parents=True, exist_ok=True)
        pilot = derive_rows(cards, chunks, splits, manifest, pin, task=task, purpose="pilot")
        locked = derive_rows(cards, chunks, splits, manifest, pin, task=task, purpose="locked")
        train = [row for row in pilot if row["split"] == "train"]
        selection = [row for row in pilot if row["split"] == "eval"]
        quick = train[:64] + selection[:32]
        files = {
            "data.jsonl": rows_jsonl(quick),
            "pilot.jsonl": rows_jsonl(pilot),
            "locked.jsonl": rows_jsonl(locked),
        }
        oracle = {row["id"]: row["target"] for row in quick if row["split"] == "eval"}
        files["oracle.json"] = json.dumps(oracle, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        for name, text in files.items():
            (folder / name).write_text(text, encoding="utf-8")
        report["tasks"][task] = {
            "generation_limit": limit,
            "quick": {"train": 64, "eval": 32},
            "pilot": {"train": len(train), "eval": len(selection)},
            "locked": len(locked),
            "sha256": {name: _sha((folder / name).read_bytes()) for name in files},
        }
    (CARDS_DIR / "manifest.json").write_text(json.dumps({
        "version": 1,
        "cards": len(cards),
        "manifest_sha256": pin,
        "review_status": "ai_drafted_not_human_verified",
        "license": "CC BY-NC-SA 4.0",
        "source_commit": cards[0]["source"]["revision"],
    }, indent=2) + "\n", encoding="utf-8")
    (CARDS_DIR / "manifest.sha256").write_text(pin + "\n", encoding="utf-8")
    return report


def status() -> dict:
    sources = {"ready": False, "count": 0, "detail": "Import the pinned lecture corpus."}
    try:
        imported = validate_import(DEFAULT_OUTPUT)
        sources = {"ready": True, "count": imported["chunk_count"],
                   "detail": f"{sum(imported['lecture_counts'].values())} lectures"}
    except Exception as exc:
        sources["detail"] = str(exc)
    cards = {"ready": False, "count": 0, "detail": "Cards have not been built."}
    training = {"ready": False, "count": 0, "detail": "Training rows have not been written."}
    try:
        loaded = load_cards()
        locked = sum(card["split"] == "locked" for card in loaded)
        approved = sum(card["split"] == "locked" and card["review"]["status"] == "approved" for card in loaded)
        cards = {"ready": True, "count": len(loaded),
                 "detail": f"{approved}/{locked} locked cards approved; AI-drafted until review"}
    except Exception as exc:
        cards["detail"] = str(exc)
    data = REPO_ROOT / "recipes" / "lecture-check" / "data.jsonl"
    if data.is_file():
        training = {"ready": True, "count": sum(1 for _ in data.open()), "detail": "Quick lecture-check rows"}
    return {
        "sources": sources,
        "cards": cards,
        "training_data": training,
        "model": {"ready": True, "name": "Qwen3-1.7B", "detail": "Also LFM2.5 1.2B and gated Llama 3.2 3B"},
        "review_status": "ai_drafted_not_human_verified",
    }


def search(query: str, limit: int = 8) -> dict:
    terms = [term.casefold() for term in TOKEN.findall(query)]
    if not terms:
        raise ValueError("Enter a question or search terms.")
    passages = []
    chunks_path = DEFAULT_OUTPUT / "chunks.jsonl"
    if chunks_path.is_file():
        for line in chunks_path.read_text(encoding="utf-8").splitlines():
            chunk = json.loads(line)
            if chunk.get("course_id") == "cs157" or "license_not_established" in chunk.get("quarantine", []):
                continue
            text = chunk["text"]
            lowered = text.casefold()
            matched = sum(term in lowered for term in terms)
            score = (1000 if matched == len(set(terms)) else 0) + matched * 100 + sum(lowered.count(term) for term in terms)
            if matched:
                excerpt = text if len(text) <= 500 else text[:500]
                passages.append((score, {
                    "course": chunk["course_id"],
                    "lecture": f"l{int(chunk['lecture']):02d}",
                    "title": chunk.get("speaker") or "Lecture transcript",
                    "excerpt": excerpt,
                    "url": "https://see.stanford.edu/",
                }))
    else:
        for card in load_cards():
            text = card["source"]["text"]
            lowered = text.casefold()
            matched = sum(term in lowered for term in terms)
            score = (1000 if matched == len(set(terms)) else 0) + matched * 100 + sum(lowered.count(term) for term in terms)
            if matched:
                passages.append((score, {
                    "course": card["course"],
                    "lecture": card["lecture"],
                    "title": "Card excerpt",
                    "excerpt": text,
                    "url": "https://see.stanford.edu/",
                }))
    passages.sort(key=lambda item: (-item[0], item[1]["course"], item[1]["lecture"]))
    return {"results": [item[1] for item in passages[:limit]], "query": query}


def review_list() -> dict:
    cards = [card for card in load_cards() if card["split"] == "locked"]
    return {"cards": [_public_card(card) for card in cards],
            "review_status": "ai_drafted_not_human_verified"}


def _public_card(card: dict) -> dict:
    return {
        "id": card["id"],
        "course": card["course"],
        "lecture": card["lecture"],
        "status": card["review"]["status"],
        "excerpt": card["source"]["text"],
        "url": "https://see.stanford.edu/",
        "true_claim": card["checks"]["supported"]["claim"],
        "false_claim": card["checks"]["contradicted"]["claim"],
        "question": card["advisor"]["answer"]["question"],
        "false_premise_question": card["advisor"]["false_premise"]["question"],
        "reference_answer": card["advisor"]["answer"]["answer"],
        "quote": card["quote"],
        "required_points": card["rubric"],
        "corrections": "\n".join(card["transcript_corrections"]),
        "sha256": card_sha256(card),
    }


def apply_review(card_id: str, decision: str, changes: dict, reviewer_id: str = "local-reviewer") -> dict:
    cards = load_cards()
    current = next((card for card in cards if card["id"] == card_id), None)
    if current is None or current["split"] != "locked":
        raise ValueError("Only locked cards can be reviewed here.")
    action = {"approve": "approve", "reject": "reject", "edit": "edit"}.get(decision)
    if action is None:
        raise ValueError("Decision must be approve, edit or reject.")
    payload = None
    if action == "edit":
        payload = {
            "checks": {
                "supported": {**current["checks"]["supported"], "claim": changes.get("true_claim", current["checks"]["supported"]["claim"])},
                "contradicted": {**current["checks"]["contradicted"], "claim": changes.get("false_claim", current["checks"]["contradicted"]["claim"])},
                "not_covered": current["checks"]["not_covered"],
            },
            "advisor": {
                "answer": {**current["advisor"]["answer"],
                           "question": changes.get("question", current["advisor"]["answer"]["question"]),
                           "answer": changes.get("reference_answer", current["advisor"]["answer"]["answer"])},
                "false_premise": {**current["advisor"]["false_premise"],
                                  "question": changes.get("false_premise_question", current["advisor"]["false_premise"]["question"])},
                "not_covered": current["advisor"]["not_covered"],
            },
            "rubric": changes.get("required_points") or current["rubric"],
            "transcript_corrections": [line for line in str(changes.get("corrections", "")).splitlines() if line.strip()],
        }
    updated = review_card(
        current, chunks_for(cards), reviewer_id=reviewer_id, action=action,
        at=datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        comment=f"Stanford mode {decision}", expected_sha256=card_sha256(current), changes=payload,
    )
    reviews = load_reviews()
    reviews[card_id] = updated
    REVIEW_PATH.parent.mkdir(parents=True, exist_ok=True)
    REVIEW_PATH.write_text(json.dumps(reviews, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"saved": True, "status": updated["review"]["status"], "card_id": card_id}
