"""Policy-judgment families: world -> solve from hidden state -> render narrative."""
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
from generators.gold_core.pipeline import CandidateRow, SolveResult, run_per_row_gates, seeded_rng

DECISION_TARGET = {
    'approve': {'category': 'approve', 'priority': 'P2', 'queue': 'policy-approve', 'sla_hours': 12, 'needs_human': False},
    'deny': {'category': 'deny', 'priority': 'P3', 'queue': 'policy-deny', 'sla_hours': 24, 'needs_human': False},
    'investigate': {'category': 'investigate', 'priority': 'P0', 'queue': 'policy-investigate', 'sla_hours': 2, 'needs_human': True},
    'manual_review': {'category': 'manual_review', 'priority': 'P1', 'queue': 'policy-review', 'sla_hours': 4, 'needs_human': True},
    'request_info': {'category': 'request_info', 'priority': 'P2', 'queue': 'policy-info', 'sla_hours': 8, 'needs_human': False},
    'human_review': {'category': 'human_review', 'priority': 'P1', 'queue': 'policy-review', 'sla_hours': 4, 'needs_human': True},
    'fast_track': {'category': 'fast_track', 'priority': 'P3', 'queue': 'policy-fast', 'sla_hours': 24, 'needs_human': False},
}

def _result(decision: str, rule_id: str, deps: list[str]) -> SolveResult:
    return SolveResult(target_obj=dict(DECISION_TARGET[decision]), dependencies=deps, uniqueness_ok=True, rule_id=rule_id)

def solve_refund(world: dict[str, Any], spec: dict[str, Any]) -> SolveResult:
    deps = list(world['rendered_facts'])
    if world['already_refunded']:
        return _result('deny', 'already_refunded', deps)
    reason = world['reason']
    days = int(world['days'])
    vip = world['tier'] == 'vip'
    prior = int(world['prior_refunds'])
    decision = 'deny'
    rule = 'fallback_deny'
    if reason == 'fraud':
        decision, rule = 'investigate', 'fraud_investigate'
    elif reason == 'duplicate':
        if prior >= 2:
            decision, rule = 'manual_review', 'duplicate_repeat'
        elif days <= (60 if vip else 45):
            decision, rule = 'approve', 'duplicate_window'
        else:
            decision, rule = 'deny', 'duplicate_late'
    elif reason == 'not_received':
        if world['fulfilled']:
            decision, rule = 'deny', 'delivery_confirmed'
        elif days <= 30:
            decision, rule = 'approve', 'not_received_open'
        else:
            decision, rule = 'manual_review', 'not_received_late'
    elif reason == 'defective':
        if days <= (90 if vip else 60):
            decision, rule = 'approve', 'defective_window'
        else:
            decision, rule = 'deny', 'defective_late'
    else:
        limit = 30 if vip else 14
        if days <= limit and prior == 0:
            decision, rule = 'approve', 'changed_mind_window'
        elif days <= limit:
            decision, rule = 'manual_review', 'changed_mind_repeat'
        else:
            decision, rule = 'deny', 'changed_mind_late'
    if decision == 'approve' and int(world['amount_minor']) >= 250000:
        decision, rule = 'manual_review', rule + '_high_value'
    return _result(decision, rule, deps)

def solve_access(world: dict[str, Any], spec: dict[str, Any]) -> SolveResult:
    deps = list(world['rendered_facts'])
    resource = world['resource']
    sensitive = resource in ('confidential', 'restricted')
    if world['terminated']:
        return _result('deny', 'terminated_deny', deps)
    if resource == 'restricted' and world['employment'] != 'employee':
        return _result('deny', 'restricted_non_employee', deps)
    if resource == 'restricted' and not world['mfa']:
        return _result('request_info', 'restricted_no_mfa', deps)
    if sensitive and not world['manager_approved']:
        return _result('request_info', 'missing_manager', deps)
    if sensitive and not world['training_complete']:
        return _result('request_info', 'missing_training', deps)
    if world['employment'] == 'contractor' and resource == 'confidential' and not world['sponsor']:
        return _result('deny', 'contractor_no_sponsor', deps)
    if world['emergency'] and world['employment'] == 'employee' and world['mfa']:
        return _result('approve', 'emergency_employee', deps)
    return _result('approve', 'default_approve', deps)

