"""Offline, versioned Stanford card validation, review, and dataset derivation.

Public API (all inputs and return values are JSON-compatible Python objects):

* ``validate_card(card, chunks)`` validates a card against caller-supplied,
  independently loaded original chunks, returning None or raising ValueError.
* ``review_card(card, chunks, *, reviewer_id, action, at, comment, changes=None,
  expected_sha256)`` returns a new card; it never mutates the input. Actions are
  ``approve``, ``reject``, ``comment``, and ``edit``. Edit changes replace
  top-level ``checks``, ``advisor``, ``rubric``, or ``transcript_corrections``.
  Supply the hash of the card the editor saw. Pass the current persisted card;
  concurrent persistence still requires an atomic compare-and-swap by the caller.
* ``freeze_manifest(cards, chunks, lecture_splits, *, allow_ai_drafts=False)``
  returns a manifest and its SHA-256. The caller must persist the hash separately
  as the trust anchor. ``lecture_splits`` maps ``course/lecture`` to split.
* ``derive_rows(cards, chunks, lecture_splits, manifest, expected_sha256, *,
  task, purpose)`` verifies the entire frozen corpus before returning rows.
  ``purpose`` is ``pilot`` (train + selection mapped to train + eval) or
  ``locked`` (locked mapped to eval). ``rows_jsonl(rows)`` serializes them.

Cards have exactly these fields: version=1, id, course, lecture, split,
source, quote, quote_start, checks, advisor, rubric, transcript_corrections,
authorship, machine_review, review. IDs are ASCII slugs. Source has repository,
revision (full lowercase 40-hex git commit), path, document_sha256, chunk_id,
chunk_sha256, course, lecture, text, corrections. ``chunks`` maps chunk_id to the full source
object; offsets are Python Unicode code-point offsets into the original text.
Corrections are {start, end, note}; quote must not touch these ranges. Each
checks variant (supported, contradicted, not_covered) is {claim, rejected}.
Each advisor variant (answer, false_premise, not_covered) is {question, answer,
rejected}. The first two advisor answers must include the exact quote and the
literal citation ``course + " " + lecture``. Rubric is a nonempty list of
required points; transcript_corrections is a list of explanatory strings.
Authorship is {kind: "ai_drafted"|"human", author_id: str}. Machine review is
{status: "not_run"|"agree"|"disagree", reviewer: str, note: str}; an unrun
review uses empty reviewer/note. Review starts as {status: "draft", events: []}.

Caller-supplied source metadata, correction coverage, truth, authorship, and
reviews are not independently authenticated. A checksum, audit chain, or
second-model agreement does not prove correctness or independence. Never present
AI-drafted results as human verified. This module performs no file I/O.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import unicodedata
from datetime import datetime

_SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
_SHA = re.compile(r"[0-9a-f]{64}\Z")
_REV = re.compile(r"[0-9a-f]{40}\Z")
_SPLITS = {"train", "selection", "locked"}
_EDITABLE = {"checks", "advisor", "rubric", "transcript_corrections"}
_CHECKS = ("supported", "contradicted", "not_covered")
_ADVISOR = ("answer", "false_premise", "not_covered")


def _json(value):
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError, UnicodeError, RecursionError):
        raise ValueError("Invalid JSON-compatible value") from None


def _hash(value):
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def card_sha256(card):
    """Hash the complete card, including review history."""
    return _hash(card)


def _object(value, keys, label):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError(f"Invalid {label} fields")


def _text(value, label, *, empty=False):
    if not isinstance(value, str) or (not empty and not value.strip()) or len(value) > 32768:
        raise ValueError(f"Invalid {label}")
    try:
        value.encode("utf-8")
    except UnicodeError:
        raise ValueError(f"Invalid {label}") from None


def _slug(value, label):
    if not isinstance(value, str) or not _SLUG.fullmatch(value):
        raise ValueError(f"Invalid {label}")


def _list_text(value, label, *, nonempty=False):
    if not isinstance(value, list) or (nonempty and not value):
        raise ValueError(f"Invalid {label}")
    for item in value:
        _text(item, label)


def _content(card):
    return {key: copy.deepcopy(value) for key, value in card.items() if key != "review"}


def _event_hash(event):
    return _hash({key: value for key, value in event.items() if key != "event_sha256"})


def _timestamp(value):
    _text(value, "review timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError
    except ValueError:
        raise ValueError("Review timestamp must include a timezone") from None
    return parsed


def _validate_review(card):
    review = card["review"]
    _object(review, {"status", "events"}, "review")
    if not isinstance(review["events"], list):
        raise ValueError("Invalid review events")
    status, prev, last_at = "draft", None, None
    for event in review["events"]:
        _object(event, {"reviewer_id", "action", "at", "comment", "changes", "content_sha256",
                        "previous_event_sha256", "event_sha256"}, "review event")
        _text(event["reviewer_id"], "reviewer ID")
        _text(event["comment"], "review comment")
        at = _timestamp(event["at"])
        if last_at is not None and at < last_at:
            raise ValueError("Review events are out of order")
        last_at = at
        if event["action"] not in ("approve", "reject", "comment", "edit"):
            raise ValueError("Invalid review action")
        changes = event["changes"]
        if not isinstance(changes, dict) or set(changes) - _EDITABLE:
            raise ValueError("Invalid review changes")
        if (event["action"] == "edit") != bool(changes):
            raise ValueError("Only edits may contain changes")
        for change in changes.values():
            _object(change, {"before", "after"}, "review change")
            if change["before"] == change["after"]:
                raise ValueError("Review edit must change content")
        if not isinstance(event["content_sha256"], str) or not _SHA.fullmatch(event["content_sha256"]):
            raise ValueError("Invalid reviewed content hash")
        if event["previous_event_sha256"] != prev or event["event_sha256"] != _event_hash(event):
            raise ValueError("Broken review audit chain")
        prev = event["event_sha256"]
        if event["action"] in {"approve", "reject", "edit"}:
            status = {"approve": "approved", "reject": "rejected", "edit": "draft"}[event["action"]]
    if review["status"] != status:
        raise ValueError("Review status does not match audit trail")
    content = _content(card)
    for event in reversed(review["events"]):
        if _hash(content) != event["content_sha256"]:
            raise ValueError("Card content changed outside the review history")
        for key, change in event["changes"].items():
            if content[key] != change["after"]:
                raise ValueError("Review edit does not match card")
            content[key] = copy.deepcopy(change["before"])


def validate_card(card, chunks):
    """Validate a version-1 card and exact original chunk; raise ValueError."""
    _object(card, {"version", "id", "course", "lecture", "split", "source", "quote", "quote_start",
                   "checks", "advisor", "rubric", "transcript_corrections", "authorship",
                   "machine_review", "review"}, "card")
    if type(card["version"]) is not int or card["version"] != 1:
        raise ValueError("Unsupported card version")
    for key in ("id", "course", "lecture"):
        _slug(card[key], key)
    if not isinstance(card["split"], str) or card["split"] not in _SPLITS:
        raise ValueError("Invalid split")
    source = card["source"]
    _object(source, {"repository", "revision", "path", "document_sha256", "chunk_id",
                     "chunk_sha256", "course", "lecture", "text", "corrections"}, "source")
    for key in ("repository", "path", "text"):
        _text(source[key], f"source {key}")
    _slug(source["chunk_id"], "chunk ID")
    if source["course"] != card["course"] or source["lecture"] != card["lecture"]:
        raise ValueError("Source lecture does not match card")
    if not isinstance(source["revision"], str) or not _REV.fullmatch(source["revision"]):
        raise ValueError("Source revision must be a full git commit")
    for key in ("document_sha256", "chunk_sha256"):
        if not isinstance(source[key], str) or not _SHA.fullmatch(source[key]):
            raise ValueError(f"Invalid source {key}")
    if hashlib.sha256(source["text"].encode("utf-8")).hexdigest() != source["chunk_sha256"]:
        raise ValueError("Chunk hash mismatch")
    if not isinstance(chunks, dict) or chunks.get(source["chunk_id"]) != source:
        raise ValueError("Card source differs from trusted original chunk")
    quote, start = card["quote"], card["quote_start"]
    _text(quote, "quote")
    if type(start) is not int or start < 0 or source["text"][start:start + len(quote)] != quote:
        raise ValueError("Quote is not an exact original substring at its offset")
    if "[inaudible]" in quote.casefold():
        raise ValueError("Quote contains an inaudible marker")
    if not isinstance(source["corrections"], list):
        raise ValueError("Invalid corrections")
    for correction in source["corrections"]:
        _object(correction, {"start", "end", "note"}, "correction")
        a, b = correction["start"], correction["end"]
        if type(a) is not int or type(b) is not int or not 0 <= a < b <= len(source["text"]):
            raise ValueError("Invalid correction span")
        _text(correction["note"], "correction note")
        if start < b and a < start + len(quote):
            raise ValueError("Quote overlaps a known transcript error")
    _object(card["checks"], _CHECKS, "check examples")
    _object(card["advisor"], _ADVISOR, "advisor examples")
    for example in card["checks"].values():
        _object(example, {"claim", "rejected"}, "check example")
        _text(example["claim"], "claim")
        _text(example["rejected"], "rejected answer")
    for variant, example in card["advisor"].items():
        _object(example, {"question", "answer", "rejected"}, "advisor example")
        for key in ("question", "answer", "rejected"):
            _text(example[key], f"advisor {key}")
        if example["answer"] == example["rejected"]:
            raise ValueError("Advisor rejected answer equals reference")
        if variant != "not_covered" and (quote not in example["answer"] or
                                          f'{card["course"]} {card["lecture"]}' not in example["answer"]):
            raise ValueError("Advisor answer must contain quote and citation")
    _list_text(card["rubric"], "rubric", nonempty=True)
    _list_text(card["transcript_corrections"], "transcript corrections")
    _object(card["authorship"], {"kind", "author_id"}, "authorship")
    if card["authorship"]["kind"] not in ("ai_drafted", "human"):
        raise ValueError("Invalid authorship")
    _text(card["authorship"]["author_id"], "author ID")
    machine = card["machine_review"]
    _object(machine, {"status", "reviewer", "note"}, "machine review")
    if machine["status"] not in ("not_run", "agree", "disagree"):
        raise ValueError("Invalid machine review status")
    _text(machine["reviewer"], "machine reviewer", empty=True)
    _text(machine["note"], "machine review note", empty=True)
    if machine["status"] == "not_run":
        if machine["reviewer"] or machine["note"]:
            raise ValueError("Unrun machine review cannot have feedback")
    elif not machine["reviewer"].strip() or not machine["note"].strip():
        raise ValueError("Machine review requires reviewer and note")
    _validate_review(card)


def review_card(card, chunks, *, reviewer_id, action, at, comment, expected_sha256, changes=None):
    """Return a reviewed copy, rejecting a hash mismatch on the supplied current card."""
    validate_card(card, chunks)
    if expected_sha256 != card_sha256(card):
        raise ValueError("Stale card: review was not applied")
    _text(reviewer_id, "reviewer ID")
    _text(comment, "review comment")
    _timestamp(at)
    if action not in ("approve", "reject", "comment", "edit"):
        raise ValueError("Invalid review action")
    if changes is None:
        changes = {}
    if not isinstance(changes, dict) or set(changes) - _EDITABLE or ((action == "edit") != bool(changes)):
        raise ValueError("Invalid review changes")
    result = copy.deepcopy(card)
    audit_changes = {}
    for key, value in changes.items():
        if result[key] == value:
            raise ValueError("Review edit must change content")
        audit_changes[key] = {"before": copy.deepcopy(result[key]), "after": copy.deepcopy(value)}
        result[key] = copy.deepcopy(value)
    events = result["review"]["events"]
    event = {"reviewer_id": reviewer_id, "action": action, "at": at, "comment": comment,
             "changes": audit_changes, "content_sha256": _hash(_content(result)),
             "previous_event_sha256": events[-1]["event_sha256"] if events else None}
    event["event_sha256"] = _event_hash(event)
    events.append(event)
    if action in {"approve", "reject", "edit"}:
        result["review"]["status"] = {"approve": "approved", "reject": "rejected", "edit": "draft"}[action]
    validate_card(result, chunks)
    return result


def _key(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _rows(card, task):
    course, lecture, excerpt = card["course"], card["lecture"], card["source"]["text"]
    citation = f"{course} {lecture}"
    rows = []
    variants = _CHECKS if task == "lecture-check" else _ADVISOR
    for variant in variants:
        entry = card["checks"][variant] if task == "lecture-check" else card["advisor"][variant]
        question = entry["claim"] if task == "lecture-check" else entry["question"]
        if task == "lecture-check":
            instruction = (
                "Classify the claim as supported, contradicted, or not_covered. "
                "Return JSON with verdict, quote and citation."
            )
            quote = "" if variant == "not_covered" else card["quote"]
            target = _json({"verdict": variant, "quote": quote, "citation": citation})
            kind = "check"
            required_terms = []
        else:
            instruction = (
                "Answer the question using the excerpt. Correct false premises, "
                "quote and cite the lecture when covered. Return JSON with answer, quote and citation."
            )
            quote = "" if variant == "not_covered" else card["quote"]
            target = _json({"answer": entry["answer"], "quote": quote, "citation": citation})
            kind = "advisor"
            required_terms = [] if variant == "not_covered" else [
                term for term in card["rubric"] if term.casefold() in entry["answer"].casefold()
            ][:8]
        prompt = f"{instruction}\n\nLecture: {citation}\nExcerpt:\n{excerpt}\n\n" + (
            f"Claim: {question}" if task == "lecture-check" else f"Question: {question}")
        if entry["rejected"] == target:
            raise ValueError("Rejected answer equals target")
        rows.append({
            "id": f'{card["id"]}--{task}--{variant}',
            "split": card["split"],
            "prompt": prompt,
            "target": target,
            "context": _json({
                "excerpt": excerpt,
                "citation": citation,
                "kind": kind,
                "required_terms": required_terms,
            }),
        })
    return rows


def _prepare(cards, chunks, lecture_splits, allow_ai_drafts):
    if not isinstance(cards, list) or not cards:
        raise ValueError("Cards must be a nonempty list")
    if (not isinstance(lecture_splits, dict) or not lecture_splits or
            any(not isinstance(value, str) or value not in _SPLITS for value in lecture_splits.values()) or
            set(lecture_splits.values()) != _SPLITS):
        raise ValueError("Lecture assignments must include all three splits")
    for lecture, split in lecture_splits.items():
        if not isinstance(lecture, str) or len(lecture.split("/")) != 2:
            raise ValueError("Invalid lecture assignment")
        for part in lecture.split("/"):
            _slug(part, "lecture assignment")
        if split not in _SPLITS:
            raise ValueError("Invalid lecture split")
    ids, prompts, row_ids, chunk_splits = set(), set(), set(), {}
    seen_splits = set()
    all_rows = []
    for card in cards:
        validate_card(card, chunks)
        lecture = f'{card["course"]}/{card["lecture"]}'
        if lecture_splits.get(lecture) != card["split"]:
            raise ValueError("Card lecture conflicts with frozen split")
        seen_splits.add(card["split"])
        key = _key(card["id"])
        if key in ids:
            raise ValueError("Duplicate card ID")
        ids.add(key)
        chunk_hash = card["source"]["chunk_sha256"]
        if chunk_hash in chunk_splits and chunk_splits[chunk_hash] != card["split"]:
            raise ValueError("Identical chunk occurs across splits")
        chunk_splits[chunk_hash] = card["split"]
        for task in ("lecture-check", "lecture-advisor"):
            for row in _rows(card, task):
                row_key, prompt_key = _key(row["id"]), _key(row["prompt"])
                if row_key in row_ids or prompt_key in prompts:
                    raise ValueError("Duplicate derived ID or prompt")
                row_ids.add(row_key)
                prompts.add(prompt_key)
                state = card["review"]["status"]
                if state == "approved" or (state == "draft" and allow_ai_drafts and
                                            card["authorship"]["kind"] == "ai_drafted"):
                    all_rows.append((task, row))
    if seen_splits != _SPLITS:
        raise ValueError("Cards must cover all three splits")
    return sorted(all_rows, key=lambda pair: (pair[0], pair[1]["id"]))


def freeze_manifest(cards, chunks, lecture_splits, *, allow_ai_drafts=False):
    """Freeze card, source, split, review and derived-row content; return (manifest, hash)."""
    if type(allow_ai_drafts) is not bool:
        raise ValueError("allow_ai_drafts must be boolean")
    rows = _prepare(cards, chunks, lecture_splits, allow_ai_drafts)
    manifest = {"version": 1, "allow_ai_drafts": allow_ai_drafts,
                "lecture_splits": copy.deepcopy(lecture_splits),
                "cards": {card["id"]: {"sha256": card_sha256(card),
                                        "authorship": copy.deepcopy(card["authorship"]),
                                        "review_status": card["review"]["status"],
                                        "machine_review_status": card["machine_review"]["status"]}
                          for card in cards},
                "chunks": {card["source"]["chunk_id"]: _hash(chunks[card["source"]["chunk_id"]]) for card in cards},
                "rows_sha256": _hash(rows)}
    return manifest, _hash(manifest)


def derive_rows(cards, chunks, lecture_splits, manifest, expected_sha256, *, task, purpose):
    """Verify a caller-pinned manifest, then derive pilot or locked rows."""
    if task not in ("lecture-check", "lecture-advisor") or purpose not in ("pilot", "locked"):
        raise ValueError("Invalid task or purpose")
    if not isinstance(expected_sha256, str) or not _SHA.fullmatch(expected_sha256) or _hash(manifest) != expected_sha256:
        raise ValueError("Manifest hash mismatch")
    _object(manifest, {"version", "allow_ai_drafts", "lecture_splits", "cards", "chunks", "rows_sha256"}, "manifest")
    if type(manifest["version"]) is not int or manifest["version"] != 1:
        raise ValueError("Unsupported manifest version")
    actual, _ = freeze_manifest(cards, chunks, lecture_splits, allow_ai_drafts=manifest["allow_ai_drafts"])
    if actual != manifest:
        raise ValueError("Frozen manifest content mismatch")
    rows = _prepare(cards, chunks, lecture_splits, manifest["allow_ai_drafts"])
    result = []
    for row_task, row in rows:
        if row_task != task or (purpose == "pilot" and row["split"] == "locked") or (
                purpose == "locked" and row["split"] != "locked"):
            continue
        item = copy.deepcopy(row)
        item["split"] = "train" if row["split"] == "train" else "eval"
        result.append(item)
    return result


def rows_jsonl(rows):
    """Serialize rows deterministically as UTF-8-ready JSONL text."""
    if not isinstance(rows, list):
        raise ValueError("Rows must be a list")
    return "".join(_json(row) + "\n" for row in rows)
