"""Migrated Gold-Standard World -> Solve -> Render generators for vespera_support & support_escalation."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from generators.common.rng import make_faker
from generators.gold_core.migrated_private import _load_spec, _save_family
from generators.gold_core.pipeline import (
    CandidateRow,
    SolveResult,
    inject_safe_noise,
    run_per_row_gates,
    seeded_rng,
)


def solve_vespera_support(world: dict[str, Any], spec: dict[str, Any]) -> SolveResult:
    """Reference solver reading ONLY support_policy_v2.yaml (13 rules)."""
    rules_by_event = {r["event"]: r for r in spec["rules"]}
    ev = world["event_key"]
    r = rules_by_event[ev]
    tgt = {
        "category": r["category"],
        "needs_human": r["needs_human"],
        "priority": r["priority"],
        "queue": r["queue"],
        "sla_hours": r["sla_hours"],
    }
    deps = [world["account_tag"], world["symptom_phrase"]]
    return SolveResult(target_obj=tgt, dependencies=deps, uniqueness_ok=True, rule_id=r["id"])


# Split-disjoint natural-language symptom banks for all 13 rules in support_policy_v2.yaml
SYMPTOMS_BY_SPLIT: dict[str, dict[str, list[str]]] = {
    "train": {
        "account_takeover": ["workspace signing keys were rotated outside our maintenance window", "unauthorized administrator added an unknown SAML IdP overnight"],
        "data_exposure": ["export archive URL is returning private rows without an active session", "customer CSV dump became downloadable over a public bucket link"],
        "fraud_charge": ["hundreds of rapid card-testing authorizations are hitting our checkout sandbox", "stolen corporate debit numbers are cycling through our billing webhook"],
        "fed_escalation": ["federal agency compliance officer requested an immediate FedRAMP audit log", "government contracting desk needs signed NIST boundary evidence today"],
        "vip_api_error": ["enterprise production webhook pipeline is returning sustained HTTP 502 errors", "mission-critical checkout sync for our flagship account is timing out"],
        "vip_billing": ["flagship enterprise renewal invoice has a disputed multi-year true-up charge", "executive sponsor flagged an unexpected six-figure seat overage line"],
        "refund_status": ["prorated seat credit has still not settled into our corporate checking account", "waiting for our duplicate-billing reversal to post back to the card"],
        "invoice_question": ["could finance add our European VAT registration to this monthly statement", "bookkeeper asked for a breakdown of municipal tax on line two"],
        "payment_method": ["we want to switch monthly autopay from wire transfer to ACH debit", "where do we upload a signed SEPA mandate to replace our expired Visa"],
        "upgrade": ["looking to add sixty collaborator seats and move onto the Business tier", "ready to expand our active subscription with forty pro licenses"],
        "plan_quote": ["procurement team needs a formal three-year enterprise commercial quote", "finance requested an annual volume discount proposal for 250 seats"],
        "mfa_help": ["employee replaced their phone and lost all six-digit authenticator codes", "team member needs a backup TOTP recovery reset after hardware swap"],
        "api_error_or_crash": ["POST /v2/ledger/export fails with an unhandled HTTP 500 stacktrace", "desktop client exits with SIGABRT whenever importing a large CSV"],
    },
    "selection": {
        "account_takeover": ["unknown actor swapped our tenant SSO certificate before dawn", "unexpected root API token was minted from an unapproved ASN"],
        "data_exposure": ["unauthenticated visitors can fetch confidential export bundles via share URL", "staging snapshot endpoint leaked customer emails without auth"],
        "fraud_charge": ["organized card-testing burst is flooding our payment gateway", "repeated unauthorized micro-charges appeared across merchant test accounts"],
        "fed_escalation": ["federal contracting officer asked for immediate FISMA control attestation", "public-sector security reviewer escalated an urgent agency audit ticket"],
        "vip_api_error": ["dedicated enterprise cluster is throwing 503 failures during peak batch", "priority tenant ingestion API has been stalled for twenty minutes"],
        "vip_billing": ["strategic enterprise CFO questioned a quarterly platform overage invoice", "premier account renewal bill shows an unapproved add-on line item"],
        "refund_status": ["checking when our canceled seat credit will hit our bank statement", "still awaiting settlement of last week's billing overcharge refund"],
        "invoice_question": ["accounting needs our updated PO reference printed on April's statement", "can you clarify the currency conversion line on our recent receipt"],
        "payment_method": ["need to transition recurring billing from corporate Amex to direct debit", "how do we update our expired credit card on the billing portal"],
        "upgrade": ["want to step up from Starter to Team plan and add thirty users", "expanding our workspace headcount and need immediate Business tier upgrade"],
        "plan_quote": ["vendor management asked for a formal multi-year enterprise pricing sheet", "evaluating enterprise tier and need a written quote for 400 seats"],
        "mfa_help": ["analyst wiped their handset and cannot pass two-factor login", "locked out of two-step verification after switching mobile devices"],
        "api_error_or_crash": ["batch upload endpoint returns a 500 internal error on UTF-8 files", "macOS companion app crashes immediately upon opening workspace settings"],
    },
    "challenge": {
        "account_takeover": ["foreign IP hijacked an owner login and disabled our SSO enforcement", "rogue session rotated production OAuth secrets without approval"],
        "data_exposure": ["anonymous callers can read tenant backup archives through an exposed link", "misconfigured report permalink is serving private ledger rows publicly"],
        "fraud_charge": ["automated botnet is running rapid stolen-card probes on our billing API", "spike of fraudulent authorization attempts hit our merchant endpoint"],
        "fed_escalation": ["federal agency CISO demanded an urgent FedRAMP incident package", "defense contractor compliance lead escalated a mandatory federal review"],
        "vip_api_error": ["flagship enterprise sync jobs are failing with persistent 504 gateway timeouts", "top-tier customer real-time ledger API has been down since market open"],
        "vip_billing": ["enterprise procurement VP disputed a $48,000 annual true-up statement", "premier tier finance lead flagged a double-billed enterprise contract"],
        "refund_status": ["following up on when our approved prorated credit will reach our bank", "duplicate charge refund was promised five days ago and has not arrived"],
        "invoice_question": ["please explain the regional sales tax percentage on our March bill", "our auditor needs a corrected PDF receipt showing our tax ID"],
        "payment_method": ["we need to move our subscription from manual wire to automated ACH", "replacing our primary corporate card on file for next month's renewal"],
        "upgrade": ["ready to upgrade our workspace to Business and provision fifty new seats", "team is scaling up and wants to move onto the higher collaborator plan"],
        "plan_quote": ["sourcing committee requires an official three-year enterprise RFP quote", "requesting custom enterprise volume pricing for 300 global seats"],
        "mfa_help": ["new laptop migration left our engineer without two-factor recovery codes", "staff member lost their hardware security key and needs MFA reset"],
        "api_error_or_crash": ["GET /v2/reports/summary throws an unhandled 500 null-pointer exception", "Windows desktop tool terminates unexpectedly while parsing multi-sheet XLSX"],
    },
}


def migrate_support_family(family: str, out_dir: Path, seed: int, n_train: int = 2000, n_sel: int = 250, n_ch: int = 400) -> dict[str, Any]:
    spec, s_sha = _load_spec("support_policy_v2.yaml")
    splits = [("train", n_train, "train"), ("selection", n_sel, "eval"), ("challenge", n_ch, "eval")]
    events = [r["event"] for r in spec["rules"]]
    surfaces_by_split = {
        "train": ["email", "chat", "semi_structured"],
        "selection": ["email", "table_note"],
        "challenge": ["free_prose", "table_note"],  # compositional surface-form holdout!
    }
    diffs = ("easy", "medium", "hard")
    cands: list[CandidateRow] = []

    for sp, n, repo_sp in splits:
        for i in range(n):
            rng = seeded_rng(seed, f"{family}_v3", sp, i)
            faker = make_faker(seed, f"{family}_v3", sp, "f0", i)
            ev = events[i % len(events)]
            diff = diffs[i % len(diffs)]
            surf = rng.choice(surfaces_by_split[sp])
            symptom = rng.choice(SYMPTOMS_BY_SPLIT[sp][ev])
            prefix = "FED-" if ev == "fed_escalation" else ("VIP-" if ev in ("vip_api_error", "vip_billing") else "STD-")
            acct_tag = f"{prefix}{rng.randint(10000,99999)}"
            co = faker.company()
            world = {"event_key": ev, "account_tag": acct_tag, "company": co, "symptom_phrase": symptom, "reporter": faker.name()}
            sol = solve_vespera_support(world, spec)

            override = " (Initial auto-triage guessed low-priority general queue, but customer detail below supersedes that.)" if diff == "hard" else ""
            distractor = f" Prior closed ticket TKT-{rng.randint(1000,9999)} was unrelated." if diff in ("medium", "hard") else ""

            if surf == "email":
                body = f"Support Email from {world['reporter']} ({co}, Account {acct_tag}):{override} {symptom}.{distractor}"
            elif surf == "chat":
                body = f"Live chat [{acct_tag} / {co}] {world['reporter']}: {symptom}.{override}{distractor}"
            elif surf == "semi_structured":
                body = f"Account={acct_tag} | Org={co} | Contact={world['reporter']} | Issue={symptom}.{override}{distractor}"
            elif surf == "table_note":
                body = f"Incoming Triage Ticket{override}\n- Account: {acct_tag} ({co})\n- Reporter: {world['reporter']}\n- Summary: {symptom}{distractor}"
            else:
                body = f"Escalation handoff for {co} under account {acct_tag}:{override} {world['reporter']} reported that {symptom}.{distractor}"

            protected = sol.dependencies + [co, world["reporter"]]
            body = inject_safe_noise(body, protected, rng, rate=0.012 if diff != "easy" else 0.0)
            prompt = f"{body}\nClassify and route under Vespera Support Policy v{spec['version']} as strict JSON."
            cands.append(CandidateRow(
                row_id=f"syn-{family[:8]}-{sp}-{i:05d}", split=sp, repo_split=repo_sp,
                difficulty=diff, surface_form=surf, prompt=prompt, world=world, solve=sol, protected_tokens=protected,
            ))

    te, ch, prov, quar, acc = run_per_row_gates(cands, lambda w: solve_vespera_support(w, spec), spec["version"], s_sha, seed)
    return _save_family(
        out_dir, family, "support-escalation", seed,
        "generators/rule_specs/support_policy_v2.yaml", spec["version"], s_sha,
        te, ch, prov, quar, acc,
        [f"Migrated {family} to Gold-Standard World->Solve->Render (13-rule single-source-of-truth YAML, split-disjoint symptoms + compositional surface-form holdouts)."],
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261230)
    args = ap.parse_args()
    res = [
        migrate_support_family("vespera_support", ROOT / "out" / "high_roi_private" / "vespera_support", args.seed),
        migrate_support_family("support_escalation", ROOT / "out" / "text" / "support_escalation", args.seed + 17),
    ]
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