def solve_insurance(world: dict[str, Any], spec: dict[str, Any]) -> SolveResult:
    deps = list(world['rendered_facts'])
    if not world['policy_active']:
        return _result('deny', 'inactive_policy', deps)
    if world['fraud_signal'] and int(world['prior_claims']) >= 2:
        return _result('investigate', 'fraud_repeat', deps)
    if world['injury'] == 'severe' and not world['report_present']:
        return _result('human_review', 'severe_no_report', deps)
    if int(world['notice_days']) > 30 and world['injury'] != 'severe':
        return _result('deny', 'late_notice', deps)
    if world['injury'] in ('none', 'minor') and world['report_present'] and not world['fraud_signal'] and int(world['notice_days']) <= 30:
        return _result('fast_track', 'fast_track', deps)
    return _result('human_review', 'default_review', deps)



def _pick(rng, options):
    return options[rng.randrange(len(options))]


def _cap(s):
    return s[0].upper() + s[1:] if s else s


NUM_WORDS = {
    0: "zero", 1: "one", 2: "two", 3: "three", 8: "eight", 10: "ten",
    15: "fifteen", 16: "sixteen", 28: "twenty-eight", 29: "twenty-nine",
    35: "thirty-five", 40: "forty", 50: "fifty", 70: "seventy", 100: "one hundred",
}


def _num(n, split):
    if split == "challenge" and n in NUM_WORDS:
        return NUM_WORDS[n]
    return str(n)


REFUND = {
    "train": {
        "fraud": ["the cardholder says the purchase was made by someone who took the card", "the buyer reports the charge came from a stolen wallet"],
        "duplicate": ["the same order was billed twice on the statement", "two identical captures posted for one checkout"],
        "not_received": ["the parcel never arrived at the delivery address", "the shipment is still missing after the promised date"],
        "defective": ["the item arrived cracked and cannot be used", "the product stopped working within days of opening"],
        "changed_mind": ["the buyer no longer wants the item and asked to send it back", "the customer changed plans and wants to return an unused item"],
        "vip": "the buyer is on the priority relationship list",
        "standard": "the buyer is on the ordinary relationship list",
        "refunded": "the same charge was already paid back last week",
        "not_refunded": "no earlier payback is recorded for this charge",
        "fulfilled": "the carrier scan shows the parcel was handed over",
        "not_fulfilled": "there is no carrier handoff scan",
        "claim": "the buyer first wrote that they simply no longer want the unused item",
        "days": "the request came {n} days after the charge",
        "prior": "earlier paybacks on this buyer: {n}",
        "amount": "the capture is {n}",
    },
    "selection": {
        "fraud": ["an unknown shopper used the saved card without permission", "the account owner denies making the purchase"],
        "duplicate": ["finance found a second identical debit for the same basket", "the ledger shows the order collected twice"],
        "not_received": ["tracking never showed a handoff and the box did not come", "the customer still has no package"],
        "defective": ["the unit failed immediately and is unusable", "the goods arrived broken"],
        "changed_mind": ["the buyer decided against keeping the unused goods", "the customer wants to undo a purchase they no longer need"],
        "vip": "this is a priority relationship account",
        "standard": "this is an ordinary relationship account",
        "refunded": "an earlier payback already closed this charge",
        "not_refunded": "the charge has not been paid back before",
        "fulfilled": "delivery was confirmed by the carrier",
        "not_fulfilled": "the carrier has no delivery confirmation",
        "claim": "the opening note says the buyer changed plans about an unused item",
        "days": "it has been {n} days since the charge",
        "prior": "previous paybacks recorded: {n}",
        "amount": "capture amount {n}",
    },
    "challenge": {
        "fraud": ["the person who paid says a stranger completed the checkout", "the owner of the card says the spend was not theirs"],
        "duplicate": ["the statement lists the same basket as two separate collections", "one order shows up as a pair of matching debits"],
        "not_received": ["nothing from that order has reached the address", "the expected package is still absent"],
        "defective": ["what arrived cannot be used because it came apart in the box", "the item quit as soon as it was opened"],
        "changed_mind": ["the buyer simply does not want the unused item anymore", "the customer wants to unwind a purchase after changing plans"],
        "vip": "the relationship desk treats this buyer as a preferred account",
        "standard": "the relationship desk treats this buyer as a regular account",
        "refunded": "a previous settlement already returned the money for this capture",
        "not_refunded": "there is no earlier settlement of this capture",
        "fulfilled": "the carrier record says the parcel was handed to the address",
        "not_fulfilled": "the carrier record has no handoff",
        "claim": "the first message from the buyer says they changed plans and no longer need the unused goods",
        "days": "the request landed {n} days after the charge",
        "prior": "the buyer has {n} earlier settlements on other orders",
        "amount": "the capture totals {n}",
    },
}


