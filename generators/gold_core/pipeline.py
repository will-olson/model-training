"""Core World -> Solve -> Render -> Per-Row Gold Gate -> Quarantine -> Provenance -> Gold Anchors."""
from __future__ import annotations

import hashlib
import json
import math
import random
import statistics
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from generators.common.io import sanitize_repo_row, sha256_file, write_jsonl

GENERATOR_VERSION = "gold-core-3.0.0"


def seeded_rng(seed: int, *parts: Any) -> random.Random:
    h = hashlib.sha256(":".join([str(seed), *(str(x) for x in parts)]).encode("utf-8")).digest()
    return random.Random(int.from_bytes(h[:8], "big"))


@dataclass
class SolveResult:
    target_obj: dict[str, Any]
    dependencies: list[str]
    uniqueness_ok: bool
    rule_id: str

    @property
    def target_json(self) -> str:
        return json.dumps(self.target_obj, sort_keys=True, separators=(",", ":"))


@dataclass
class CandidateRow:
    row_id: str
    split: str  # train | selection | challenge
    repo_split: str  # train | eval
    difficulty: str  # easy | medium | hard
    surface_form: str
    prompt: str
    world: dict[str, Any]
    solve: SolveResult
    protected_tokens: list[str] = field(default_factory=list)


def inject_safe_noise(text: str, protected: list[str], rng: random.Random, rate: float = 0.015) -> str:
    """Inject subtle filler-word noise while NEVER touching protected label-bearing tokens."""
    if rate <= 0:
        return text
    prot_lower = {p.lower() for p in protected if p}
    words = text.split(" ")
    out = []
    for w in words:
        wl = w.lower().strip(".,;:!?()[]\"'")
        if (
            len(wl) >= 6
            and wl.isalpha()
            and not any(p in wl or wl in p for p in prot_lower)
            and rng.random() < rate
        ):
            # Swap two adjacent interior characters in a non-protected filler word
            i = rng.randint(1, len(w) - 3)
            w = w[:i] + w[i + 1] + w[i] + w[i + 2:]
        out.append(w)
    return " ".join(out)


def check_grounding(prompt: str, dependencies: list[str]) -> tuple[bool, list[str]]:
    """Gate 3(a): every fact used by the solver MUST appear in the rendered prompt."""
    p_low = prompt.lower()
    p_nocomma = p_low.replace(",", "")
    missing = []
    for dep in dependencies:
        d = str(dep).strip().lower()
        if not d:
            continue
        if d not in p_low and d.replace(",", "") not in p_nocomma:
            missing.append(str(dep))
    return (len(missing) == 0, missing)


def run_per_row_gates(
    candidates: list[CandidateRow],
    independent_solver: Callable[[dict[str, Any]], SolveResult],
    spec_version: str,
    spec_sha: str,
    seed: int,
) -> tuple[list[dict[str, str]], list[dict[str, str]], list[dict[str, Any]], list[dict[str, Any]], list[CandidateRow]]:
    """Run Gates 3(a) Grounding, 3(b) Uniqueness, 3(c) Independent Re-derivation.

    Failing rows are sent to quarantine (never silently dropped).
    """
    te_rows: list[dict[str, str]] = []
    ch_rows: list[dict[str, str]] = []
    provenance: list[dict[str, Any]] = []
    quarantine: list[dict[str, Any]] = []
    accepted_candidates: list[CandidateRow] = []
    seen_prompts: set[str] = set()

    for c in candidates:
        reasons: list[str] = []
        g_ok, missing = check_grounding(c.prompt, c.solve.dependencies)
        if not g_ok:
            reasons.append(f"grounding_missing:{missing}")
        if not c.solve.uniqueness_ok:
            reasons.append("uniqueness_failed")
        ind = independent_solver(c.world)
        ind_ok = ind.target_json == c.solve.target_json
        if not ind_ok:
            reasons.append(f"independent_rederivation_mismatch:expected={ind.target_json}")
        pkey = " ".join(c.prompt.casefold().split())
        if pkey in seen_prompts:
            reasons.append("duplicate_prompt")

        if reasons:
            quarantine.append({
                "id": c.row_id,
                "split": c.split,
                "difficulty": c.difficulty,
                "surface_form": c.surface_form,
                "reasons": reasons,
                "prompt": c.prompt,
                "target": c.solve.target_json,
                "dependencies": c.solve.dependencies,
            })
            continue

        seen_prompts.add(pkey)
        accepted_candidates.append(c)
        row = sanitize_repo_row({
            "id": c.row_id,
            "split": c.repo_split,
            "prompt": c.prompt,
            "target": c.solve.target_json,
        })
        if c.split in ("train", "selection"):
            te_rows.append(row)
        else:
            ch_rows.append(row)
        provenance.append({
            "id": c.row_id,
            "split": c.split,
            "difficulty": c.difficulty,
            "surface_form": c.surface_form,
            "rule_id": c.solve.rule_id,
            "seed": seed,
            "spec_version": spec_version,
            "spec_sha256": spec_sha,
            "generator_version": GENERATOR_VERSION,
            "gates": {"grounding": True, "uniqueness": True, "independent_rederivation": True},
        })

    return te_rows, ch_rows, provenance, quarantine, accepted_candidates


