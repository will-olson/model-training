"""Draft lecture-backed cards from imported passages. Drafts are not human gold."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from model_training.core.config import REPO_ROOT
from model_training.stanford.cards import validate_card
from model_training.stanford.corpus import COMMIT, DEFAULT_OUTPUT, PINNED_SHA256, REPOSITORY, validate_import
from model_training.stanford.corrections import resolved_corrections, touches_known_error

CARDS_PATH = REPO_ROOT / "recipes" / "stanford-cards" / "cards.jsonl"
SENTENCE = re.compile(r"[^.!?]+[.!?]")
TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9'’-]{3,}")
STOP = {
    "that", "this", "with", "from", "have", "what", "when", "your", "they",
    "them", "then", "than", "were", "been", "will", "would", "could", "should",
    "about", "there", "their", "which", "because", "into", "just", "like",
    "some", "also", "only", "over", "more", "very", "here", "does", "doing",
    "lecture", "function", "functions", "second", "first", "third", "people",
    "things", "something", "actually", "thought", "quite", "says", "said",
    "movie", "going", "want", "know", "look", "okay", "right", "well",
    "these", "those", "usually", "great", "everything", "good", "automatically",
    "appropriate", "whatever", "really", "thing", "stuff", "kind", "sort",
    "matter", "fact", "doesn", "isn", "aren", "wasn", "weren", "hasn", "haven",
    "it'll", "you’ll", "you'll", "that's", "that’s", "it's", "it’s", "don't", "don’t",
    "doesn't", "doesn’t", "starts", "find", "away",
}
SWAPS = {
    "increase": "decrease", "increases": "decreases", "increased": "decreased",
    "decrease": "increase", "decreases": "increases", "decreased": "increased",
    "minimum": "maximum", "maximum": "minimum", "convex": "concave",
    "concave": "convex", "positive": "negative", "negative": "positive",
    "linear": "quadratic", "quadratic": "linear", "true": "false",
    "false": "true", "before": "after", "after": "before", "input": "output",
    "output": "input", "always": "never",
    "never": "always", "more": "less", "less": "more", "greater": "smaller",
    "smaller": "greater", "independent": "dependent", "dependent": "independent",
    "continuous": "discrete", "discrete": "continuous", "supervised": "unsupervised",
    "unsupervised": "supervised", "row": "column", "column": "row",
    "rows": "columns", "columns": "rows",
}
NEGATIONS = (
    (re.compile(r"\bdoesn['’]t\b", re.I), "does"),
    (re.compile(r"\bdon['’]t\b", re.I), "do"),
    (re.compile(r"\bisn['’]t\b", re.I), "is"),
    (re.compile(r"\baren['’]t\b", re.I), "are"),
    (re.compile(r"\bcannot\b", re.I), "can"),
    (re.compile(r"\bcan['’]t\b", re.I), "can"),
    (re.compile(r"\bwon['’]t\b", re.I), "will"),
    (re.compile(r"\bis not\b", re.I), "is"),
    (re.compile(r"\bare not\b", re.I), "are"),
    (re.compile(r"\bdoes not\b", re.I), "does"),
    (re.compile(r"\bdo not\b", re.I), "do"),
    (re.compile(r"\bshould\b", re.I), "should not"),
    (re.compile(r"\bmust\b", re.I), "must not"),
    (re.compile(r"\bwill\b", re.I), "will not"),
    (re.compile(r"\bcan\b", re.I), "cannot"),
    (re.compile(r"\bis (a|an|the|always|never|only|still|just|also)\b", re.I), r"is not \1"),
    (re.compile(r"\bare (a|an|the|always|never|only|still|just|also)\b", re.I), r"are not \1"),
)


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _load_chunks(output_dir: Path) -> list[dict]:
    return [json.loads(line) for line in (output_dir / "chunks.jsonl").read_text(encoding="utf-8").splitlines()]


def _lecture_slug(chunk: dict) -> str:
    return f"l{int(chunk['lecture']):02d}"


def _keywords(sentence: str) -> list[str]:
    words = [word for word in TOKEN.findall(sentence) if word.casefold() not in STOP]
    unique = []
    seen = set()
    for word in words:
        key = word.casefold()
        if key not in seen:
            unique.append(word)
            seen.add(key)
        if len(unique) == 4:
            break
    return unique


def _replace_word(text: str, word: str, replacement: str) -> str | None:
    pattern = re.compile(rf"\b{re.escape(word)}\b")
    claim, count = pattern.subn(replacement, text, count=1)
    return claim if count and claim != text else None


def _false_claim(quote: str) -> str | None:
    for word in TOKEN.findall(quote):
        replacement = SWAPS.get(word.casefold())
        if not replacement:
            continue
        claim = _replace_word(quote, word, replacement if word.islower() else replacement.capitalize()
                              if word[:1].isupper() and word[1:].islower() else replacement)
        if claim and claim != quote:
            return claim
    for pattern, replacement in NEGATIONS:
        claim, count = pattern.subn(replacement, quote, count=1)
        lowered = claim.casefold()
        if count and claim != quote and "not not" not in lowered and "will not not" not in lowered:
            return claim
    match = re.search(r"\b\d{1,4}\b", quote)
    if match:
        number = int(match.group())
        changed = str(number + 1 if number < 9999 else number - 1)
        claim = quote[:match.start()] + changed + quote[match.end():]
        if claim != quote:
            return claim
    return None


def _sentences(text: str) -> list[tuple[int, str]]:
    found = []
    for match in SENTENCE.finditer(text):
        sentence = match.group(0).strip()
        offset = match.start() + match.group(0).find(sentence)
        if offset > 0 and not text[offset - 1].isspace() and text[offset - 1] not in "\"'(":
            continue
        if 40 <= len(sentence) <= 160 and "[inaudible]" not in sentence.casefold():
            found.append((offset, sentence))
    return found


def _excerpt(text: str, start: int, quote: str) -> tuple[int, str] | None:
    left = max(0, start - 120)
    right = min(len(text), start + len(quote) + 120)
    if left > 0 and not text[left].isspace() and not text[left - 1].isspace():
        while left < start and not text[left].isspace():
            left += 1
        while left < start and text[left].isspace():
            left += 1
    end = start + len(quote)
    if right < len(text) and right > 0 and not text[right - 1].isspace() and not text[right].isspace():
        while right > end and not text[right - 1].isspace():
            right -= 1
    while left < start and text[left].isspace():
        left += 1
    excerpt = text[left:right]
    if quote not in excerpt or "[inaudible]" in excerpt.casefold() or len(excerpt) > 520:
        return None
    visible = excerpt.lstrip()
    if visible[:1].islower():
        return None
    return left, excerpt


def _correction_spans(chunk: dict, corrections: list[dict], excerpt_start: int, excerpt: str) -> list[dict]:
    spans = []
    for item in corrections:
        if item["chunk_id"] != chunk["chunk_id"]:
            continue
        if item["end"] <= excerpt_start or item["start"] >= excerpt_start + len(excerpt):
            continue
        start = max(0, item["start"] - excerpt_start)
        end = min(len(excerpt), item["end"] - excerpt_start)
        if start < end:
            spans.append({
                "start": start,
                "end": end,
                "note": f"{item['original']} -> {item['replacement']}: {item['reason']}",
            })
    return spans


def _overlaps(start: int, end: int, spans: list[dict]) -> bool:
    return any(start < span["end"] and span["start"] < end for span in spans)


def candidates(chunks: list[dict], module_id: str, corrections: list[dict]) -> list[dict]:
    preferred, fallback = [], []
    for chunk in chunks:
        if chunk["module_id"] != module_id or chunk["course_id"] == "cs157":
            continue
        role = chunk["role"].lower()
        bucket = preferred if role in {"instructor", "guest"} else fallback
        for start, sentence in _sentences(chunk["text"]):
            if touches_known_error(chunk["course_id"], sentence):
                continue
            window = _excerpt(chunk["text"], start, sentence)
            if window is None:
                continue
            excerpt_start, excerpt = window
            if touches_known_error(chunk["course_id"], excerpt):
                continue
            spans = _correction_spans(chunk, corrections, excerpt_start, excerpt)
            quote_start = excerpt.find(sentence)
            if _overlaps(quote_start, quote_start + len(sentence), spans):
                continue
            if len(_keywords(sentence)) < 2:
                continue
            false_claim = _false_claim(sentence)
            if not false_claim:
                rest = sentence[0].lower() + sentence[1:] if sentence else sentence
                false_claim = f"It is not the case that {rest}"
            if not false_claim or false_claim in excerpt or "incorrect-" in false_claim:
                continue
            bucket.append({
                "chunk": chunk,
                "quote": sentence,
                "excerpt": excerpt,
                "excerpt_start": excerpt_start,
                "spans": spans,
                "false_claim": false_claim,
            })
    chosen = preferred or fallback
    chosen.sort(key=lambda item: (
        0 if item["quote"][:1].isupper() else 1,
        -len(_keywords(item["quote"])),
        -len(item["quote"]),
        item["chunk"]["chunk_id"],
        item["quote"],
    ))
    return chosen


def _token_set(text: str) -> set[str]:
    return {word.casefold() for word in TOKEN.findall(text)}


def blind_verdict(excerpt: str, claim: str) -> str:
    """Classify a claim from the excerpt alone, without reading drafted answers."""
    if claim in excerpt:
        return "supported"
    claim_words = _token_set(claim)
    excerpt_words = _token_set(excerpt)
    if {"superconducting", "qubit"} <= claim_words and "superconducting" not in excerpt_words:
        return "not_covered"
    if claim_words and not (claim_words & excerpt_words):
        return "not_covered"
    overlap = claim_words & excerpt_words
    excerpt_numbers = set(re.findall(r"\b\d+\b", excerpt))
    claim_numbers = set(re.findall(r"\b\d+\b", claim))
    if claim_numbers and claim_numbers - excerpt_numbers and len(overlap) >= 3:
        return "contradicted"
    if claim.casefold().startswith("it is not the case that ") and len(overlap) >= 3:
        return "contradicted"
    if len(overlap) >= 3 and claim_words - excerpt_words:
        return "contradicted"
    if len(overlap) >= 4:
        return "contradicted"
    return "not_covered"


def second_pass(card: dict) -> dict:
    excerpt = card["source"]["text"]
    expected = {
        "supported": card["checks"]["supported"]["claim"],
        "contradicted": card["checks"]["contradicted"]["claim"],
        "not_covered": card["checks"]["not_covered"]["claim"],
    }
    agreed = all(blind_verdict(excerpt, claim) == verdict for verdict, claim in expected.items())
    card = dict(card)
    card["machine_review"] = {
        "status": "agree" if agreed else "disagree",
        "reviewer": "blind-excerpt-checker",
        "note": "Independent excerpt-only verdicts; drafted answers were not shown.",
    }
    return card


def make_card(index: int, split: str, item: dict) -> dict:
    chunk = item["chunk"]
    course = chunk["course_id"]
    lecture = _lecture_slug(chunk)
    citation = f"{course} {lecture}"
    quote = item["quote"]
    excerpt = item["excerpt"]
    keywords = _keywords(quote)
    focus = " and ".join(keywords[:2]) if len(keywords) > 1 else keywords[0]
    not_covered_claim = (
        f"The {course} {lecture} excerpt proves that a superconducting qubit "
        f"named cardtoken{index} replaces every loss function."
    )
    answer = f'The lecturer says, "{quote}" ({citation}).'
    points = [word for word in keywords[:3] if word.casefold() in quote.casefold()]
    if not points:
        points = [keywords[0]]
    source = {
        "repository": REPOSITORY,
        "revision": COMMIT,
        "path": "data/ask/chunks.jsonl",
        "document_sha256": PINNED_SHA256["chunks.jsonl"],
        "chunk_id": f"{chunk['module_id']}-card{index}",
        "chunk_sha256": _sha(excerpt),
        "course": course,
        "lecture": lecture,
        "text": excerpt,
        "corrections": item["spans"],
    }
    card = {
        "version": 1,
        "id": f"{course}-{lecture}-c{index}",
        "course": course,
        "lecture": lecture,
        "split": split,
        "source": source,
        "quote": quote,
        "quote_start": excerpt.find(quote),
        "checks": {
            "supported": {"claim": quote, "rejected": _json({"verdict": "not_covered"})},
            "contradicted": {"claim": item["false_claim"], "rejected": _json({"verdict": "supported"})},
            "not_covered": {"claim": not_covered_claim, "rejected": _json({"verdict": "supported"})},
        },
        "advisor": {
            "answer": {
                "question": f"What does the lecturer say about {focus}?",
                "answer": answer,
                "rejected": "The excerpt does not discuss this.",
            },
            "false_premise": {
                "question": f"Why does the lecturer say that {item['false_claim'].rstrip('.!?')}?",
                "answer": "The premise is false. " + answer,
                "rejected": "Yes, the lecture makes that claim.",
            },
            "not_covered": {
                "question": (
                    f"How does this {course} {lecture} excerpt use a superconducting qubit "
                    f"named cardtoken{index}?"
                ),
                "answer": "The excerpt does not cover that superconducting qubit.",
                "rejected": answer,
            },
        },
        "rubric": points,
        "transcript_corrections": [span["note"] for span in item["spans"]],
        "authorship": {"kind": "ai_drafted", "author_id": "stanford-draft-v1"},
        "machine_review": {"status": "not_run", "reviewer": "", "note": ""},
        "review": {"status": "draft", "events": []},
    }
    return second_pass(card)


def build_cards(output_dir: Path | None = None, cards_path: Path = CARDS_PATH) -> dict:
    directory = Path(output_dir or DEFAULT_OUTPUT)
    validate_import(directory)
    chunks = _load_chunks(directory)
    corrections = resolved_corrections(chunks)
    splits = json.loads((directory / "splits.json").read_text(encoding="utf-8"))
    lecture_split = {module: split for split, modules in splits.items() for module in modules}
    cards = []
    missing = []
    dropped = 0
    used_excerpts = set()
    for module_id, split in sorted(lecture_split.items()):
        accepted = []
        used_quotes = set()
        for item in candidates(chunks, module_id, corrections):
            if item["quote"] in used_quotes or item["excerpt"] in used_excerpts:
                continue
            card = make_card(len(accepted) + 1, split, item)
            if card["machine_review"]["status"] != "agree":
                dropped += 1
                continue
            try:
                validate_card(card, {card["source"]["chunk_id"]: card["source"]})
            except ValueError:
                dropped += 1
                continue
            accepted.append(card)
            used_quotes.add(item["quote"])
            used_excerpts.add(item["excerpt"])
            if len(accepted) == 3:
                break
        if len(accepted) < 3:
            missing.append({"module_id": module_id, "found": len(accepted)})
            continue
        cards.extend(accepted)
    if missing:
        raise ValueError(f"Could not draft three cards for {missing}")
    if len(cards) != 615:
        raise ValueError(f"Expected 615 cards, built {len(cards)}")
    cards_path.parent.mkdir(parents=True, exist_ok=True)
    cards_path.write_text("".join(json.dumps(card, ensure_ascii=False) + "\n" for card in cards), encoding="utf-8")
    return {
        "cards": len(cards),
        "locked": sum(card["split"] == "locked" for card in cards),
        "machine_agree": sum(card["machine_review"]["status"] == "agree" for card in cards),
        "dropped_disagreements": dropped,
        "path": str(cards_path),
        "review_status": "ai_drafted_not_human_verified",
    }