def render_refund(world, split, rng, person, org):
    b = REFUND[split]
    facts = []
    # compositional distractor: customer claim of changed mind, overridden by desk reason when different
    if world["reason"] != "changed_mind" and rng.random() < 0.7:
        facts.append(b["claim"])
        facts.append("the desk finding is different: " + _pick(rng, b[world["reason"]]))
    else:
        facts.append(_pick(rng, b[world["reason"]]))
    facts.append(b[world["tier"]])
    facts.append(b["refunded"] if world["already_refunded"] else b["not_refunded"])
    facts.append(b["fulfilled"] if world["fulfilled"] else b["not_fulfilled"])
    facts.append(b["days"].format(n=_num(int(world["days"]), split)))
    facts.append(b["prior"].format(n=_num(int(world["prior_refunds"]), split)))
    facts.append(b["amount"].format(n=f"{world['amount_minor'] / 100:.2f}"))
    world["rendered_facts"] = facts
    opener = {
        "train": f"Refund desk note from {person} at {org}.",
        "selection": f"Case intake written by {person} for {org}.",
        "challenge": f"Adjudication handoff prepared by {person} concerning {org}.",
    }[split]
    body = opener + " " + " ".join(_cap(f) + "." for f in facts)
    return body + "\nAdjudicate under Kestrel Refund Policy v1.0 and return strict JSON."


ACCESS = {
    "train": {
        "employee": "the requester is a current employee",
        "contractor": "the requester is a contractor",
        "vendor": "the requester is an outside vendor",
        "public": "the resource is public",
        "internal": "the resource is internal",
        "confidential": "the resource is confidential",
        "restricted": "the resource is restricted",
        "terminated": "the requester has been terminated",
        "active": "the requester is still active",
        "mgr": "manager approval is recorded",
        "no_mgr": "manager approval is not recorded",
        "mfa": "multi-factor enrollment is complete",
        "no_mfa": "multi-factor enrollment is missing",
        "train_ok": "required training is complete",
        "train_no": "required training is incomplete",
        "sponsor": "a sponsor is named",
        "no_sponsor": "no sponsor is named",
        "emerg": "the request is marked emergency",
        "no_emerg": "the request is not marked emergency",
        "ask": "the requester also asked for a faster review",
    },
    "selection": {
        "employee": "the person asking is on staff",
        "contractor": "the person asking is engaged as a contractor",
        "vendor": "the person asking represents a vendor",
        "public": "the target system is public",
        "internal": "the target system is internal",
        "confidential": "the target system is confidential",
        "restricted": "the target system is restricted",
        "terminated": "the person asking has left the company",
        "active": "the person asking is still with the company",
        "mgr": "a manager has approved the request",
        "no_mgr": "a manager has not approved the request",
        "mfa": "the second sign-in factor is enrolled",
        "no_mfa": "the second sign-in factor is not enrolled",
        "train_ok": "the security course is finished",
        "train_no": "the security course is unfinished",
        "sponsor": "an internal sponsor is listed",
        "no_sponsor": "no internal sponsor is listed",
        "emerg": "the ticket is flagged as an emergency",
        "no_emerg": "the ticket is not flagged as an emergency",
        "ask": "the note also asks for same-day handling",
    },
    "challenge": {
        "employee": "the ask comes from someone on the payroll",
        "contractor": "the ask comes from a worker engaged for a fixed project",
        "vendor": "the ask comes from a supplier representative",
        "public": "the requested area is open to anyone",
        "internal": "the requested area is for staff generally",
        "confidential": "the requested area holds customer files that stay inside the company",
        "restricted": "the requested area is the room only cleared operators may enter",
        "terminated": "the person asking has already been walked out",
        "active": "the person asking is still engaged",
        "mgr": "the line manager gave the go-ahead",
        "no_mgr": "the line manager has not given the go-ahead",
        "mfa": "the extra sign-in step is already in place",
        "no_mfa": "the extra sign-in step is not in place",
        "train_ok": "the required course was completed",
        "train_no": "the required course was left unfinished",
        "sponsor": "a staff member is standing behind the ask",
        "no_sponsor": "no staff member is standing behind the ask",
        "emerg": "the ask is raised because service is down right now",
        "no_emerg": "the ask is an ordinary request",
        "ask": "the note mentions that the requester wants a quick answer",
    },
}


