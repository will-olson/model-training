import copy
import hashlib
import json

import pytest

from model_training.stanford.cards import (
    card_sha256,
    derive_rows,
    freeze_manifest,
    review_card,
    rows_jsonl,
    validate_card,
)


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def example(index, split):
    # Entirely synthetic test fixtures, not Stanford lecture text or labels.
    course, lecture = "TEST101", f"lecture{index}"
    text = f"Fixture {index}. The specimen is blue. Wrong transcription."
    quote = "The specimen is blue."
    source = {
        "repository": "https://example.invalid/fixture",
        "revision": "a" * 40,
        "path": f"test/{lecture}.txt",
        "document_sha256": digest(f"document {index}"),
        "chunk_id": f"chunk{index}",
        "chunk_sha256": digest(text),
        "course": course,
        "lecture": lecture,
        "text": text,
        "corrections": [
            {"start": text.index("Wrong"), "end": len(text), "note": "Fixture error"}
        ],
    }
    answer = f'It is blue. "{quote}" ({course} {lecture})'
    card = {
        "version": 1,
        "id": f"card{index}",
        "course": course,
        "lecture": lecture,
        "split": split,
        "source": source,
        "quote": quote,
        "quote_start": text.index(quote),
        "checks": {
            "supported": {"claim": "It is blue.", "rejected": "not_covered"},
            "contradicted": {"claim": "It is green.", "rejected": "supported"},
            "not_covered": {"claim": "It is round.", "rejected": "supported"},
        },
        "advisor": {
            "answer": {"question": "What color?", "answer": answer, "rejected": "Green."},
            "false_premise": {"question": "Why green?", "answer": answer, "rejected": "It is green."},
            "not_covered": {"question": "What shape?", "answer": "The excerpt does not say.", "rejected": "Round."},
        },
        "rubric": ["Mention the color."],
        "transcript_corrections": ["Known fixture error excluded."],
        "authorship": {"kind": "ai_drafted", "author_id": "fixture-model"},
        "machine_review": {"status": "not_run", "reviewer": "", "note": ""},
        "review": {"status": "draft", "events": []},
    }
    return card


@pytest.fixture
def pack():
    cards = [example(1, "train"), example(2, "selection"), example(3, "locked")]
    chunks = {c["source"]["chunk_id"]: copy.deepcopy(c["source"]) for c in cards}
    splits = {f'{c["course"]}/{c["lecture"]}': c["split"] for c in cards}
    return cards, chunks, splits


def event(card, chunks, action, *, changes=None, at="2026-01-01T00:00:00Z", reviewer_id="reviewer-1"):
    return review_card(card, chunks, reviewer_id=reviewer_id, action=action, at=at,
                       comment="Fixture review", expected_sha256=card_sha256(card), changes=changes)


def test_frozen_rows_are_deterministic_and_locked_never_enters_pilot(pack):
    cards, chunks, splits = pack
    manifest, pin = freeze_manifest(cards, chunks, splits, allow_ai_drafts=True)
    assert manifest["cards"]["card1"]["authorship"]["kind"] == "ai_drafted"
    assert manifest["cards"]["card1"]["review_status"] == "draft"
    for task in ("lecture-check", "lecture-advisor"):
        pilot = derive_rows(cards, chunks, splits, manifest, pin, task=task, purpose="pilot")
        locked = derive_rows(cards, chunks, splits, manifest, pin, task=task, purpose="locked")
        assert len(pilot) == 6 and len(locked) == 3
        assert {r["split"] for r in pilot} == {"train", "eval"}
        assert {r["split"] for r in locked} == {"eval"}
        assert all(r["id"].startswith(("card1--", "card2--")) for r in pilot)
        assert all(r["id"].startswith("card3--") for r in locked)
        assert all(set(r) == {"id", "split", "prompt", "target", "context"} for r in pilot + locked)
        assert rows_jsonl(pilot) == rows_jsonl(derive_rows(
            list(reversed(cards)), chunks, splits, manifest, pin, task=task, purpose="pilot"))
        assert [json.loads(line) for line in rows_jsonl(pilot).splitlines()] == pilot
    check = derive_rows(cards, chunks, splits, manifest, pin, task="lecture-check", purpose="pilot")
    not_covered = next(r for r in check if r["id"].endswith("not_covered"))
    assert json.loads(not_covered["target"]) == {
        "citation": "TEST101 lecture1",
        "quote": "",
        "verdict": "not_covered",
    }


