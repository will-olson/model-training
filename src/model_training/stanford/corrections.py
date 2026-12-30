"""Known transcript errors recorded as annotations, never applied to source text."""

from __future__ import annotations

from typing import Any, Iterable

# Phrase-level errors. Each original must appear verbatim in the named chunk
# or, when chunk_id is omitted, in every matching course passage.
KNOWN_CORRECTIONS = (
    {
        "chunk_id": "stanford-ee364a-l05__c015",
        "original": "(x)T(y – x) = 0",
        "replacement": "(x)T(y – x) >= 0",
        "reason": "Convex optimality requires a supporting inequality, not equality.",
        "evidence": "Boyd EE364A lecture notes: grad f(x)^T (y-x) >= 0 for feasible y.",
    },
    {
        "chunk_id": "stanford-cs223a-l05__c029",
        "original": "risk point",
        "replacement": "wrist point",
        "reason": "Robotics lectures refer to the wrist point, not a risk point.",
        "evidence": "CS223A Denavit-Hartenberg wrist-frame discussion.",
    },
    {
        "chunk_id": "stanford-cs223a-l06__c010",
        "original": "risk point",
        "replacement": "wrist point",
        "reason": "Robotics lectures refer to the wrist point, not a risk point.",
        "evidence": "CS223A Jacobian discussion of the wrist point.",
    },
)

# EE261 speech-to-text often writes "interval" for "integral". These phrases
# are the clearest mathematical mistranscriptions, not ordinary time intervals.
EE261_INTEGRAL_PHRASES = (
    ("the interval of the function", "the integral of the function"),
    ("the interval for minus infinity to infinity", "the integral from minus infinity to infinity"),
    ("the interval of the sum", "the integral of the sum"),
    ("the sum of the interval", "the sum of the integral"),
    ("the interval of the square", "the integral of the square"),
    ("that interval for a finite sum", "that integral for a finite sum"),
    ("the interval from zero to one, e to the", "the integral from zero to one, e to the"),
    ("the interval from zero to one, E to the", "the integral from zero to one, E to the"),
)


def resolved_corrections(chunks: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return import-ready correction records with exact offsets."""
    index = {chunk["chunk_id"]: chunk for chunk in chunks}
    records: list[dict[str, Any]] = []
    for item in KNOWN_CORRECTIONS:
        chunk = index.get(item["chunk_id"])
        if chunk is None:
            continue
        start = chunk["text"].find(item["original"])
        if start < 0:
            continue
        records.append({
            "chunk_id": item["chunk_id"],
            "start": start,
            "end": start + len(item["original"]),
            "original": item["original"],
            "replacement": item["replacement"],
            "reason": item["reason"],
            "evidence": item["evidence"],
        })
    for chunk in index.values():
        if chunk.get("course_id") != "ee261":
            continue
        text = chunk["text"]
        for original, replacement in EE261_INTEGRAL_PHRASES:
            start = 0
            while True:
                found = text.find(original, start)
                if found < 0:
                    break
                records.append({
                    "chunk_id": chunk["chunk_id"],
                    "start": found,
                    "end": found + len(original),
                    "original": original,
                    "replacement": replacement,
                    "reason": "Speech-to-text often writes interval for integral in EE261.",
                    "evidence": "Fourier lectures use integrals of functions and transforms.",
                })
                start = found + len(original)
    unique = {(row["chunk_id"], row["start"], row["end"]): row for row in records}
    return [unique[key] for key in sorted(unique)]


def touches_known_error(course_id: str, text: str) -> bool:
    """Reject draft quotes that still contain a recorded transcription error."""
    lowered = text.casefold()
    if course_id == "cs223a" and "risk point" in lowered:
        return True
    if course_id == "ee364a" and "(x)t(y – x) = 0" in lowered:
        return True
    if course_id == "ee261" and "interval" in lowered:
        return True
    return False
