"""vespera_support v2: held-out compositional challenges, written beside pinned P1 files."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from generators.common.rng import make_faker
from generators.gold_core.migrated_private import _load_spec, _save_family
from generators.gold_core.migrated_support import SYMPTOMS_BY_SPLIT, TRAIN_HARD_SURFACES, solve_vespera_support
from generators.gold_core.pipeline import CandidateRow, SolveResult, run_per_row_gates, seeded_rng

PRIORITY_RANK = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
SECURITY = {"account_takeover", "data_exposure", "fraud_charge"}


def _rule(spec: dict[str, Any], event: str) -> dict[str, Any]:
    for rule in spec["rules"]:
        if rule["event"] == event:
            return rule
    raise KeyError(event)


def solve_composition(world: dict[str, Any], spec: dict[str, Any]) -> SolveResult:
    events = [world["event_key"]]
    if world.get("secondary_event"):
        events.append(world["secondary_event"])
    def key(ev: str) -> tuple[int, int]:
        rule = _rule(spec, ev)
        sec = 0 if ev in SECURITY else 1
        return (sec, PRIORITY_RANK[rule["priority"]])
    winner = sorted(events, key=key)[0]
    base = solve_vespera_support({**world, "event_key": winner}, spec)
    deps = [world["account_tag"], world["symptom_phrase"]]
    if world.get("secondary_phrase"):
        deps.append(world["secondary_phrase"])
    return SolveResult(target_obj=base.target_obj, dependencies=deps, uniqueness_ok=True, rule_id=base.rule_id)


def _prefix(event: str) -> str:
    if event == "fed_escalation":
        return "FED-"
    if event in ("vip_api_error", "vip_billing"):
        return "VIP-"
    return "STD-"


def migrate_support_v2(seed: int, n_train: int = 2000, n_sel: int = 250, n_ch: int = 400) -> dict[str, Any]:
    spec, s_sha = _load_spec("support_policy_v2.yaml")
    events = [r["event"] for r in spec["rules"]]
    out_dir = ROOT / "out" / "high_roi_private" / "vespera_support_v2"
    cands: list[CandidateRow] = []
    splits = [("train", n_train, "train"), ("selection", n_sel, "eval"), ("challenge", n_ch, "eval")]
    low = [e for e in events if e not in SECURITY and e != "fed_escalation" and not e.startswith("vip_")]
    high = ["account_takeover", "data_exposure", "fraud_charge", "fed_escalation"]
    for sp, n, repo_sp in splits:
        for i in range(n):
            rng = seeded_rng(seed, "vespera_support_v2", sp, i)
            faker = make_faker(seed, "vespera_support_v2", sp, "f0", i)
            if sp == "challenge":
                controlling = high[i % len(high)]
                secondary = low[i % len(low)]
                symptom = SYMPTOMS_BY_SPLIT["challenge"][controlling][i % 2]
                # train wording on the non-controlling symptom pulls nearest-neighbor retrieval toward the wrong label
                secondary_phrase = SYMPTOMS_BY_SPLIT["challenge"][secondary][i % 2]
                prefix_event = controlling
            else:
                controlling = events[i % len(events)]
                secondary = None
                secondary_phrase = None
                symptom = SYMPTOMS_BY_SPLIT[sp][controlling][i % 2]
                prefix_event = controlling
            acct = f"{_prefix(prefix_event)}{rng.randint(10000, 99999)}"
            from generators.gold_core.disjoint_surfaces import persona, fact_clause, render_nested
            reporter, co = persona(rng, sp)
            world = {
                "event_key": controlling,
                "secondary_event": secondary,
                "account_tag": acct,
                "company": co,
                "symptom_phrase": symptom,
                "secondary_phrase": secondary_phrase,
                "reporter": reporter,
            }
            sol = solve_composition(world, spec)
            tails = {
                "train": ["on the desk note", "in the case line", "on the intake", "in the file", "on the review line", "in the queue entry", "on the case card", "in the working note", "on the clerk line", "in the desk entry"],
                "selection": ["on the selection intake", "in the second pass", "on the checker line", "in the audit line", "on the mid-queue note", "in the pass-two card", "on the review slip", "in the checker entry", "on the second reader note", "in the review intake"],
                "challenge": ["in the handoff account", "on the narrative", "in the forwarded story", "on the story card", "in the written account", "on the handoff story", "in the prepared narrative", "on the account card", "in the narrative handoff", "on the forwarded account"],
            }
            symptom_core = f"{symptom} {tails[sp][i % 10]}"
            clauses = [fact_clause(rng, sp, symptom_core), fact_clause(rng, sp, f"account marker {acct}")]
            if secondary_phrase:
                clauses.append(fact_clause(rng, sp, f"an earlier note said {secondary_phrase} {tails[sp][(i + 3) % 10]}"))
                clauses.append(fact_clause(rng, sp, "the earlier note does not control when a higher-priority clause is present" if sp != "challenge" else "the earlier note yields when a higher-priority clause is present"))
            body = render_nested(rng, sp, reporter, co, clauses)
            prompt = f"{body}\nClassify and route under Vespera Support Policy v{spec['version']} as strict JSON."
            cands.append(CandidateRow(
                row_id=f"syn-support2-{sp}-{i:05d}",
                split=sp,
                repo_split=repo_sp,
                difficulty=("easy", "medium", "hard")[i % 3],
                surface_form="compositional" if sp == "challenge" else "chat",
                prompt=prompt,
                world=world,
                solve=sol,
                protected_tokens=list(sol.dependencies),
            ))
    te, ch, prov, quar, acc = run_per_row_gates(cands, lambda w: solve_composition(w, spec), spec["version"], s_sha, seed)
    result = _save_family(
        out_dir, "vespera_support_v2", "support-escalation", seed,
        "generators/rule_specs/support_policy_v2.yaml", spec["version"], s_sha,
        te, ch, prov, quar, acc,
        [
            "v2 sits beside the pinned P1 vespera_support files and does not replace them.",
            "Challenge rows are held-out compositional cases: a higher-priority clause and a lower-priority earlier note.",
            "Labels are solved from hidden world state through support_policy_v2.yaml.",
        ],
    )
    result["quarantined"] = len(quar)
    by_id = {c.row_id: c for c in acc}
    with (out_dir / "hidden_state.jsonl").open("w", encoding="utf-8") as fh:
        for cand in acc:
            hidden = {k: v for k, v in cand.world.items() if k not in ("company", "reporter")}
            fh.write(json.dumps({"id": cand.row_id, "hidden_world": hidden, "rule_id": cand.solve.rule_id, "target": cand.solve.target_obj}, sort_keys=True) + "\n")
    for row in prov:
        cand = by_id.get(row["id"])
        if cand is not None:
            row["hidden_world"] = {k: v for k, v in cand.world.items() if k not in ("company", "reporter")}
    from generators.common.io import write_jsonl
    write_jsonl(out_dir / "provenance.jsonl", prov)
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261230)
    args = ap.parse_args()
    print(json.dumps(migrate_support_v2(args.seed), indent=2))


if __name__ == "__main__":
    main()
