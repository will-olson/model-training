"""Lecture-grouped pass rule for Stanford grounded jobs."""

from __future__ import annotations

import random
import re

_LECTURE = re.compile(r"^(.+?-l\d+)-c\d+--")


def lecture_id(row_id: str) -> str:
    match = _LECTURE.match(row_id)
    return match.group(1) if match else row_id.split("--", 1)[0]


def grouped_verdict(by_id: dict[str, list[int]], *, draws: int = 1000, seed: int = 42) -> dict:
    if not by_id:
        raise ValueError("Need held-out flags")
    groups: dict[str, list[tuple[int, int]]] = {}
    not_covered = []
    for row_id, pair in by_id.items():
        if len(pair) != 2 or set(pair) - {0, 1}:
            raise ValueError("Invalid paired flags")
        groups.setdefault(lecture_id(row_id), []).append((pair[0], pair[1]))
        if row_id.endswith("--not_covered"):
            not_covered.append(pair)
    n = len(by_id)
    baseline = sum(pair[0] for pair in by_id.values()) / n
    candidate = sum(pair[1] for pair in by_id.values()) / n
    gain = candidate - baseline
    lectures = [groups[key] for key in sorted(groups)]
    interval = None
    if len(lectures) >= 30:
        rng = random.Random(seed)
        samples = []
        for _ in range(draws):
            chosen = rng.choices(lectures, k=len(lectures))
            total = sum(len(group) for group in chosen)
            samples.append(sum(after - before for group in chosen for before, after in group) / total)
        samples.sort()
        interval = [samples[int(0.025 * (len(samples) - 1))], samples[int(0.975 * (len(samples) - 1))]]
    not_covered_ok = True
    not_covered_scores = None
    if not_covered:
        before = sum(pair[0] for pair in not_covered) / len(not_covered)
        after = sum(pair[1] for pair in not_covered) / len(not_covered)
        not_covered_scores = {"n": len(not_covered), "baseline": before, "candidate": after}
        not_covered_ok = after + 1e-12 >= before
    passed = (
        gain >= 0.10
        and interval is not None
        and interval[0] > 0
        and not_covered_ok
    )
    decision = "pass" if passed else "inconclusive"
    if gain < 0.10 or (interval is not None and interval[0] <= 0) or not not_covered_ok:
        if interval is not None and (gain < 0.10 or interval[0] <= 0 or not not_covered_ok):
            decision = "fail" if interval is not None else "inconclusive"
    if interval is None:
        decision = "inconclusive"
    return {
        "decision": decision,
        "gain": gain,
        "baseline": baseline,
        "candidate": candidate,
        "interval_95": interval,
        "lecture_count": len(lectures),
        "not_covered": not_covered_scores,
        "rule": "Pass only if gain is at least 10 points, the lecture-grouped 95% interval stays above zero, and not_covered accuracy does not drop.",
        "review_status": "ai_drafted_not_human_verified",
    }