def test_draft_opt_in_approval_rejection_and_machine_review_separation(pack):
    cards, chunks, splits = pack
    cards[0]["machine_review"] = {"status": "agree", "reviewer": "model", "note": "agrees"}
    cards[1] = event(cards[1], chunks, "approve")
    cards[2] = event(cards[2], chunks, "reject")
    manifest, pin = freeze_manifest(cards, chunks, splits)
    rows = derive_rows(cards, chunks, splits, manifest, pin, task="lecture-check", purpose="pilot")
    assert len(rows) == 3 and all(r["id"].startswith("card2--") for r in rows)
    assert derive_rows(cards, chunks, splits, manifest, pin, task="lecture-check", purpose="locked") == []
    manifest, pin = freeze_manifest(cards, chunks, splits, allow_ai_drafts=True)
    assert len(derive_rows(cards, chunks, splits, manifest, pin, task="lecture-check", purpose="pilot")) == 6
    assert not derive_rows(cards, chunks, splits, manifest, pin, task="lecture-check", purpose="locked")


def test_human_draft_requires_review_even_with_ai_draft_opt_in(pack):
    cards, chunks, splits = pack
    cards[0]["authorship"] = {"kind": "human", "author_id": "author"}
    manifest, pin = freeze_manifest(cards, chunks, splits, allow_ai_drafts=True)
    rows = derive_rows(cards, chunks, splits, manifest, pin, task="lecture-advisor", purpose="pilot")
    assert len(rows) == 3 and all(r["id"].startswith("card2--") for r in rows)


def test_review_is_copy_on_write_with_stale_state_check_and_edit_audit(pack):
    cards, chunks, _ = pack
    original = copy.deepcopy(cards[0])
    approved = event(cards[0], chunks, "approve")
    assert cards[0] == original
    assert approved["review"]["status"] == "approved"
    with pytest.raises(ValueError, match="Stale"):
        review_card(approved, chunks, reviewer_id="r", action="reject", at="2026-01-01T00:00:01Z",
                    comment="feedback", expected_sha256=card_sha256(original))
    changed = event(approved, chunks, "edit", changes={"rubric": ["A better point."]},
                    at="2026-01-01T00:00:01Z", reviewer_id="reviewer-2")
    assert changed["review"]["status"] == "draft"
    assert changed["review"]["events"][0] == approved["review"]["events"][0]
    assert changed["review"]["events"][1]["changes"]["rubric"] == {
        "before": ["Mention the color."], "after": ["A better point."]
    }
    again = event(changed, chunks, "approve", at="2026-01-01T00:00:02Z")
    assert again["review"]["status"] == "approved"
    again["rubric"] = ["Tampered"]
    with pytest.raises(ValueError, match="outside"):
        validate_card(again, chunks)


def test_review_event_tampering_and_missing_identity_rejected(pack):
    cards, chunks, _ = pack
    with pytest.raises(ValueError):
        event(cards[0], chunks, "approve", reviewer_id="")
    approved = event(cards[0], chunks, "approve")
    approved["review"]["events"][0]["comment"] = "Silently changed"
    with pytest.raises(ValueError, match="audit"):
        validate_card(approved, chunks)
    with pytest.raises(ValueError, match="timezone"):
        event(cards[0], chunks, "approve", at="2026-01-01")
    reviewed = event(cards[0], chunks, "approve", at="2026-01-02T00:00:00Z")
    with pytest.raises(ValueError, match="order"):
        event(reviewed, chunks, "comment", at="2026-01-01T00:00:00Z")


@pytest.mark.parametrize("change", ["quote", "offset", "hash", "revision", "source", "inaudible", "correction"])
def test_exact_original_source_and_known_errors_required(pack, change):
    cards, chunks, _ = pack
    card = cards[0]
    if change == "quote":
        card["quote"] = "The specimen is BLUE."
    elif change == "offset":
        card["quote_start"] += 1
    elif change == "hash":
        card["source"]["chunk_sha256"] = "0" * 64
    elif change == "revision":
        card["source"]["revision"] = "3775734"
    elif change == "source":
        card["source"]["path"] = "fake"
    elif change == "inaudible":
        text = "[inaudible] was heard."
        card["source"]["text"] = text
        card["source"]["chunk_sha256"] = digest(text)
        card["source"]["corrections"] = []
        card["quote"], card["quote_start"] = "[inaudible]", 0
        chunks[card["source"]["chunk_id"]] = copy.deepcopy(card["source"])
    else:
        card["quote"] = "Wrong transcription."
        card["quote_start"] = card["source"]["text"].index(card["quote"])
    with pytest.raises(ValueError):
        validate_card(card, chunks)


