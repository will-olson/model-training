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



TRAIN_HARD_SURFACES = {
    "account_takeover": ["a person who is not on our staff is now operating the owner seat and changed the sign-in trust settings", "control of the owner login moved to an operator we cannot identify"],
    "data_exposure": ["records meant to stay inside the tenant are opening for visitors who never authenticated", "files restricted to signed-in staff are readable by people outside the company"],
    "fraud_charge": ["many tiny payment tries arrived together using buyer numbers that are not theirs", "a cluster of small authorization tries came from unrecognized buyers"],
    "fed_escalation": ["the public-sector desk wants its oversight packet before the review closes", "an agency reviewer escalated a mandatory oversight item"],
    "vip_api_error": ["the flagship tenant cannot finish its overnight sync and the feed stays stalled", "the strategic account cannot reach its live ledger feed since the open"],
    "vip_billing": ["the strategic account contests a large annual adjustment on the renewal", "the premier customer's controller says the renewal statement differs from the signed deal"],
    "refund_status": ["the money for the cancelled seats has still not come back to us", "the promised return of the repeated payment has not landed"],
    "invoice_question": ["they want an explanation of why the regional percentage changed on the March statement", "their reviewer needs a corrected statement showing the registration number"],
    "payment_method": ["they want future collections pulled from the bank instead of a manual transfer", "they want to change how the monthly amount is collected before the next renewal"],
    "upgrade": ["they want the larger plan and room for fifty more colleagues", "the team is growing and wants the next tier with room for more people"],
    "plan_quote": ["the buying committee needs a written multi-year commercial figure", "they need the commercial numbers for three hundred people across regions"],
    "mfa_help": ["after a laptop move our engineer cannot finish the second sign-in step", "a staff member no longer has the device that confirms sign-in"],
    "api_error_or_crash": ["the summary endpoint returns an unexpected server failure instead of the report", "the desktop tool shuts itself down while opening a multi-sheet workbook"],
}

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
        "account_takeover": ["someone outside our staff began acting as the workspace owner and changed who is trusted to sign people in", "an unfamiliar operator assumed control of the owner seat and replaced the trust material we rely on"],
        "data_exposure": ["people with no login are opening files that should stay inside the tenant", "a shared location is handing private records to visitors who never signed in"],
        "fraud_charge": ["a burst of tiny payment probes is cycling through numbers that do not belong to the buyers", "many small authorization attempts arrived together from buyers we do not recognize"],
        "fed_escalation": ["the agency desk wants the control package before their review window closes", "a public-sector reviewer escalated a mandatory oversight request"],
        "vip_api_error": ["the flagship tenant cannot complete its overnight sync and the pipeline stays stalled", "the strategic account's live ledger feed has been unavailable since the open"],
        "vip_billing": ["the strategic account's finance lead contests a large annual adjustment on the renewal", "the premier customer's controller says the renewal statement does not match the signed deal"],
        "refund_status": ["we are still waiting for the money from the cancelled seats to come back to us", "the promised return of the duplicate payment has not landed"],
        "invoice_question": ["they want an explanation of why the regional percentage changed on the March statement", "our reviewer needs a corrected statement that shows our registration number"],
        "payment_method": ["we want future collections pulled straight from the bank instead of a manual transfer", "they want to switch how the monthly amount is collected before the next renewal"],
        "upgrade": ["we want to move onto the larger plan and bring on fifty more colleagues", "the team is growing and wants the next tier with room for more people"],
        "plan_quote": ["the buying committee needs a written multi-year commercial figure before they decide", "they need the commercial numbers for three hundred people across regions"],
        "mfa_help": ["after moving to a new laptop our engineer cannot complete the second login step", "a staff member no longer has the device that confirms sign-in and needs that step reset"],
        "api_error_or_crash": ["the summary endpoint returns an unexpected server failure instead of the report", "the desktop tool shuts itself down while opening a multi-sheet workbook"],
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
            if sp == "train" and i % 2 == 1:
                symptom = TRAIN_HARD_SURFACES[ev][i % len(TRAIN_HARD_SURFACES[ev])]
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
            body = inject_safe_noise(body, protected, rng, rate=0.0)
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
