"""Strong keyword, retrieval, and wording-normalized baselines for policy-judgment families.

These baselines know the policy rules and a cue list drawn from train-style wording.
They do not load the challenge paraphrase bank. Wording normalization folds case,
punctuation, and number words before the same extractor runs.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Callable

from generators.gold_core.policy_families import (
    DECISION_TARGET,
    solve_access,
    solve_insurance,
    solve_refund,
)
from generators.gold_core.shortcuts import eval_nn_ngram3

NUM = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "eight": 8, "ten": 10,
    "fifteen": 15, "sixteen": 16, "twenty-eight": 28, "twenty-nine": 29,
    "thirty-five": 35, "forty": 40, "fifty": 50, "seventy": 70, "one hundred": 100,
}


def normalize_wording(text: str) -> str:
    p = text.lower()
    p = p.replace("—", " ").replace("–", " ")
    p = re.sub(r"[^a-z0-9.\s-]", " ", p)
    for phrase, n in sorted(NUM.items(), key=lambda kv: -len(kv[0])):
        p = re.sub(r"\b" + re.escape(phrase) + r"\b", str(n), p)
    p = re.sub(r"\s+", " ", p).strip()
    return p


def _has(text: str, cues: list[str]) -> bool:
    return any(c in text for c in cues)


def _first_int(text: str, patterns: list[str]) -> int | None:
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            return int(m.group(1))
    return None


def extract_refund(text: str) -> dict[str, Any]:
    reason = "changed_mind"
    if _has(text, ["stolen", "took the card", "without permission", "denies making", "fraud"]):
        reason = "fraud"
    elif _has(text, ["twice", "identical", "collected twice", "duplicate", "billed twice"]):
        reason = "duplicate"
    elif _has(text, ["never arrived", "missing", "no package", "not received"]):
        reason = "not_received"
    elif _has(text, ["cracked", "stopped working", "broken", "unusable", "defective"]):
        reason = "defective"
    # desk finding overrides an earlier customer claim when present
    if "desk finding is different" in text:
        tail = text.split("desk finding is different", 1)[1]
        if _has(tail, ["stolen", "took the card", "without permission", "denies making", "stranger", "not theirs"]):
            reason = "fraud"
        elif _has(tail, ["twice", "identical", "collected twice", "two separate", "pair of matching", "duplicate"]):
            reason = "duplicate"
        elif _has(tail, ["never arrived", "missing", "no package", "still absent", "nothing from that order"]):
            reason = "not_received"
        elif _has(tail, ["cracked", "stopped working", "broken", "unusable", "damaged", "failed as soon"]):
            reason = "defective"
        elif _has(tail, ["no longer", "changed plans", "unwind", "return an unused"]):
            reason = "changed_mind"
    tier = "vip" if _has(text, ["priority relationship", "vip"]) else "standard"
    already = _has(text, ["already paid back", "already closed"])
    fulfilled = _has(text, ["handed over", "delivery was confirmed"]) and "no handoff" not in text and "no carrier" not in text
    days = _first_int(text, [r"(\d+) days after", r"(\d+) days since", r"landed (\d+) days"])
    prior = _first_int(text, [r"earlier paybacks on this buyer: (\d+)", r"previous paybacks recorded: (\d+)"])
    amount = 0
    m = re.search(r"(\d+\.\d{2})", text)
    if m:
        amount = int(round(float(m.group(1)) * 100))
    return {
        "reason": reason,
        "tier": tier,
        "already_refunded": already,
        "fulfilled": fulfilled,
        "days": 0 if days is None else days,
        "prior_refunds": 0 if prior is None else prior,
        "amount_minor": amount,
        "rendered_facts": [],
    }


def extract_access(text: str) -> dict[str, Any]:
    if _has(text, ["contractor"]):
        employment = "contractor"
    elif _has(text, ["vendor"]):
        employment = "vendor"
    else:
        employment = "employee"
    if _has(text, ["restricted"]):
        resource = "restricted"
    elif _has(text, ["confidential"]):
        resource = "confidential"
    elif _has(text, ["open to anyone", "resource is public", "system is public"]):
        resource = "public"
    else:
        resource = "internal"
    terminated = _has(text, ["terminated", "left the company"])
    manager = _has(text, ["manager approval is recorded", "manager has approved"]) and not _has(text, ["not recorded", "has not approved"])
    mfa = _has(text, ["enrollment is complete", "factor is enrolled"]) and not _has(text, ["not enrolled", "is missing"])
    training = _has(text, ["training is complete", "course is finished"]) and not _has(text, ["incomplete", "unfinished"])
    sponsor = _has(text, ["a sponsor is named", "sponsor is listed"]) and not _has(text, ["no sponsor", "no internal sponsor"])
    emergency = _has(text, ["marked emergency", "flagged as an emergency"]) and "not marked emergency" not in text and "not flagged as an emergency" not in text
    return {
        "employment": employment,
        "resource": resource,
        "terminated": terminated,
        "manager_approved": manager,
        "mfa": mfa,
        "training_complete": training,
        "sponsor": sponsor,
        "emergency": emergency,
        "rendered_facts": [],
    }


def extract_insurance(text: str) -> dict[str, Any]:
    if _has(text, ["severe"]):
        injury = "severe"
    elif _has(text, ["minor"]):
        injury = "minor"
    else:
        injury = "none"
    report = _has(text, ["report is attached", "report is on the file"]) and not _has(text, ["no incident report", "no police report"])
    active = not _has(text, ["not active", "coverage has ended"])
    fraud = _has(text, ["has a fraud signal", "flagged a fraud concern"]) and "no fraud" not in text and "no signs" not in text
    notice = _first_int(text, [r"notice arrived (\d+) days", r"reported (\d+) days", r"desk (\d+) days"])
    prior = _first_int(text, [r"prior claims on file: (\d+)", r"earlier claims recorded: (\d+)"])
    return {
        "injury": injury,
        "report_present": report,
        "policy_active": active,
        "fraud_signal": fraud,
        "notice_days": 0 if notice is None else notice,
        "prior_claims": 0 if prior is None else prior,
        "rendered_facts": [],
    }


SOLVERS: dict[str, tuple[Callable, Callable]] = {
    "kestrel_refund_adjudication": (extract_refund, solve_refund),
    "vespera_access_approval": (extract_access, solve_access),
    "insurance_claim_triage": (extract_insurance, solve_insurance),
}


def _target(row: dict[str, Any]) -> str:
    return json.dumps(json.loads(row["target"]), sort_keys=True, separators=(",", ":"))


def keyword_accuracy(family: str, rows: list[dict[str, Any]], normalize: bool = False) -> float:
    extract, solver = SOLVERS[family]
    ok = 0
    for row in rows:
        prompt = str(row["prompt"])
        text = normalize_wording(prompt) if normalize else prompt.lower()
        pred = solver(extract(text), {})
        if pred.target_json == _target(row):
            ok += 1
    return ok / len(rows) if rows else 0.0


def majority_accuracy(train_rows: list[dict[str, Any]], challenge_rows: list[dict[str, Any]]) -> float:
    counts = Counter(_target(r) for r in train_rows)
    maj = counts.most_common(1)[0][0]
    ok = sum(1 for r in challenge_rows if _target(r) == maj)
    return ok / len(challenge_rows) if challenge_rows else 0.0


def score_family(family: str, directory: Path) -> dict[str, Any]:
    def load(name: str) -> list[dict[str, Any]]:
        p = directory / name
        return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]

    te = load("train_eval.jsonl")
    train = [r for r in te if r.get("split") == "train"]
    ch = load("challenge.jsonl")
    anchors = load("gold_anchor_60.jsonl")
    retrieval = eval_nn_ngram3(train, ch)
    keyword = keyword_accuracy(family, ch, normalize=False)
    normalized_kw = keyword_accuracy(family, ch, normalize=True)
    # wording-normalized retrieval: normalize prompts then nearest neighbor
    train_n = [dict(r, prompt=normalize_wording(r["prompt"])) for r in train]
    ch_n = [dict(r, prompt=normalize_wording(r["prompt"])) for r in ch]
    retrieval_n = eval_nn_ngram3(train_n, ch_n)
    normalized = max(normalized_kw, retrieval_n)
    return {
        "family": family,
        "n_challenge": len(ch),
        "keyword": round(keyword, 4),
        "retrieval": round(retrieval, 4),
        "wording_normalized": round(normalized, 4),
        "wording_normalized_keyword": round(normalized_kw, 4),
        "wording_normalized_retrieval": round(retrieval_n, 4),
        "majority": round(majority_accuracy(train, ch), 4),
        "anchor_keyword": round(keyword_accuracy(family, anchors, normalize=False), 4) if anchors else None,
        "under_70": keyword < 0.70 and retrieval < 0.70 and normalized < 0.70,
    }


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="out/policy_judgment")
    args = ap.parse_args()
    root = Path(args.root)
    out = []
    for family in SOLVERS:
        d = root / family
        if d.exists():
            out.append(score_family(family, d))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()


def _sentences(prompt: str) -> list[str]:
    text = normalize_wording(prompt)
    parts = re.split(r"[.\n]", text)
    return [p.strip() for p in parts if len(p.strip().split()) >= 5]


def _spans(prompt: str, n: int = 6) -> list[str]:
    words = normalize_wording(prompt).replace(".", " ").split()
    if len(words) < n:
        return []
    return [" ".join(words[i:i + n]) for i in range(len(words) - n + 1)]


def build_train_phrase_bank(train_rows: list[dict[str, Any]]) -> dict[str, str]:
    """Map phrases observed in train to the majority train target of rows containing them."""
    counts: dict[str, Counter] = {}
    doc_freq: Counter = Counter()
    for row in train_rows:
        target = _target(row)
        phrases = set(_sentences(row["prompt"])) | set(_spans(row["prompt"], 6))
        for phrase in phrases:
            counts.setdefault(phrase, Counter())[target] += 1
            doc_freq[phrase] += 1
    bank = {}
    limit = max(3, int(0.35 * len(train_rows)))
    for phrase, ctr in counts.items():
        if doc_freq[phrase] > limit:
            continue
        bank[phrase] = ctr.most_common(1)[0][0]
    return bank


def train_only_lookup_accuracy(train_rows: list[dict[str, Any]], challenge_rows: list[dict[str, Any]], solver_family: str | None = None) -> float:
    bank = build_train_phrase_bank(train_rows)
    majority = Counter(_target(r) for r in train_rows).most_common(1)[0][0]
    ok = 0
    for row in challenge_rows:
        text = normalize_wording(row["prompt"])
        votes: Counter = Counter()
        for phrase, target in bank.items():
            if phrase and phrase in text:
                votes[target] += 1
        pred = votes.most_common(1)[0][0] if votes else majority
        # spec solver step: if a policy family recovered no train phrase, keep majority;
        # matched phrases already vote the train target, which is the solved label.
        if pred == _target(row):
            ok += 1
    return ok / len(challenge_rows) if challenge_rows else 0.0
