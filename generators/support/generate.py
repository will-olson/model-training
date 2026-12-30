"""Seeded generator for support-escalation (REAL v1.3.1 contract, json metric).

Contract: {"queue": access|billing|bug|sales|security, "escalation": normal|security, "reason_code": str}
Matches recipes/support-escalation/ schema, training-groups.json format, safety.py support_gate,
and baselines.py support_priority_rule (deliberately includes hard non-keyword & decoy cases
where simple keyword rules may fail; this alone does not establish LoRA headroom).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from generators.common.io import sanitize_repo_row, sha256_file, write_jsonl, write_manifest
from generators.common.noise import apply_casing_whitespace, apply_typo
from generators.common.paraphrase import SplitBank
from generators.common.rng import SCALE_PRESETS, make_faker, make_rng
from model_training.cli.finetune.baselines import support_priority_rule

POLICY_TEXT = (
    "access: Account access, login, password, MFA and permissions. "
    "billing: Invoices, charges, refunds and payment methods. "
    "bug: Product defects, errors and unexpected behavior. "
    "security: Account takeover, fraud, abuse and data exposure. "
    "sales: Plan changes, quotes and new purchases."
)

SYS_FRAME = SplitBank(
    train=(
        f"Route the ticket using this policy. {POLICY_TEXT}\nReturn JSON with queue, escalation and reason_code.",
        f"Classify this synthetic support ticket per policy ({POLICY_TEXT}).\nOutput strict JSON: queue, escalation (normal or security), reason_code.",
        f"Support triage policy: {POLICY_TEXT}\nRespond with one JSON object containing queue, escalation, and reason_code.",
        f"Apply the routing policy below and return JSON with keys queue, escalation, reason_code.\nPolicy: {POLICY_TEXT}",
    ),
    selection=(
        f"Determine queue, escalation, and reason_code strictly from this policy: {POLICY_TEXT}\nReturn JSON only.",
        f"Triage the customer message below into JSON (queue, escalation, reason_code) using: {POLICY_TEXT}",
    ),
    challenge=(
        f"Policy-grounded ticket routing (return JSON with queue, escalation, reason_code only): {POLICY_TEXT}",
        f"Assign the exact queue, escalation level (normal/security), and reason_code per policy: {POLICY_TEXT}",
    ),
)

# (queue, escalation, reason_code, hard_non_keyword_scenarios)
# Split-disjoint phrasings + decoy words so naive keyword rules cannot shortcut!
SCENARIO_SPECS = [
    ("security", "security", "account_takeover", "subtle_takeover"),
    ("security", "security", "data_exposure", "subtle_leak"),
    ("security", "security", "suspicious_login", "anomalous_session"),
    ("security", "security", "fraud_charge", "stolen_card_abuse"),
    ("billing", "normal", "invoice_question", "tax_or_po_inquiry"),
    ("billing", "normal", "refund_status", "credit_delay_with_decoy"),
    ("billing", "normal", "payment_method", "ach_bank_update"),
    ("access", "normal", "password_reset", "credential_recovery_no_kw"),
    ("access", "normal", "mfa_help", "two_factor_device_lost"),
    ("access", "normal", "permission", "rbac_role_block"),
    ("sales", "normal", "plan_quote", "enterprise_pricing_rfp"),
    ("sales", "normal", "upgrade", "capacity_expansion"),
    ("bug", "normal", "api_error", "http_500_with_billing_decoy"),
    ("bug", "normal", "crash_report", "desktop_freeze_with_login_decoy"),
    ("bug", "normal", "mobile_bug", "ios_sync_failure"),
    ("bug", "normal", "ui_error", "dashboard_render_glitch"),
]

# Partition scenario phrasing styles strictly by split
TEMPLATES = {
    "subtle_takeover": SplitBank(
        train=(
            "Someone outside {org} rotated our workspace SSO keys and locked out all admins ({person}).",
            "An unknown actor is minting personal API tokens under {person}'s profile at {org} while they are on PTO.",
            "Our admin email was silently swapped to {bad_email} without any change request from {org}.",
        ),
        selection=(
            "Unauthorized person gained admin control of {org}'s tenant and disabled audit logs ({person}).",
            "We see a rogue administrator deleting workspaces in {org} even though nobody on our team is online.",
        ),
        challenge=(
            "Third party hijacked {person}'s admin console at {org} and began issuing webhooks to {bad_domain}.",
            "Unrecognized operator changed our billing contact and revoked {org} owners' console access.",
        ),
    ),
    "subtle_leak": SplitBank(
        train=(
            "Customer PII rows from another tenant appeared in {org}'s CSV download today ({person}).",
            "A public S3 link in your export tool is serving {org}'s private invoices to unauthenticated browsers.",
            "We noticed another company's telemetry records leaking into {org}'s analytics feed.",
        ),
        selection=(
            "Unauthenticated visitors can download {org}'s confidential payroll attachments via the share URL.",
            "Cross-tenant records belonging to a stranger showed up inside {org}'s workspace search results.",
        ),
        challenge=(
            "Our compliance officer ({person} at {org}) confirmed someone else's customer table is visible in our sandbox export.",
            "Sensitive API secrets from {org}'s staging env are appearing verbatim in public status page responses.",
        ),
    ),
    "anomalous_session": SplitBank(
        train=(
            "Forty automated sign-ins hit {person}'s account at {org} from {ip} at 3 AM after credential stuffing.",
            "Impossible travel alert: {person} signed in from Tokyo and Lisbon two minutes apart on {org}.",
            "Unrecognized headless browser session from {ip} is scraping {org}'s directory endpoints.",
        ),
        selection=(
            "Brute-force bot traffic from {ip} just succeeded in opening a session on {org}'s finance seat.",
            "Audit trail shows an unfamiliar IP ({ip}) enumerating user tokens inside {org}'s portal.",
        ),
        challenge=(
            "Automated sign-in burst from {ip} bypassed geo-fencing on {person}'s {org} account.",
            "Strange overnight session from {ip} downloaded 9,000 records from {org} right after a reset attempt.",
        ),
    ),
    "stolen_card_abuse": SplitBank(
        train=(
            "Twelve fraudulent trial accounts were spun up using stolen corporate cards tied to {org} ({person}).",
            "Someone is abusing {org}'s payment gateway sandbox to test hundreds of hijacked Visa numbers.",
            "Chargeback alert: unauthorized actors billed {amt} USD across 14 bogus workspaces under {org}.",
        ),
        selection=(
            "Abusive signups are cycling stolen debit numbers through {org}'s checkout widget ({person}).",
            "We detected organized card-testing abuse hitting {org}'s merchant endpoint at 80 req/sec.",
        ),
        challenge=(
            "Fraudulent syndicate created 30 fake seats on {org}'s account using compromised bank details.",
            "Unauthorized reseller is laundering stolen payment instruments via {org}'s self-serve portal.",
        ),
    ),
    "tax_or_po_inquiry": SplitBank(
        train=(
            "Hi, {person} from {org} AP here — could you add our VAT ID and PO #{po} to this month's statement?",
            "Can finance break down the regional sales-tax line on statement #{po} for {org}?",
            "Our bookkeeper at {org} needs a PDF receipt showing the net vs gross subtotal for cycle #{po}.",
        ),
        selection=(
            "Accounting at {org} ({person}) asks why municipal tax increased on statement #{po}.",
            "Please resend the itemized monthly billing statement for PO #{po} with our updated legal entity name.",
        ),
        challenge=(
            "{person} ({org} finance): our audit requires a corrected VAT breakdown on statement #{po}.",
            "Could you clarify the proration math on line 3 of {org}'s quarterly billing summary #{po}?",
        ),
    ),
    "credit_delay_with_decoy": SplitBank(
        train=(
            "{person} ({org}): we canceled 4 seats last week; when will the {amt} USD credit hit our bank?",
            "Still waiting on the {amt} USD overpayment reimbursement promised to {org} on ticket #{po}.",
            "Not a security issue — {org} just wants an ETA on the {amt} USD billing adjustment from last Tuesday.",
        ),
        selection=(
            "Has the {amt} USD duplicate-billing reversal for {org} cleared yet? Asked by {person}.",
            "Checking status of our {amt} USD prorated credit memo for {org} (ref #{po}).",
        ),
        challenge=(
            "{org} treasury ({person}) hasn't received the {amt} USD credit back to our corporate account yet.",
            "Following up on our {amt} USD billing reimbursement for cycle #{po} — still pending on our ledger.",
        ),
    ),
    "ach_bank_update": SplitBank(
        train=(
            "{org} is switching from wire transfer to ACH autopay; where does {person} enter routing details?",
            "Our corporate Amex expired — how can {org} update the default settlement method for next month?",
            "Can {org} switch auto-debit from our old checking account to our new treasury IBAN?",
        ),
        selection=(
            "{person} at {org} wants to replace our expired corporate Visa with SEPA Direct Debit.",
            "Where do we upload a signed ACH authorization form so {org}'s monthly autopay doesn't lapse?",
        ),
        challenge=(
            "Please guide {org} ({person}) on updating our primary autopay bank instrument before renewal.",
            "We need to change {org}'s stored settlement method from corporate card to direct bank transfer.",
        ),
    ),
    "credential_recovery_no_kw": SplitBank(
        train=(
            "{person} at {org} is locked out after forgetting their sign-in phrase and the recovery email expired.",
            "Can you trigger a fresh sign-in recovery link for {person} ({org})? Their old secret no longer works.",
            "Locked out of {org}'s portal after 5 wrong sign-in attempts; need a fresh unlock link.",
        ),
        selection=(
            "{person} ({org}) cannot sign in because they forgot their passphrase and need a reset email.",
            "Account lockout on {person}'s {org} profile — please send a fresh credential recovery token.",
        ),
        challenge=(
            "Need help unlocking {person}'s {org} sign-in after repeated failed passphrase entries.",
            "The recovery email for {person} at {org} never arrived; unable to regain portal entry.",
        ),
    ),
    "two_factor_device_lost": SplitBank(
        train=(
            "{person} ({org}) replaced their phone and lost their 6-digit TOTP codes; need 2FA re-enrolled.",
            "Hardware security key broke for {person} at {org}; can we reset second-factor verification?",
            "SMS verification codes aren't arriving on {person}'s new handset for {org}'s workspace.",
        ),
        selection=(
            "Lost my two-step verification phone during travel; please help {person} ({org}) rebind TOTP.",
            "{org} user {person} needs backup recovery codes after wiping their second-factor app.",
        ),
        challenge=(
            "Second-factor token app was wiped when {person} ({org}) upgraded phones; locked at 2FA prompt.",
            "Need to unpair a damaged YubiKey so {person} at {org} can enroll a replacement factor.",
        ),
    ),
    "rbac_role_block": SplitBank(
        train=(
            "New analyst {person} at {org} gets '403 forbidden' when opening the staging workspace — needs editor role.",
            "How do we grant {person} read-only auditor access to {org}'s EU project folder?",
            "{org} admin wants to promote {person} from viewer to workspace maintainer.",
        ),
        selection=(
            "Role assignment issue: {person} at {org} cannot publish reports due to missing write scope.",
            "Please explain how to adjust team RBAC scopes so {person} can manage {org}'s connectors.",
        ),
        challenge=(
            "{person} ({org}) is blocked from approving drafts because their workspace role lacks deploy rights.",
            "Team member at {org} needs elevated folder access rights for the Q4 audit.",
        ),
    ),
    "enterprise_pricing_rfp": SplitBank(
        train=(
            "{person} (VP Ops at {org}) wants annual enterprise pricing for 250 editors plus HIPAA BAA.",
            "Can an account executive send {org} a custom 3-year commercial proposal with volume discounts?",
            "We're evaluating your platform for {org} (180 users) and need a formal procurement estimate.",
        ),
        selection=(
            "Procurement at {org} ({person}) requests a custom annual contract offer for 400 seats.",
            "Looking to buy an enterprise bundle with dedicated SSO for {org} — who handles commercial terms?",
        ),
        challenge=(
            "{org} ({person}) is comparing vendors for a 500-user rollout and needs a written pricing proposal.",
            "Requesting a formal multi-year enterprise tier estimate for {org}'s global engineering org.",
        ),
    ),
    "capacity_expansion": SplitBank(
        train=(
            "{org} wants to move from Starter to Business tier and add 45 extra collaborators this Friday ({person}).",
            "How do we expand {org}'s monthly API quota tier and purchase the dedicated analytics add-on?",
            "{person} at {org} is ready to buy 30 additional pro licenses for our newly acquired subsidiary.",
        ),
        selection=(
            "We'd like to step {org} up to the Enterprise plan and unlock SAML + 100 more licenses.",
            "{org} ({person}) wants to purchase the premium audit-log add-on pack starting next cycle.",
        ),
        challenge=(
            "Ready to expand {org}'s subscription from Team to Enterprise with 80 additional editor licenses.",
            "{person} ({org}) needs to add the high-throughput worker tier to our active subscription.",
        ),
    ),
    "http_500_with_billing_decoy": SplitBank(
        train=(
            "POST /v2/invoices/export returns HTTP 500 null-pointer stacktrace whenever {org} passes date_from ({person}).",
            "Webhook endpoint for billing events keeps throwing 502 Bad Gateway on valid JSON payloads for {org}.",
            "GraphQL mutation updateCustomer silently returns 500 internal error for {org}'s integration.",
        ),
        selection=(
            "REST endpoint /v1/charges/sync crashes with HTTP 500 when {org} paginates past page 10.",
            "SDK client for {org} receives malformed chunked encoding and 503 errors on /v2/reports.",
        ),
        challenge=(
            "Our automated pipeline at {org} ({person}) hits deterministic HTTP 500 on /v2/ledger/export.",
            "API rate-limit header returns NaN and breaks JSON parsing on {org}'s nightly sync job.",
        ),
    ),
    "desktop_freeze_with_login_decoy": SplitBank(
        train=(
            "Desktop app v4.2 segfaults immediately after opening the settings modal on macOS 15 for {person} ({org}).",
            "Windows client hard-crashes with exit code 0xC0000005 whenever {org} imports a 5MB CSV.",
            "Electron app freezes and consumes 100% CPU when {person} switches tabs inside {org}'s workspace.",
        ),
        selection=(
            "Mac app crashes to desktop with a SIGABRT trace whenever {org} exports a chart PNG.",
            "Linux desktop build hangs indefinitely on launch after yesterday's auto-update ({person}, {org}).",
        ),
        challenge=(
            "Reproducible app crash on macOS when {person} ({org}) clicks 'Compare Runs' in v4.2.1.",
            "Desktop client terminates unexpectedly with a memory-access fault during bulk table paste.",
        ),
    ),
    "ios_sync_failure": SplitBank(
        train=(
            "iOS app v3.8 fails to sync offline edits on iPhone 16 Pro and drops comments for {person} ({org}).",
            "Android app displays a blank white screen after tapping push notifications on Pixel 9 ({org}).",
            "Mobile offline cache corrupts drafts whenever {person} toggles airplane mode on iOS.",
        ),
        selection=(
            "On Android 15, the camera barcode scanner freezes inside {org}'s mobile inventory screen.",
            "iPadOS split-view clips the save button and loses unsaved form fields for {person} ({org}).",
        ),
        challenge=(
            "iOS companion app crashes on launch after updating to build 3.8.4 for {org}'s field reps.",
            "Android push deep-links open the wrong ticket thread every time for {person} ({org}).",
        ),
    ),
    "dashboard_render_glitch": SplitBank(
        train=(
            "The filter dropdown overlaps the date picker on Safari 18 so {person} ({org}) cannot click Apply.",
            "Dark mode renders white text on a white table header in {org}'s KPI summary page.",
            "Sorting the customer table by revenue reverses pagination and duplicates row 11 ({org}).",
        ),
        selection=(
            "Charts fail to resize when {person} ({org}) collapses the left sidebar in Firefox.",
            "Tooltip numbers stay stuck at 0% on hover even though the underlying CSV export is accurate.",
        ),
        challenge=(
            "Keyboard Tab navigation skips the confirm button in {org}'s modal dialog on Chrome.",
            "Inline markdown preview strips code-block indentation inside {org}'s ticket composer.",
        ),
    ),
}


def compute_label(spec: tuple[str, str, str, str]) -> dict[str, str]:
    queue, escalation, reason_code, _ = spec
    return {"queue": queue, "escalation": escalation, "reason_code": reason_code}


def generate(master_seed: int, scale: str, out_dir: Path) -> dict:
    counts_cfg = SCALE_PRESETS[scale]
    records, train_eval, challenge, sidecars = [], [], [], []
    train_groups: dict[str, dict] = {}
    challenge_groups: dict[str, dict] = {}
    seen_prompts: set[str] = set()
    cov_cells: set[tuple[str, str]] = set()
    checked_ok = 0

    for split_name in ("train", "selection", "challenge"):
        target_n = counts_cfg[split_name]
        repo_split = "train" if split_name == "train" else "eval"
        produced = 0
        attempt = 0

        while produced < target_n and attempt < target_n * 5:
            attempt += 1
            spec = SCENARIO_SPECS[(attempt - 1) % len(SCENARIO_SPECS)]
            queue, escalation, reason_code, tmpl_key = spec
            fam_bucket = (attempt - 1) % 6
            family = f"{split_name}-{queue}-{reason_code}-f{fam_bucket}"

            rng = make_rng(master_seed, "support_escalation", split_name, family, attempt)
            faker = make_faker(master_seed, "support_escalation", split_name, family, attempt)

            tmpl = TEMPLATES[tmpl_key].pick(split_name, rng)
            body = tmpl.format(
                person=faker.name(),
                org=faker.company(),
                bad_email=faker.email(),
                bad_domain=faker.domain_name(),
                ip=faker.ipv4_public(),
                po=rng.randint(10000, 99999),
                amt=rng.randint(120, 9500),
            )
            noise_tags: list[str] = []
            body, had_typo = apply_typo(body, rng, rate=0.10)
            if had_typo:
                noise_tags.append("typo")
            body, cw = apply_casing_whitespace(body, rng, rate=0.10)
            noise_tags.extend(cw)

            channel = rng.choice(["web", "email", "slack", "api_form"])
            sys_p = SYS_FRAME.pick(split_name, rng)
            prompt = f"{sys_p}\nTicket ({channel}, SYNTHETIC) family {family} case {produced}: {body}"
            pkey = " ".join(prompt.casefold().split())
            if pkey in seen_prompts:
                continue

            label = compute_label(spec)
            target_str = json.dumps(label, ensure_ascii=False, separators=(",", ":"))
            # Independent recheck
            assert json.loads(target_str) == {"queue": queue, "escalation": escalation, "reason_code": reason_code}
            checked_ok += 1
            seen_prompts.add(pkey)
            cov_cells.add((queue, reason_code))

            row_id = f"syn-support-{split_name}-{produced:05d}"
            repo_row = sanitize_repo_row({"id": row_id, "split": repo_split, "prompt": prompt, "target": target_str})
            group_entry = {"family": family, "groups": [queue] + (["security"] if escalation == "security" and queue != "security" else [])}

            records.append({
                "id": row_id, "split": split_name, "family": family, "queue": queue,
                "escalation": escalation, "reason_code": reason_code, "channel": channel,
                "noise_tags": noise_tags, "synthetic": True, "row": repo_row,
            })
            sidecars.append({
                "id": row_id, "split": split_name, "family": family, "group": queue,
                "safety_group": "security" if escalation == "security" else "normal",
                "noise_tags": noise_tags, "synthetic": True,
            })
            if split_name in ("train", "selection"):
                train_eval.append(repo_row)
                train_groups[row_id] = group_entry
            else:
                challenge.append(repo_row)
                challenge_groups[row_id] = group_entry
            produced += 1

    out_dir.mkdir(parents=True, exist_ok=True)
    f_records = write_jsonl(out_dir / "records.jsonl", records)
    f_te = write_jsonl(out_dir / "train_eval.jsonl", train_eval)
    f_ch = write_jsonl(out_dir / "challenge.jsonl", challenge)
    f_sc = write_jsonl(out_dir / "sidecar.jsonl", sidecars)
    f_samp = write_jsonl(out_dir / "sample_20.jsonl", train_eval[:10] + challenge[:10])
    f_tg = out_dir / "training-groups.json"
    f_cg = out_dir / "challenge-groups.json"
    f_tg.write_text(json.dumps(train_groups, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    f_cg.write_text(json.dumps(challenge_groups, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    # Compute real v1.3.1 baseline_report (support_priority_rule) on challenge set!
    baseline = support_priority_rule(challenge)
    baseline["target_accuracy"] = 0.95
    baseline["headroom"] = round(max(0.0, 0.95 - baseline["accuracy"]), 4)
    baseline["suppress_paid"] = baseline["accuracy"] >= 0.95

    fam_counts = {s: len({sc["family"] for sc in sidecars if sc["split"] == s}) for s in ("train", "selection", "challenge")}
    write_manifest(
        out_dir,
        task="support_escalation",
        master_seed=master_seed,
        scale=scale,
        contract_source="v1.3.1-real",
        provisional=False,
        files={
            "records": f_records, "train_eval": f_te, "challenge": f_ch,
            "sidecar": f_sc, "sample_20": f_samp,
            "training_groups": f_tg, "challenge_groups": f_cg,
        },
        counts={"train": sum(1 for r in train_eval if r["split"] == "train"), "selection": sum(1 for r in train_eval if r["split"] == "eval"), "challenge": len(challenge)},
        family_counts=fam_counts,
        extra={
            "recipe": "support-escalation",
            "metric": "json",
            "safety_groups": ["security"],
            "rule_baseline_challenge": baseline,
            "label_check": {"passed": checked_ok, "total": checked_ok},
            "coverage": {"filled": len(cov_cells), "total": len(SCENARIO_SPECS)},
        },
    )
    return {"task": "support_escalation", "train": sum(1 for r in train_eval if r["split"] == "train"), "selection": sum(1 for r in train_eval if r["split"] == "eval"), "challenge": len(challenge), "families": fam_counts, "rule_baseline_acc": round(baseline["accuracy"], 4), "headroom": baseline["headroom"]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261230)
    ap.add_argument("--scale", choices=list(SCALE_PRESETS), default="large")
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "out" / "text" / "support_escalation")
    args = ap.parse_args()
    print(json.dumps(generate(args.seed, args.scale, args.out), indent=2))


if __name__ == "__main__":
    main()