def render_access(world, split, rng, person, org):
    b = ACCESS[split]
    facts = [
        b[world["employment"]],
        b[world["resource"]],
        b["terminated"] if world["terminated"] else b["active"],
        b["mgr"] if world["manager_approved"] else b["no_mgr"],
        b["mfa"] if world["mfa"] else b["no_mfa"],
        b["train_ok"] if world["training_complete"] else b["train_no"],
        b["sponsor"] if world["sponsor"] else b["no_sponsor"],
        b["emerg"] if world["emergency"] else b["no_emerg"],
    ]
    if rng.random() < 0.5:
        facts.insert(0, b["ask"])
    rng.shuffle(facts)
    world["rendered_facts"] = facts
    opener = {
        "train": f"Access request note from {person} about {org}.",
        "selection": f"Security intake written by {person} for {org}.",
        "challenge": f"Access handoff prepared by {person} concerning {org}.",
    }[split]
    body = opener + " " + " ".join(_cap(f) + "." for f in facts)
    return body + "\nDecide under Vespera Access Policy v1.0 and return strict JSON."


INS = {
    "train": {
        "none": "no one was hurt",
        "minor": "one person had a minor injury",
        "severe": "one person had a severe injury",
        "report": "an incident report is attached",
        "no_report": "no incident report is attached",
        "active": "the policy is active",
        "inactive": "the policy is not active",
        "fraud": "the narrative has a fraud signal",
        "no_fraud": "the narrative has no fraud signal",
        "notice": "notice arrived {n} days after the loss",
        "prior": "prior claims on file: {n}",
        "aside": "the caller also asked when an adjuster might phone",
    },
    "selection": {
        "none": "there were no injuries",
        "minor": "the injury was minor",
        "severe": "the injury was severe",
        "report": "a police report is on the file",
        "no_report": "no police report is on the file",
        "active": "coverage is in force",
        "inactive": "coverage has ended",
        "fraud": "the adjuster flagged a fraud concern",
        "no_fraud": "the adjuster flagged no fraud concern",
        "notice": "the loss was reported {n} days later",
        "prior": "earlier claims recorded: {n}",
        "aside": "the caller asked about rental coverage in passing",
    },
    "challenge": {
        "none": "nobody involved needed medical attention",
        "minor": "one person was shaken but walked away with a scrape",
        "severe": "one person was taken from the scene and kept overnight",
        "report": "the responding officer left a written account with the file",
        "no_report": "the responding officer left no written account with the file",
        "active": "premiums were current when the loss happened",
        "inactive": "premiums had stopped before the loss happened",
        "fraud": "parts of the story conflict with the photos",
        "no_fraud": "the story lines up with the photos",
        "notice": "the desk first heard about the loss {n} days afterward",
        "prior": "the file lists {n} earlier losses",
        "aside": "the caller wondered how long a review usually takes",
    },
}


def render_insurance(world, split, rng, person, org):
    b = INS[split]
    facts = [
        b[world["injury"]],
        b["report"] if world["report_present"] else b["no_report"],
        b["active"] if world["policy_active"] else b["inactive"],
        b["notice"].format(n=_num(int(world["notice_days"]), split)),
        b["prior"].format(n=_num(int(world["prior_claims"]), split)),
        b["fraud"] if world["fraud_signal"] else b["no_fraud"],
    ]
    if rng.random() < 0.6:
        facts.append(b["aside"])
    rng.shuffle(facts)
    world["rendered_facts"] = facts
    opener = {
        "train": f"Claim narrative taken by {person} for {org}.",
        "selection": f"Claim intake written by {person} for {org}.",
        "challenge": f"Claim handoff prepared by {person} concerning {org}.",
    }[split]
    body = opener + " " + " ".join(_cap(f) + "." for f in facts)
    return body + "\nTriage under Insurance Claim Triage Policy v1.0 and return strict JSON."


def _world_refund(rng):
    return {
        "reason": _pick(rng, ["fraud", "duplicate", "not_received", "defective", "changed_mind"]),
        "days": rng.choice([3, 10, 16, 28, 40, 50, 70, 100]),
        "tier": _pick(rng, ["standard", "vip"]),
        "prior_refunds": rng.choice([0, 0, 1, 2, 3]),
        "fulfilled": rng.random() < 0.5,
        "already_refunded": rng.random() < 0.18,
        "amount_minor": rng.choice([4500, 18000, 90000, 260000, 480000]),
    }


