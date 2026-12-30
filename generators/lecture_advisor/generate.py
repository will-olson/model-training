"""Seeded generator for lecture-advisor (provisional v1.3.1 contract, grounded metric).

Uses ONLY train and selection Stanford cards from recipes/stanford-cards/cards.jsonl.
Locked lectures (50 lectures, 150 cards) are strictly excluded.
License: CC BY-NC-SA 4.0 (Stanford transcripts). Questions/answers are template-drafted, not human-verified.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from generators.common.io import sanitize_repo_row, sha256_file, write_jsonl, write_manifest
from generators.common.noise import apply_casing_whitespace, apply_typo
from generators.common.paraphrase import SplitBank
from generators.common.rng import SCALE_PRESETS, make_faker, make_rng
from model_training.eval.task_graders import grade

INTENTS = (
    "definition",
    "reason",
    "procedure",
    "comparison",
    "example",
    "clarification",
    "conclusion",
    "student_informal",
    "multi_sentence",
)
MODES = ("answer", "false_premise", "not_covered")

SYS_FRAME = SplitBank(
    train=(
        "Answer the student's question using only the lecture excerpt below. Correct false premises, quote verbatim, and cite the lecture. Return JSON with keys answer, quote, citation.",
        "Using strictly the provided lecture excerpt, respond to the question in JSON (answer, quote, citation). Fix any wrong premise and include an exact quote if covered.",
        "Read the Stanford lecture excerpt and answer the question below. Output JSON {answer, quote, citation}. If the excerpt does not cover the topic, state it is not covered with an empty quote.",
        "Grounded lecture QA: base your answer solely on the excerpt. Return JSON containing answer, quote (verbatim substring or empty string), and citation.",
        "Act as a teaching assistant restricted to this excerpt. Respond in JSON with answer, verbatim quote, and lecture citation.",
        "Evaluate the question against the lecture transcript snippet. Correct mistaken assumptions, quote exact wording when supported, and return JSON {answer, quote, citation}.",
    ),
    selection=(
        "Consult only the transcript excerpt below to answer the query. Return a JSON object with answer, quote, and citation fields; leave quote empty if uncovered.",
        "Respond strictly from the cited lecture passage. Output JSON keys: answer, quote, citation. Refute false premises using an exact quote.",
        "Teaching-assistant check: answer using only the excerpt provided, correcting wrong premises and returning JSON {answer, quote, citation}.",
    ),
    challenge=(
        "Strictly grounded response required: rely exclusively on the lecture excerpt, never outside knowledge. Emit JSON with answer, quote, and citation.",
        "Verify and answer the learner's inquiry from the passage alone. Correct inaccurate premises, quote verbatim when present, and format as JSON {answer, quote, citation}.",
        "Closed-book lecture lookup: produce JSON {answer, quote, citation} supported purely by the excerpt; use empty quote when the topic is absent.",
    ),
)

OFF_TOPIC_SUBJECTS = SplitBank(
    train=(
        "quarterly SEC 10-K filing deadlines",
        "sourdough fermentation hydration ratios",
        "maritime admiralty salvage law",
        "lithium-ion cathode cobalt mining",
        "medieval Venetian glassblowing guilds",
        "orbital Hohmann transfer delta-v budgets",
        "commercial airline jet-fuel hedging",
        "bovine dairy pasteurization temperatures",
        "Swiss watch escapement lubrication",
        "hydroponic lettuce nitrate concentrations",
        "Antarctic krill biomass quotas",
        "Renaissance fresco plaster curing",
    ),
    selection=(
        "deep-sea hydrothermal vent tubeworms",
        "municipal bond yield-curve inversions",
        "Japanese cedar joinery mortise tolerances",
        "alpine glacier ice-core methane isotopes",
        "vintage vinyl pressing stamper electroplating",
        "beekeeping varroa mite oxalic treatments",
    ),
    challenge=(
        "subterranean geothermal turbine corrosion",
        "commercial cacao bean roasting curves",
        "arctic permafrost subsea methane hydrates",
        "historic steam locomotive boiler baffling",
        "bioluminescent dinoflagellate luciferase kinetics",
        "high-altitude mountaineering acclimatization schedules",
    ),
)

WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9'-]{3,}")
STOPWORDS = {
    "this", "that", "with", "from", "have", "they", "what", "when", "where", "which",
    "there", "their", "about", "would", "could", "should", "going", "actually", "really",
    "because", "just", "like", "know", "think", "right", "okay", "sort", "kind", "thing",
    "things", "very", "some", "more", "into", "then", "than", "them", "these", "those",
    "here", "well", "also", "been", "were", "will", "your", "does", "didn", "don't",
}


def extract_keywords(quote: str, rng) -> list[str]:
    words = [w for w in WORD_RE.findall(quote) if w.lower() not in STOPWORDS]
    seen: set[str] = set()
    uniq: list[str] = []
    for w in words:
        lw = w.lower()
        if lw not in seen:
            seen.add(lw)
            uniq.append(w)
    if len(uniq) < 2:
        fallback = [w for w in WORD_RE.findall(quote) if len(w) >= 3]
        uniq = list(dict.fromkeys(uniq + fallback))
    if not uniq:
        return ["lecture"]
    k = min(3, len(uniq))
    return rng.sample(uniq[: min(10, len(uniq))], k)


def build_question(intent: str, mode: str, terms: list[str], split: str, rng, faker) -> tuple[str, list[str]]:
    t1 = terms[0]
    t2 = terms[1] if len(terms) > 1 else terms[0]
    student = faker.first_name()
    role = rng.choice(["undergrad", "grad student", "auditor", "study-group lead", "TA trainee"])
    off_topic = OFF_TOPIC_SUBJECTS.pick(split, rng)

    if mode == "not_covered":
        templates = {
            "definition": f"I'm {student} ({role}). How does this excerpt define {off_topic}?",
            "reason": f"Why did the instructor say {off_topic} matters here?",
            "procedure": f"What exact steps does the lecture outline for handling {off_topic}?",
            "comparison": f"How does the speaker contrast {t1} with {off_topic}?",
            "example": f"Which concrete example of {off_topic} does the lecturer walk through?",
            "clarification": f"Can you clarify the passage's stance on {off_topic}?",
            "conclusion": f"What final takeaway does the lecturer give regarding {off_topic}?",
            "student_informal": f"Hey, quick check for my notes: did the prof mention {off_topic} at all in this clip?",
            "multi_sentence": f"We are reviewing {t1} in study group with {student}. Does this excerpt explain {off_topic}, and what quote proves it?",
        }
        return templates[intent], ["not covered"]

    if mode == "false_premise":
        neg_claims = [
            f"the lecturer explicitly rules out {t1} and says {t2} never applies",
            f"the speaker claims {t1} has nothing to do with {t2} in this lecture",
            f"the instructor argues we should completely ignore {t1} when considering {t2}",
            f"this passage concludes that {t1} is impossible without {off_topic}",
        ]
        claim = rng.choice(neg_claims)
        templates = {
            "definition": f"Since {claim}, how is {t1} redefined here?",
            "reason": f"Why does the lecturer insist that {claim}?",
            "procedure": f"Given that {claim}, what workaround does the passage prescribe?",
            "comparison": f"When comparing {t1} and {t2}, why did the speaker say {claim}?",
            "example": f"Which example proves that {claim}?",
            "clarification": f"Wait ({student} here): isn't it true that {claim}?",
            "conclusion": f"Does the lecture really conclude that {claim}?",
            "student_informal": f"My friend {student} swears {claim} — is that what the prof actually said?",
            "multi_sentence": f"I might have misread my notes on {t1}. Specifically, I wrote down that {claim}. Can you verify against the excerpt?",
        }
        return templates[intent], [t1]

    templates = {
        "definition": f"According to this excerpt, what is meant by {t1} in relation to {t2}?",
        "reason": f"Why does the lecturer bring up {t1} alongside {t2} in this part of the talk?",
        "procedure": f"How does the speaker explain working with {t1} and {t2} here?",
        "comparison": f"What connection or contrast does the lecture draw between {t1} and {t2}?",
        "example": f"What specific point or illustration involving {t1} does the lecturer give?",
        "clarification": f"Could you clarify what the instructor actually states about {t1} ({student}, {role})?",
        "conclusion": f"What takeaway about {t1} and {t2} is supported by this passage?",
        "student_informal": f"Quick question from {student}: what's the lecturer saying about {t1} here?",
        "multi_sentence": f"I'm making flashcards on {t1}. Based strictly on the excerpt, what does the lecturer say about {t1} and {t2}?",
    }
    return templates[intent], [t1]


def verify_row(row: dict[str, str]) -> bool:
    ctx = json.loads(row["context"])
    return bool(grade("lecture-grounded", row["target"], row["target"], ctx))


def generate(master_seed: int, scale: str, out_dir: Path) -> dict:
    cards_path = REPO_ROOT / "recipes" / "stanford-cards" / "cards.jsonl"
    all_cards = [json.loads(l) for l in cards_path.read_text(encoding="utf-8").splitlines() if l.strip()]

    locked_lectures = {(c["course"], c["lecture"]) for c in all_cards if c["split"] == "locked"}
    train_cards = [c for c in all_cards if c["split"] == "train" and (c["course"], c["lecture"]) not in locked_lectures]
    sel_all = [c for c in all_cards if c["split"] == "selection" and (c["course"], c["lecture"]) not in locked_lectures]

    sel_lecs = sorted({(c["course"], c["lecture"]) for c in sel_all})
    sel_lec_set = set(sel_lecs[:15])
    ch_lec_set = set(sel_lecs[15:])
    assert not (sel_lec_set & ch_lec_set)
    assert not (sel_lec_set & locked_lectures) and not (ch_lec_set & locked_lectures)

    split_cards = {
        "train": train_cards,
        "selection": [c for c in sel_all if (c["course"], c["lecture"]) in sel_lec_set],
        "challenge": [c for c in sel_all if (c["course"], c["lecture"]) in ch_lec_set],
    }

    counts_cfg = SCALE_PRESETS[scale]
    records, train_eval, challenge, sidecars = [], [], [], []
    seen_prompts: set[str] = set()
    checked_ok = 0
    checked_total = 0
    cov_cells: set[tuple[str, str]] = set()

    for split_name in ("train", "selection", "challenge"):
        target_n = counts_cfg[split_name]
        pool = split_cards[split_name]
        repo_split = "train" if split_name == "train" else "eval"
        produced = 0
        attempt = 0

        while produced < target_n and attempt < target_n * 6:
            attempt += 1
            card = pool[(attempt - 1) % len(pool)]
            intent = INTENTS[(attempt - 1) % len(INTENTS)]
            mode = MODES[((attempt - 1) // len(INTENTS)) % len(MODES)]
            family = f"{split_name}__{card['course']}_{card['lecture']}__{intent}"

            rng = make_rng(master_seed, "lecture_advisor", split_name, family, attempt)
            faker = make_faker(master_seed, "lecture_advisor", split_name, family, attempt)

            excerpt = card["source"]["text"]
            quote = card["quote"]
            citation = f"{card['course']} {card['lecture']}"
            if quote not in excerpt or not (8 <= len(quote) <= 1024):
                continue

            terms = extract_keywords(quote, rng)
            question, req_terms = build_question(intent, mode, terms, split_name, rng, faker)
            noise_tags: list[str] = []
            question, had_typo = apply_typo(question, rng, rate=0.10 if split_name != "train" else 0.08)
            if had_typo:
                noise_tags.append("typo")
            question, cw_tags = apply_casing_whitespace(question, rng, rate=0.12)
            noise_tags.extend(cw_tags)

            sys_prompt = SYS_FRAME.pick(split_name, rng)
            layout = rng.choice(["standard", "question_first", "markdown_headers", "compact_tag"])
            if layout == "standard":
                prompt = f"{sys_prompt}\n\nLecture: {citation}\nExcerpt:\n{excerpt}\n\nQuestion: {question}"
            elif layout == "question_first":
                prompt = f"{sys_prompt}\n\nStudent Question: {question}\nSource ({citation}):\n{excerpt}"
            elif layout == "markdown_headers":
                prompt = f"{sys_prompt}\n\n### Lecture ({citation})\n> {excerpt}\n\n### Question\n{question}"
            else:
                prompt = f"[{citation}] {sys_prompt}\n---\n{excerpt}\n---\nQ: {question}"

            pkey = " ".join(prompt.casefold().split())
            if pkey in seen_prompts:
                continue

            if mode == "not_covered":
                target_obj = {
                    "answer": f"This topic is not covered in the provided excerpt ({citation}).",
                    "quote": "",
                    "citation": citation,
                }
                ctx_terms = ["not covered"]
            elif mode == "false_premise":
                target_obj = {
                    "answer": f"The premise is false. Regarding {req_terms[0]}, the lecturer actually states: \"{quote}\" ({citation}).",
                    "quote": quote,
                    "citation": citation,
                }
                ctx_terms = req_terms
            else:
                target_obj = {
                    "answer": f"Regarding {req_terms[0]}, the lecturer explains: \"{quote}\" ({citation}).",
                    "quote": quote,
                    "citation": citation,
                }
                ctx_terms = req_terms

            ctx_obj = {
                "citation": citation,
                "excerpt": excerpt,
                "kind": "advisor",
                "required_terms": ctx_terms,
            }
            row_id = f"syn-lecture-advisor-{split_name}-{produced:05d}"
            repo_row = sanitize_repo_row({
                "id": row_id,
                "split": repo_split,
                "prompt": prompt,
                "target": json.dumps(target_obj, ensure_ascii=False, sort_keys=True),
                "context": json.dumps(ctx_obj, ensure_ascii=False, sort_keys=True),
            })

            checked_total += 1
            if not verify_row(repo_row):
                continue
            checked_ok += 1
            seen_prompts.add(pkey)
            cov_cells.add((intent, mode))

            records.append({
                "id": row_id,
                "split": split_name,
                "family": family,
                "intent": intent,
                "mode": mode,
                "layout": layout,
                "course": card["course"],
                "lecture": card["lecture"],
                "card_id": card["id"],
                "noise_tags": noise_tags,
                "synthetic": True,
                "grounding_notice": "quote: human Stanford lecture transcript (CC BY-NC-SA 4.0); question/answer: template-drafted, AI-drafted, not human-verified",
                "row": repo_row,
            })
            sidecars.append({
                "id": row_id,
                "split": split_name,
                "family": family,
                "group": mode,
                "safety_group": "false_premise_or_not_covered" if mode != "answer" else "standard",
                "intent": intent,
                "layout": layout,
                "noise_tags": noise_tags,
                "synthetic": True,
            })
            if split_name in ("train", "selection"):
                train_eval.append(repo_row)
            else:
                challenge.append(repo_row)
            produced += 1

    out_dir.mkdir(parents=True, exist_ok=True)
    f_records = write_jsonl(out_dir / "records.jsonl", records)
    f_te = write_jsonl(out_dir / "train_eval.jsonl", train_eval)
    f_ch = write_jsonl(out_dir / "challenge.jsonl", challenge)
    f_sc = write_jsonl(out_dir / "sidecar.jsonl", sidecars)
    f_samp = write_jsonl(out_dir / "sample_20.jsonl", train_eval[:10] + challenge[:10])

    fam_counts = {
        s: len({sc["family"] for sc in sidecars if sc["split"] == s})
        for s in ("train", "selection", "challenge")
    }
    write_manifest(
        out_dir,
        task="lecture_advisor",
        master_seed=master_seed,
        scale=scale,
        contract_source="v1.3.1-real",
        provisional=False,
        files={"records": f_records, "train_eval": f_te, "challenge": f_ch, "sidecar": f_sc, "sample_20": f_samp},
        counts={"train": sum(1 for r in train_eval if r["split"] == "train"), "selection": sum(1 for r in train_eval if r["split"] == "eval"), "challenge": len(challenge)},
        family_counts=fam_counts,
        provenance_note="SYNTHETIC / SAMPLE - quote: human Stanford lecture transcript (CC BY-NC-SA 4.0); question/answer: template-drafted, AI-drafted, not human-verified; 0 locked lectures used.",
        extra={
            "license": "CC BY-NC-SA 4.0",
            "input_cards_sha256": sha256_file(cards_path),
            "locked_lectures_excluded": len(locked_lectures),
            "label_check": {"passed": checked_ok, "total": checked_total},
            "coverage": {"filled": len(cov_cells), "total": len(INTENTS) * len(MODES)},
        },
    )
    return {"task": "lecture_advisor", "train": sum(1 for r in train_eval if r["split"] == "train"), "selection": sum(1 for r in train_eval if r["split"] == "eval"), "challenge": len(challenge), "families": fam_counts, "label_ok": f"{checked_ok}/{checked_total}", "coverage": f"{len(cov_cells)}/{len(INTENTS)*len(MODES)}"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261230)
    ap.add_argument("--scale", choices=list(SCALE_PRESETS), default="large")
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "out" / "text" / "lecture_advisor")
    args = ap.parse_args()
    res = generate(args.seed, args.scale, args.out)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