def test_untrusted_or_changed_source_and_manifest_are_rejected(pack):
    cards, chunks, splits = pack
    manifest, pin = freeze_manifest(cards, chunks, splits, allow_ai_drafts=True)
    bad = copy.deepcopy(manifest)
    bad["allow_ai_drafts"] = False
    with pytest.raises(ValueError, match="hash"):
        derive_rows(cards, chunks, splits, bad, pin, task="lecture-check", purpose="pilot")
    cards[0]["checks"]["supported"]["claim"] = "Changed after freeze."
    with pytest.raises(ValueError, match="manifest content"):
        derive_rows(cards, chunks, splits, manifest, pin, task="lecture-check", purpose="pilot")
    cards[0] = example(1, "train")
    chunks["chunk1"]["repository"] = "https://other.invalid"
    with pytest.raises(ValueError, match="trusted"):
        derive_rows(cards, chunks, splits, manifest, pin, task="lecture-check", purpose="pilot")


def test_lecture_id_prompt_and_chunk_contamination_rejected(pack):
    cards, chunks, splits = pack
    original = copy.deepcopy(cards)
    cards[2]["split"] = "train"
    with pytest.raises(ValueError, match="lecture"):
        freeze_manifest(cards, chunks, splits, allow_ai_drafts=True)
    cards[:] = copy.deepcopy(original)
    cards[2]["id"] = cards[0]["id"].upper()
    with pytest.raises(ValueError, match="Duplicate card"):
        freeze_manifest(cards, chunks, splits, allow_ai_drafts=True)
    cards[:] = copy.deepcopy(original)
    cards[0]["checks"]["contradicted"]["claim"] = "  IT IS BLUE. "
    with pytest.raises(ValueError, match="Duplicate derived"):
        freeze_manifest(cards, chunks, splits, allow_ai_drafts=True)
    cards[:] = copy.deepcopy(original)
    cards[2]["source"]["text"] = cards[0]["source"]["text"]
    cards[2]["source"]["chunk_sha256"] = cards[0]["source"]["chunk_sha256"]
    cards[2]["source"]["corrections"] = copy.deepcopy(cards[0]["source"]["corrections"])
    chunks["chunk3"] = copy.deepcopy(cards[2]["source"])
    with pytest.raises(ValueError, match="chunk"):
        freeze_manifest(cards, chunks, splits, allow_ai_drafts=True)


def test_shared_source_file_can_contain_different_lectures(pack):
    cards, chunks, splits = pack
    for card in cards:
        card["source"]["path"] = "data/ask/chunks.jsonl"
        card["source"]["document_sha256"] = "b" * 64
        chunks[card["source"]["chunk_id"]] = copy.deepcopy(card["source"])
    freeze_manifest(cards, chunks, splits, allow_ai_drafts=True)


def test_rejected_cards_cannot_hide_collision(pack):
    cards, chunks, splits = pack
    cards[2] = event(cards[2], chunks, "reject")
    cards.append(copy.deepcopy(cards[2]))
    with pytest.raises(ValueError, match="Duplicate card"):
        freeze_manifest(cards, chunks, splits, allow_ai_drafts=True)


def test_missing_card_split_and_invalid_assignment_rejected(pack):
    cards, chunks, splits = pack
    with pytest.raises(ValueError, match="cover all three"):
        freeze_manifest(cards[:2], chunks, splits, allow_ai_drafts=True)
    splits["TEST101/lecture3"] = []
    with pytest.raises(ValueError, match="assignments"):
        freeze_manifest(cards, chunks, splits, allow_ai_drafts=True)


def test_invalid_fields_and_advisor_reference(pack):
    cards, chunks, _ = pack
    cards[0]["extra"] = "unexpected"
    with pytest.raises(ValueError, match="fields"):
        validate_card(cards[0], chunks)
    del cards[0]["extra"]
    cards[0]["advisor"]["answer"]["answer"] = "No quote or citation."
    with pytest.raises(ValueError, match="quote and citation"):
        validate_card(cards[0], chunks)