def _world_access(rng):
    return {
        "employment": _pick(rng, ["employee", "contractor", "vendor"]),
        "resource": _pick(rng, ["public", "internal", "confidential", "restricted"]),
        "terminated": rng.random() < 0.12,
        "manager_approved": rng.random() < 0.55,
        "mfa": rng.random() < 0.6,
        "training_complete": rng.random() < 0.6,
        "sponsor": rng.random() < 0.5,
        "emergency": rng.random() < 0.2,
    }


def _world_insurance(rng):
    return {
        "injury": _pick(rng, ["none", "minor", "severe"]),
        "report_present": rng.random() < 0.55,
        "policy_active": rng.random() < 0.82,
        "notice_days": rng.choice([2, 8, 15, 29, 35, 50]),
        "prior_claims": rng.choice([0, 1, 2, 3]),
        "fraud_signal": rng.random() < 0.25,
    }


FAMILIES = {
    "kestrel_refund_adjudication": ("kestrel_refund_policy_v1.yaml", _world_refund, solve_refund, render_refund),
    "vespera_access_approval": ("vespera_access_policy_v1.yaml", _world_access, solve_access, render_access),
    "insurance_claim_triage": ("insurance_triage_policy_v1.yaml", _world_insurance, solve_insurance, render_insurance),
}



def _anchors_from_held(out_dir: Path) -> None:
    """Gold anchors must come from held-out rows, not train copies."""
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
        import hashlib
        entry["sha256"] = hashlib.sha256(anchor_path.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

def migrate_policy_family(family: str, seed: int, n_train: int = 1600, n_sel: int = 200, n_ch: int = 300) -> dict[str, Any]:
    spec_name, world_fn, solver, renderer = FAMILIES[family]
    spec, s_sha = _load_spec(spec_name)
    out_dir = ROOT / 'out' / 'policy_judgment' / family
    splits = [('train', n_train, 'train'), ('selection', n_sel, 'eval'), ('challenge', n_ch, 'eval')]
    cands = []
    for sp, n, repo_sp in splits:
        for i in range(n):
            rng = seeded_rng(seed, family, sp, i)
            faker = make_faker(seed, family, sp, 'f0', i)
            world = world_fn(rng)
            person = faker.name()
            org = faker.company()
            prompt = renderer(world, sp, rng, person, org)
            sol = solver(world, spec)
            cands.append(CandidateRow(
                row_id=f'syn-{family[:10]}-{sp}-{i:05d}', split=sp, repo_split=repo_sp,
                difficulty=('easy', 'medium', 'hard')[i % 3], surface_form='narrative',
                prompt=prompt, world=world, solve=sol, protected_tokens=list(sol.dependencies),
            ))
    te, ch, prov, quar, acc = run_per_row_gates(cands, lambda w: solver(w, spec), spec['version'], s_sha, seed)
    by_id = {c.row_id: c for c in acc}
    for row in prov:
        cand = by_id.get(row['id'])
        if cand is not None:
            hidden = {k: v for k, v in cand.world.items() if k != 'rendered_facts'}
            row['hidden_world'] = hidden
            row['solved_target'] = cand.solve.target_obj
    result = _save_family(
        out_dir, family, 'support-escalation', seed,
        f'generators/rule_specs/{spec_name}', spec['version'], s_sha,
        te, ch, prov, quar, acc,
        ['Policy-judgment family. Label is solved from hidden world state through the versioned spec. The prompt renders the situation without naming the decision.'],
    )
    hidden_path = out_dir / 'hidden_state.jsonl'
    with hidden_path.open('w', encoding='utf-8') as fh:
        for cand in acc:
            fh.write(json.dumps({'id': cand.row_id, 'hidden_world': {k: v for k, v in cand.world.items() if k != 'rendered_facts'}, 'rule_id': cand.solve.rule_id, 'target': cand.solve.target_obj}, sort_keys=True) + '\n')
    _anchors_from_held(out_dir)
    result['quarantined'] = len(quar)
    result['accepted'] = len(acc)
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, default=20261230)
    ap.add_argument('--families', nargs='+', default=list(FAMILIES))
    args = ap.parse_args()
    out = [migrate_policy_family(f, args.seed) for f in args.families]
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
