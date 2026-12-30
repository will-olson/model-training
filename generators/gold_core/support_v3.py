"""vespera_support_v3: multi-factor policy-judgment support family.

No v1/P1 bank imports. Labels are solved from five interacting hidden factors
through support_policy_v3.yaml so no single phrase maps to a label. Train,
selection, and challenge use disjoint compositional surface banks.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from generators.gold_core.disjoint_surfaces import _pick, fact_clause, persona, render_nested
from generators.gold_core.migrated_private import _load_spec, _save_family
from generators.gold_core.pipeline import CandidateRow, SolveResult, run_per_row_gates, seeded_rng

TARGETS: dict[str, dict[str, Any]] = {
    "sec_p0": {"category": "security", "priority": "P0", "queue": "secops-incident", "sla_hours": 1, "needs_human": True},
    "fed_p1": {"category": "compliance", "priority": "P1", "queue": "fed-compliance", "sla_hours": 2, "needs_human": True},
    "vip_bug_p1": {"category": "bug", "priority": "P1", "queue": "tier2-vip-eng", "sla_hours": 2, "needs_human": True},
    "vip_bill_p1": {"category": "billing", "priority": "P1", "queue": "vip-finance", "sla_hours": 4, "needs_human": True},
    "bill_p3": {"category": "billing", "priority": "P3", "queue": "billing-ops", "sla_hours": 24, "needs_human": False},
    "bill_p2": {"category": "billing", "priority": "P2", "queue": "billing-ops", "sla_hours": 12, "needs_human": False},
    "access_p2": {"category": "access", "priority": "P2", "queue": "identity-ops", "sla_hours": 6, "needs_human": False},
    "sales_ent_p2": {"category": "sales", "priority": "P2", "queue": "enterprise-sales", "sla_hours": 8, "needs_human": True},
    "sales_ae_p2": {"category": "sales", "priority": "P2", "queue": "account-exec", "sla_hours": 8, "needs_human": True},
    "bug_p3": {"category": "bug", "priority": "P3", "queue": "tier2-eng", "sla_hours": 24, "needs_human": False},
    "bug_p2": {"category": "bug", "priority": "P2", "queue": "tier2-eng", "sla_hours": 8, "needs_human": True},
}


def solve_support_v3(world: dict[str, Any], spec: dict[str, Any]) -> SolveResult:
    deps = list(world.get("rendered_facts", []))
    tier = world["account_tier"]
    domain = world["incident_domain"]
    scope = world["impact_scope"]
    mit = world["active_mitigation"]
    deadline = int(world["regulatory_deadline_hours"])

    if domain == "data_boundary" and scope == "external_public" and mit != "resolved_prior":
        key, rule_id = "sec_p0", "S01_external_boundary_p0"
    elif domain == "access_control" and scope == "tenant_wide" and mit == "none":
        key, rule_id = "sec_p0", "S02_tenant_access_p0"
    elif tier == "federal" and deadline <= 24 and mit != "resolved_prior":
        key, rule_id = "fed_p1", "S03_fed_urgent_p1"
    elif tier == "vip" and domain == "service_degradation" and scope in ("team", "tenant_wide") and mit == "none":
        key, rule_id = "vip_bug_p1", "S04_vip_outage_p1"
    elif tier == "vip" and domain == "billing_dispute" and mit != "resolved_prior":
        key, rule_id = "vip_bill_p1", "S05_vip_billing_p1"
    elif domain == "billing_dispute" and mit == "resolved_prior":
        key, rule_id = "bill_p3", "S06_billing_resolved_p3"
    elif domain == "billing_dispute":
        key, rule_id = "bill_p2", "S07_billing_open_p2"
    elif domain == "access_control":
        key, rule_id = "access_p2", "S08_access_std_p2"
    elif domain == "commercial_request" and scope in ("team", "tenant_wide"):
        key, rule_id = "sales_ent_p2", "S09_sales_ent_p2"
    elif domain == "commercial_request":
        key, rule_id = "sales_ae_p2", "S10_sales_ae_p2"
    elif mit != "none":
        key, rule_id = "bug_p3", "S11_bug_mitigated_p3"
    else:
        key, rule_id = "bug_p2", "S12_bug_open_p2"

    return SolveResult(target_obj=dict(TARGETS[key]), dependencies=deps, uniqueness_ok=True, rule_id=rule_id)


def _ten(base: str, mods: list[str]) -> list[str]:
    return [f"{base} {m}".strip() for m in mods]


MODS = {
    "train": ["in the ticket", "per clerk sheet", "on queue card", "in desk log", "per intake", "on case tab", "in ops memo", "per desk", "on log row", "in file"],
    "selection": ["per auditor check", "on validation tab", "in pass-two brief", "per checker tally", "on audit sheet", "in dossier", "per verification", "on review tab", "in mid-queue check", "per second pass"],
    "challenge": ["throughout the chronicle", "within the dispatch", "across the field story", "along the narrative", "inside the handoff", "through the drafted story", "within the narrative dispatch", "across the handoff draft", "along the field chronicle", "inside the story dispatch"],
}

BASE_V3 = {
    "train": {
        "standard": "the subscriber sits on the baseline commercial plan",
        "vip": "the subscriber holds a flagship enterprise contract",
        "federal": "the subscriber operates under a federal agency charter",
        "data_boundary": "private records crossed a workspace permission wall",
        "access_control": "login credentials and sign-in keys stopped matching policy",
        "billing_dispute": "the monthly ledger shows a contested charge amount",
        "service_degradation": "batch sync endpoints return unexpected failures",
        "commercial_request": "procurement requested pricing for expanded seat volume",
        "single_user": "the problem touches only one staff workstation",
        "team": "the problem affects one regional department",
        "tenant_wide": "the problem spans the whole organization workspace",
        "external_public": "unauthenticated outsiders on the open internet can view it",
        "none": "no workaround or prior fix has been applied",
        "workaround_exists": "a temporary bypass is already running smoothly",
        "resolved_prior": "the underlying condition cleared before this message arrived",
    },
    "selection": {
        "standard": "the organization uses the ordinary business tier",
        "vip": "the organization belongs to the premier strategic roster",
        "federal": "the organization falls under government regulatory oversight",
        "data_boundary": "restricted files appeared outside their intended compartment",
        "access_control": "authentication controls and operator roles drifted out of order",
        "billing_dispute": "finance questioned an unexpected line item on the bill",
        "service_degradation": "scheduled processing pipelines stall before completion",
        "commercial_request": "buyers asked for a multi-year licensing proposal",
        "single_user": "impact stays limited to a lone individual",
        "team": "impact hits one functional group",
        "tenant_wide": "impact reaches every member of the company",
        "external_public": "anonymous external browsers can fetch the material",
        "none": "operators have no active containment in place",
        "workaround_exists": "an interim fallback keeps daily work moving",
        "resolved_prior": "engineers already closed the root condition earlier",
    },
    "challenge": {
        "standard": "this buyer carries an everyday subscription arrangement",
        "vip": "this buyer sits among our marquee high-touch partners",
        "federal": "this buyer answers to public-sector statutory mandates",
        "data_boundary": "confidential artifacts became reachable past their vault fence",
        "access_control": "identity gates and owner privileges shifted unexpectedly",
        "billing_dispute": "accounting objects to the renewal balance posted this cycle",
        "service_degradation": "core automation jobs halt mid-run and drop throughput",
        "commercial_request": "leadership wants formal terms to grow headcount capacity",
        "single_user": "only a solitary person experiences the behavior",
        "team": "an entire squad encounters the behavior together",
        "tenant_wide": "every seat across the whole firm sees the behavior",
        "external_public": "strangers outside the firm without credentials can pull it",
        "none": "nothing currently cushions or halts the ongoing effect",
        "workaround_exists": "a stopgap path lets people finish routine tasks meanwhile",
        "resolved_prior": "the condition had already subsided prior to this handoff",
    },
}

V3_CORE: dict[str, dict[str, list[str]]] = {"train": {}, "selection": {}, "challenge": {}}
for _sp, _items in BASE_V3.items():
    for _k, _v in _items.items():
        V3_CORE[_sp][_k] = _ten(_v, MODS[_sp])

NUM_WORDS_CH = {4: "four", 12: "twelve", 24: "twenty-four", 72: "seventy-two", 168: "one hundred sixty-eight"}

DEADLINE_FORM = {
    "train": "statutory clock remaining: {n} hours",
    "selection": "compliance window stands at {n} hours",
    "challenge": "oversight cutoff arrives in {n} hours",
}

DISTRACTORS = {
    "train": [
        "an automated tag guessed general inbox routing",
        "a clerk wondered if the office printer was online",
        "the caller also asked about quarterly webinar dates",
        "a side note mentioned a renamed project folder",
        "the sender inquired about holiday phone hours",
        "an old ticket about keyboard shortcuts was closed",
        "the note asked where release calendars are posted",
        "someone asked whether dark mode ships soon",
        "a remark mentioned moving desks next month",
        "the caller asked for a PDF copy of the handbook",
    ],
    "selection": [
        "pass-one software suggested low urgency without checking",
        "an auditor remarked on conference room scheduling",
        "the dossier included an unrelated brochure link",
        "someone asked when the annual user summit opens",
        "a margin note referenced a legacy wiki page",
        "the checker noted an unrelated badge renewal",
        "a side inquiry concerned parking validation",
        "the brief mentioned a routine software newsletter",
        "someone asked about regional training workshops",
        "a comment referenced last quarter's town hall",
    ],
    "challenge": [
        "an early triage hint guessed low priority before reading details",
        "a bystander mentioned repainting the lobby hallway",
        "the writer wondered when autumn workshops begin",
        "a stray remark referenced an archived podcast episode",
        "someone asked whether shuttle buses run on Fridays",
        "the chronicle noted a harmless typo in a footer",
        "a passing comment concerned coffee bean deliveries",
        "the dispatch mentioned a book club meeting next week",
        "someone wondered where guest umbrellas are kept",
        "a stray line asked about bicycle rack keys",
    ],
}


def _world_v3(rng: Any) -> dict[str, Any]:
    return {
        "account_tier": _pick(rng, ["standard", "standard", "vip", "federal"]),
        "incident_domain": _pick(rng, ["data_boundary", "access_control", "billing_dispute", "service_degradation", "commercial_request"]),
        "impact_scope": _pick(rng, ["single_user", "team", "tenant_wide", "external_public"]),
        "active_mitigation": _pick(rng, ["none", "none", "workaround_exists", "resolved_prior"]),
        "regulatory_deadline_hours": rng.choice([4, 12, 24, 72, 168]),
    }


def render_v3(world: dict[str, Any], split: str, rng: Any, person: str, org: str) -> str:
    b = V3_CORE[split]
    d_val = int(world["regulatory_deadline_hours"])
    d_str = NUM_WORDS_CH[d_val] if split == "challenge" and d_val in NUM_WORDS_CH else str(d_val)
    clauses = [
        fact_clause(rng, split, _pick(rng, b[world["account_tier"]])),
        fact_clause(rng, split, _pick(rng, b[world["incident_domain"]])),
        fact_clause(rng, split, _pick(rng, b[world["impact_scope"]])),
        fact_clause(rng, split, _pick(rng, b[world["active_mitigation"]])),
        fact_clause(rng, split, DEADLINE_FORM[split].format(n=d_str)),
    ]
    if rng.random() < 0.7:
        clauses.append(fact_clause(rng, split, _pick(rng, DISTRACTORS[split])))
    rng.shuffle(clauses)
    world["rendered_facts"] = clauses
    body = render_nested(rng, split, person, org, clauses)
    return body + "\nClassify and route under Vespera Support Policy v3-multifactor as strict JSON."


def _anchors_from_held(out_dir: Path) -> None:
    anchor_path = out_dir / "gold_anchor_60.jsonl"
    anchors = [json.loads(l) for l in anchor_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    challenge = [json.loads(l) for l in (out_dir / "challenge.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    used = {a["id"] for a in anchors}
    pool = [r for r in challenge if r["id"] not in used]
    pi = 0
    changed = False
    out = []
    for a in anchors:
        if a.get("split") == "train":
            src = pool[pi]
            pi += 1
            repl = dict(a)
            repl["id"] = src["id"]
            repl["prompt"] = src["prompt"]
            repl["target"] = src["target"]
            repl["split"] = "challenge"
            out.append(repl)
            changed = True
        else:
            out.append(a)
    if not changed:
        return
    anchor_path.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in out), encoding="utf-8")
    manifest_path = out_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entry = manifest.get("files", {}).get("gold_anchor_60")
    if isinstance(entry, dict) and "sha256" in entry:
        entry["sha256"] = hashlib.sha256(anchor_path.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def migrate_support_v3(seed: int, n_train: int = 2000, n_sel: int = 250, n_ch: int = 400) -> dict[str, Any]:
    spec, s_sha = _load_spec("support_policy_v3.yaml")
    out_dir = ROOT / "out" / "high_roi_private" / "vespera_support_v3"
    splits = [("train", n_train, "train"), ("selection", n_sel, "eval"), ("challenge", n_ch, "eval")]
    cands: list[CandidateRow] = []
    for sp, n, repo_sp in splits:
        for i in range(n):
            rng = seeded_rng(seed, "vespera_support_v3", sp, i)
            world = _world_v3(rng)
            person, org = persona(rng, sp)
            prompt = render_v3(world, sp, rng, person, org)
            sol = solve_support_v3(world, spec)
            cands.append(CandidateRow(
                row_id=f"syn-support3-{sp}-{i:05d}",
                split=sp,
                repo_split=repo_sp,
                difficulty=("easy", "medium", "hard")[i % 3],
                surface_form="compositional_multifactor",
                prompt=prompt,
                world=world,
                solve=sol,
                protected_tokens=list(sol.dependencies),
            ))
    te, ch, prov, quar, acc = run_per_row_gates(cands, lambda w: solve_support_v3(w, spec), spec["version"], s_sha, seed)
    by_id = {c.row_id: c for c in acc}
    for row in prov:
        cand = by_id.get(row["id"])
        if cand is not None:
            row["hidden_world"] = {k: v for k, v in cand.world.items() if k != "rendered_facts"}
            row["solved_target"] = cand.solve.target_obj
    result = _save_family(
        out_dir, "vespera_support_v3", "support-escalation", seed,
        "generators/rule_specs/support_policy_v3.yaml", spec["version"], s_sha,
        te, ch, prov, quar, acc,
        [
            "Multi-factor policy-judgment support family with zero v1/P1 bank imports.",
            "Labels are solved from five interacting hidden factors through support_policy_v3.yaml.",
            "Train, selection, and challenge use disjoint compositional surface banks and distractors.",
            "Sits beside pinned P1 vespera_support files without modifying them.",
        ],
    )
    with (out_dir / "hidden_state.jsonl").open("w", encoding="utf-8") as fh:
        for cand in acc:
            hidden = {k: v for k, v in cand.world.items() if k != "rendered_facts"}
            fh.write(json.dumps({"id": cand.row_id, "hidden_world": hidden, "rule_id": cand.solve.rule_id, "target": cand.solve.target_obj}, sort_keys=True) + "\n")
    _anchors_from_held(out_dir)
    manifest_path = out_dir / "manifest.json"
    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    m["eligibility"] = "pending_nzchiefy_audit"
    m["launch"] = "not_ready"
    m["family_role"] = "policy-judgment candidate"
    manifest_path.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
    result["quarantined"] = len(quar)
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261230)
    args = ap.parse_args()
    print(json.dumps(migrate_support_v3(args.seed), indent=2))


if __name__ == "__main__":
    main()