def _tvd(c1: Counter, c2: Counter) -> float:
    keys = set(c1) | set(c2)
    t1, t2 = sum(c1.values()) or 1, sum(c2.values()) or 1
    return 0.5 * sum(abs(c1[k] / t1 - c2[k] / t2) for k in keys)


def emit_gold_anchors_and_stats(
    out_dir: Path,
    accepted: list[CandidateRow],
    n_anchors: int = 60,
) -> dict[str, Any]:
    """Emit stratified 60-row hand-verifiable gold_anchor_60.jsonl and distribution-match stats."""
    by_rule: dict[str, list[CandidateRow]] = {}
    for c in accepted:
        by_rule.setdefault(c.solve.rule_id, []).append(c)
    anchors: list[CandidateRow] = []
    rule_keys = sorted(by_rule.keys())
    per_rule = max(1, math.ceil(n_anchors / max(1, len(rule_keys))))
    for rk in rule_keys:
        # Take balanced easy/medium/hard from challenge + train
        pool = sorted(by_rule[rk], key=lambda x: (0 if x.split == "challenge" else 1 if x.split == "selection" else 2))
        chosen = []
        for diff in ("easy", "medium", "hard"):
            dp = [x for x in pool if x.difficulty == diff]
            if dp:
                chosen.extend(dp[: max(1, per_rule // 3 + 1)])
        if len(chosen) < per_rule:
            seen_ids = {x.row_id for x in chosen}
            for x in pool:
                if x.row_id not in seen_ids:
                    chosen.append(x)
                    seen_ids.add(x.row_id)
                if len(chosen) >= per_rule:
                    break
        anchors.extend(chosen[:per_rule])
    if len(anchors) < n_anchors:
        seen_ids = {x.row_id for x in anchors}
        for c in accepted:
            if c.row_id not in seen_ids:
                anchors.append(c)
                seen_ids.add(c.row_id)
            if len(anchors) >= n_anchors:
                break
    anchors = anchors[:n_anchors]

    anchor_rows = [
        {
            "id": a.row_id,
            "split": a.split,
            "difficulty": a.difficulty,
            "surface_form": a.surface_form,
            "rule_id": a.solve.rule_id,
            "prompt": a.prompt,
            "target": a.solve.target_json,
            "dependencies": a.solve.dependencies,
            "verification_note": f"Rule={a.solve.rule_id}; Difficulty={a.difficulty}; Surface={a.surface_form}; Dependencies={a.solve.dependencies}",
        }
        for a in anchors
    ]
    anchor_path = write_jsonl(out_dir / "gold_anchor_60.jsonl", anchor_rows)

    def _stats(rows: list[CandidateRow]) -> dict[str, Any]:
        lens = sorted(len(r.prompt) for r in rows) or [0]
        return {
            "count": len(rows),
            "len_p50": lens[len(lens) // 2],
            "len_p90": lens[int(len(lens) * 0.90)],
            "len_mean": round(statistics.mean(lens), 1),
            "rule_counts": dict(Counter(r.solve.rule_id for r in rows)),
            "difficulty_counts": dict(Counter(r.difficulty for r in rows)),
        }

    tr_c = [c for c in accepted if c.split == "train"]
    ch_c = [c for c in accepted if c.split == "challenge"]
    tvd_tr_vs_anchor = round(_tvd(Counter(c.solve.rule_id for c in tr_c), Counter(a.solve.rule_id for a in anchors)), 4)
    tvd_ch_vs_anchor = round(_tvd(Counter(c.solve.rule_id for c in ch_c), Counter(a.solve.rule_id for a in anchors)), 4)

    return {
        "anchor_file": str(anchor_path.name),
        "anchor_sha256": sha256_file(anchor_path),
        "anchor_count": len(anchor_rows),
        "train_stats": _stats(tr_c),
        "challenge_stats": _stats(ch_c),
        "anchor_stats": _stats(anchors),
        "rule_tvd_train_vs_anchor": tvd_tr_vs_anchor,
        "rule_tvd_challenge_vs_anchor": tvd_ch_vs_anchor,
    }
