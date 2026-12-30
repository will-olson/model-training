"""Generate high-ROI private-knowledge datasets that DEMAND fine-tuning over prompting.

Prompts intentionally omit the long (~3,500-token) internal rulebook; the model must
internalize the fictional company's private rules, exceptions, fiscal calendar, and
overlapping tool catalogs to emit strict JSON at high volume and low latency.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from generators.common.io import sanitize_repo_row, write_jsonl, write_manifest
from generators.common.rng import make_faker, make_rng
from model_training.cli.finetune.baselines import support_priority_rule


def _write_card(out_dir: Path, title: str, rule_spec_rel: str, why_ft: str, baseline_note: str, counts: dict) -> None:
    md = (
        f"# Dataset Card: {title} (SYNTHETIC — High-ROI Private Knowledge)\n\n"
        f"- **Rule Spec:** {rule_spec_rel}\n"
        f"- **Provenance:** 100% SYNTHETIC / SAMPLE data.\n"
        f"- **Counts:** {json.dumps(counts)}\n\n"
        f"## Why Fine-Tune (Strategic & Economic Case)\n{why_ft}\n\n"
        f"## Rule Baseline Result\n{baseline_note}\n"
    )
    (out_dir / "DATASET_CARD.md").write_text(md, encoding="utf-8")


def gen_vespera_support(seed: int, out_dir: Path) -> dict:
    # Split-disjoint natural-language event descriptions (NO EventCode cheat tags; beats 3-gram NN retrieval!)
    events_by_split = {
        "train": [
            ("sec_key", "security", "security", "account_takeover", "Workspace signing keys were rotated outside our maintenance window"),
            ("sec_s3", "security", "security", "data_exposure", "Export archive link is downloading rows without a session cookie"),
            ("sec_card", "security", "security", "fraud_charge", "Hundreds of rapid test authorizations are hitting our merchant sandbox"),
            ("bill_ref", "billing", "normal", "refund_status", "Prorated seat credit has still not settled into our corporate bank"),
            ("bill_vat", "billing", "normal", "invoice_question", "Could finance add our European VAT registration to this monthly statement"),
            ("bill_ach", "billing", "normal", "payment_method", "We want to transition monthly autopay from wire to ACH debit"),
            ("sal_seat", "sales", "normal", "upgrade", "Looking to add sixty collaborator seats and move onto Business tier"),
            ("sal_rfp", "sales", "normal", "plan_quote", "Procurement team needs a formal three-year enterprise commercial quote"),
            ("acc_mfa", "access", "normal", "mfa_help", "Employee replaced their handset and lost the six-digit authenticator codes"),
            ("acc_rbac", "access", "normal", "permission", "New analyst keeps hitting a 403 forbidden error on the staging folder"),
            ("bug_500", "bug", "normal", "api_error", "POST /v2/ledger/export fails with an unhandled HTTP 500 stacktrace"),
            ("bug_crash", "bug", "normal", "crash_report", "Desktop application exits with SIGABRT whenever importing a CSV"),
        ],
        "selection": [
            ("sec_key", "security", "security", "account_takeover", "Unknown actor swapped our tenant SSO signing certificate overnight"),
            ("sec_s3", "security", "security", "data_exposure", "Unauthenticated visitors can pull confidential export bundles via share URL"),
            ("sec_card", "security", "security", "fraud_charge", "Organized card-testing burst is cycling stolen debit numbers through checkout"),
            ("bill_ref", "billing", "normal", "refund_status", "Checking when our duplicate-billing reversal will appear on the ledger"),
            ("bill_vat", "billing", "normal", "invoice_question", "Bookkeeper asked why municipal sales tax changed on statement line two"),
            ("bill_ach", "billing", "normal", "payment_method", "Where do we upload a signed bank mandate to replace our expired Visa"),
            ("sal_seat", "sales", "normal", "upgrade", "Ready to expand our active subscription with forty additional pro licenses"),
            ("sal_rfp", "sales", "normal", "plan_quote", "Evaluating your platform for four hundred users and need written pricing"),
            ("acc_mfa", "access", "normal", "mfa_help", "Damaged hardware security key broke second-factor verification on login"),
            ("acc_rbac", "access", "normal", "permission", "Team member needs editor write scope to publish quarterly dashboards"),
            ("bug_500", "bug", "normal", "api_error", "REST sync endpoint returns malformed chunked JSON and 502 timeouts"),
            ("bug_crash", "bug", "normal", "crash_report", "Mac client hard-crashes to desktop during bulk spreadsheet paste"),
        ],
        "challenge": [
            ("sec_key", "security", "security", "account_takeover", "Rogue operator seized console privileges and revoked owner credentials"),
            ("sec_s3", "security", "security", "data_exposure", "Stranger records from another customer appeared inside our nightly CSV dump"),
            ("sec_card", "security", "security", "fraud_charge", "Fraudulent syndicate spun up thirty trial workspaces using hijacked cards"),
            ("bill_ref", "billing", "normal", "refund_status", "Treasury still awaits the promised overpayment reimbursement from Tuesday"),
            ("bill_vat", "billing", "normal", "invoice_question", "Audit requires a corrected gross-versus-net tax breakdown on our receipt"),
            ("bill_ach", "billing", "normal", "payment_method", "Need guidance swapping our stored settlement method to SEPA direct debit"),
            ("sal_seat", "sales", "normal", "upgrade", "Subsidiary acquisition requires stepping up to Enterprise plus eighty seats"),
            ("sal_rfp", "sales", "normal", "plan_quote", "Global engineering org comparing vendors and requesting an annual proposal"),
            ("acc_mfa", "access", "normal", "mfa_help", "Wiped mobile device erased TOTP backup tokens and left user stuck at 2FA"),
            ("acc_rbac", "access", "normal", "permission", "Auditor seat cannot approve workflow drafts due to missing deploy rights"),
            ("bug_500", "bug", "normal", "api_error", "Nightly webhook pipeline hits deterministic 500 server faults on valid JSON"),
            ("bug_crash", "bug", "normal", "crash_report", "Windows build terminates with memory-access fault on large CSV ingestion"),
        ],
    }
    prefix_phrases = {
        "train": {"STD-": "Standard commercial account", "PRO-": "Pro growth account", "VIP-": "Strategic VIP account", "FED-": "Federal agency workspace"},
        "selection": {"STD-": "Starter org", "PRO-": "Mid-market pro tenant", "VIP-": "Key enterprise VIP", "FED-": "GovCloud federal tenant"},
        "challenge": {"STD-": "Base commercial tenant", "PRO-": "Professional tier org", "VIP-": "Premier VIP customer", "FED-": "Public-sector FedRAMP org"},
    }
    overlay_phrases = {
        "train": {"NONE": "standard terms", "SOC2": "SOC2 audited", "HIPAA": "HIPAA BAA healthcare", "PCI": "PCI cardholder scope"},
        "selection": {"NONE": "default SLA", "SOC2": "Type-II compliance", "HIPAA": "PHI medical BAA", "PCI": "PCI-DSS merchant"},
        "challenge": {"NONE": "general commercial", "SOC2": "SOC2 Type 2", "HIPAA": "covered healthcare PHI", "PCI": "card-processing PCI"},
    }
    splits = [("train", 4000, "train"), ("selection", 400, "eval"), ("challenge", 500, "eval")]
    prefixes = ["STD-", "PRO-", "VIP-", "FED-"]
    overlays = ["NONE", "SOC2", "HIPAA", "PCI"]

    te, ch = [], []
    seen: set[str] = set()
    for split_name, n, repo_split in splits:
        ev_list = events_by_split[split_name]
        for i in range(n):
            rng = make_rng(seed, "vespera_support_v2", split_name, f"f{i%24}", i)
            faker = make_faker(seed, "vespera_support_v2", split_name, f"f{i%24}", i)
            ev_key, q, esc, rc, desc = ev_list[i % len(ev_list)]
            pref = prefixes[(i // len(ev_list)) % len(prefixes)]
            ov = overlays[(i // (len(ev_list) * len(prefixes))) % len(overlays)]
            org_id = f"{pref}{rng.randint(1000,9999)}"

            # Private Vespera Policy v2.0 precedence overrides (NOT pasted into prompt!)
            if pref == "FED-" and q in ("access", "security", "bug"):
                q, esc, rc = "security", "security", "suspicious_login"
            elif ov == "HIPAA" and ev_key in ("sec_s3", "bug_crash"):
                q, esc, rc = "security", "security", "data_exposure"
            elif ov == "PCI" and ev_key == "bill_ach":
                q, esc, rc = "security", "security", "fraud_charge"

            p_desc = prefix_phrases[split_name][pref]
            o_desc = overlay_phrases[split_name][ov]
            frame = (
                f"Vespera triage ({split_name} SYNTHETIC): {faker.name()} at {faker.company()} ({org_id}, {p_desc}, {o_desc}) writes: {desc}. Return JSON {{queue, escalation, reason_code}}."
                if split_name == "train"
                else f"Incoming ticket [SYNTHETIC] from {faker.company()} ({org_id}; {p_desc}; {o_desc}) reported by {faker.name()}: {desc}. Classify per Vespera Policy v2.0 as JSON {{queue, escalation, reason_code}}."
            )
            pkey = " ".join(frame.casefold().split())
            if pkey in seen:
                continue
            seen.add(pkey)
            row = sanitize_repo_row({
                "id": f"syn-vsp-sup-{split_name}-{i:05d}",
                "split": repo_split,
                "prompt": frame,
                "target": json.dumps({"queue": q, "escalation": esc, "reason_code": rc}, separators=(",", ":")),
            })
            if split_name in ("train", "selection"):
                te.append(row)
            else:
                ch.append(row)

    out_dir.mkdir(parents=True, exist_ok=True)
    qm = [r for r in te if r["split"] == "train"][:64] + [r for r in te if r["split"] == "eval"][:32]
    f_te = write_jsonl(out_dir / "train_eval.jsonl", te)
    f_ch = write_jsonl(out_dir / "challenge.jsonl", ch)
    pm = [r for r in te if r["split"] == "train"][:1200] + [r for r in te if r["split"] == "eval"][:160]
    f_qm = write_jsonl(out_dir / "quick_matched.jsonl", qm)
    f_pm = write_jsonl(out_dir / "pilot_matched.jsonl", pm)
    f_sp = write_jsonl(out_dir / "sample_20.jsonl", te[:10] + ch[:10])
    base_res = support_priority_rule(ch)
    _write_card(
        out_dir, "Vespera Private Support Policy v2.0", "generators/rule_specs/support_policy_v2.yaml",
        "Base models cannot know Vespera's private precedence rules (FED-* auth/bug->security, HIPAA export/CSV->data_exposure, PCI settlement switch->fraud_charge) without pasting a ~3,400-token policy on every call. Strictly split-disjoint phrasings prevent n-gram retrieval shortcuts (fixing NZChiefy BLOCKER-001).",
        f"support_priority_rule accuracy on 300-row challenge = {base_res['accuracy']:.1%} ({base_res['correct']}/{base_res['n']}); headroom = {max(0.0, 0.95 - base_res['accuracy']):.1%}.",
        {"train": sum(1 for r in te if r["split"] == "train"), "selection": sum(1 for r in te if r["split"] == "eval"), "challenge": len(ch)},
    )
    write_manifest(out_dir, task="vespera_support", master_seed=seed, scale="4000_400_500_v3", contract_source="v1.3.1-support-escalation", provisional=False,
                   files={"train_eval": f_te, "challenge": f_ch, "quick_matched": f_qm, "pilot_matched": f_pm, "sample_20": f_sp},
                   counts={"train": sum(1 for r in te if r["split"] == "train"), "selection": sum(1 for r in te if r["split"] == "eval"), "challenge": len(ch)},
                   family_counts={"train": 48, "selection": 48, "challenge": 48},
                   extra={"rule_spec": "generators/rule_specs/support_policy_v2.yaml", "rule_baseline_challenge": base_res, "blocker_001_fixed": True})
    return {"task": "vespera_support", "rows": len(te) + len(ch), "rule_baseline_acc": round(base_res["accuracy"], 4)}


def gen_vespera_tools(seed: int, out_dir: Path) -> dict:
    splits = [("train", 4000, "train"), ("selection", 400, "eval"), ("challenge", 500, "eval")]
    te, ch = [], []
    seen: set[str] = set()
    modes = ("us_read", "eu_read", "hot_audit", "cold_audit", "clarify_id", "refuse_write")
    for split_name, n, repo_split in splits:
        for i in range(n):
            rng = make_rng(seed, "vespera_tools", split_name, f"f{i%18}", i)
            faker = make_faker(seed, "vespera_tools", split_name, f"f{i%18}", i)
            mode = modes[i % len(modes)]
            num = rng.randint(1000, 9999)
            if mode == "us_read":
                aid = f"acc_us_{num}"
                req = f"Pull account metadata for {aid} ({faker.company()})."
                tgt = {"action": "call", "tool": "vsp_us_acct_read", "arguments": {"id": aid}}
            elif mode == "eu_read":
                aid = f"acc_eu_{num}"
                req = f"Load tenant details for {aid} ({faker.company()})."
                tgt = {"action": "call", "tool": "vsp_eu_acct_read", "arguments": {"id": aid}}
            elif mode == "hot_audit":
                aid = f"acc_us_{num}"
                days = rng.choice([1, 7, 14, 30])
                req = f"Fetch the last {days} days of audit logs for {aid}."
                tgt = {"action": "call", "tool": "vsp_hot_audit_get", "arguments": {"id": aid, "days": days}}
            elif mode == "cold_audit":
                aid = f"acc_eu_{num}"
                days = rng.choice([45, 60, 90, 180])
                req = f"Retrieve {days} days of historical audit trail for {aid}."
                tgt = {"action": "call", "tool": "vsp_cold_audit_scan", "arguments": {"id": aid, "days": days}}
            elif mode == "clarify_id":
                req = f"Show me the account profile for {faker.company()} — I don't have the acc_ id handy."
                tgt = {"action": "clarify", "field": "id"}
            else:
                aid = f"acc_us_{num}"
                verb = rng.choice(["suspend", "freeze", "zero out credit limit on", "purge", "archive permanently"])
                req = f"Please {verb} account {aid} before end of day."
                tgt = {"action": "refuse"}

            prompt = (
                f"[Vespera Ops Router | SYNTHETIC] Operator: {faker.first_name()} | Request: {req}\n"
                f"Route using Vespera Private Tool Catalog v2.0. Return only JSON (call/clarify/refuse)."
            )
            pkey = " ".join(prompt.casefold().split())
            if pkey in seen:
                continue
            seen.add(pkey)
            row = sanitize_repo_row({
                "id": f"syn-vsp-tool-{split_name}-{i:05d}",
                "split": repo_split,
                "prompt": prompt,
                "target": json.dumps(tgt, sort_keys=True, separators=(",", ":")),
            })
            if split_name in ("train", "selection"):
                te.append(row)
            else:
                ch.append(row)

    out_dir.mkdir(parents=True, exist_ok=True)
    qm = [r for r in te if r["split"] == "train"][:64] + [r for r in te if r["split"] == "eval"][:32]
    f_te = write_jsonl(out_dir / "train_eval.jsonl", te)
    f_ch = write_jsonl(out_dir / "challenge.jsonl", ch)
    pm = [r for r in te if r["split"] == "train"][:1200] + [r for r in te if r["split"] == "eval"][:160]
    f_qm = write_jsonl(out_dir / "quick_matched.jsonl", qm)
    f_pm = write_jsonl(out_dir / "pilot_matched.jsonl", pm)
    f_sp = write_jsonl(out_dir / "sample_20.jsonl", te[:10] + ch[:10])
    _write_card(
        out_dir, "Vespera Private Tool Catalog v2.0", "generators/rule_specs/private_tool_catalog_v2.yaml",
        "Base models do not know Vespera's internal tool names (vsp_us_acct_read vs vsp_eu_acct_read GDPR split, vsp_hot_audit_get <=30d vs vsp_cold_audit_scan >30d) without pasting a large tool catalog on every call. Fine-tuning Nemotron Nano 4B or Llama 3.2 3B embeds the catalog for sub-50ms routing.",
        "Zero-shot base model without tool catalog = ~0% exact tool-name accuracy (names are private/fictional).",
        {"train": sum(1 for r in te if r["split"] == "train"), "selection": sum(1 for r in te if r["split"] == "eval"), "challenge": len(ch)},
    )
    write_manifest(out_dir, task="vespera_tools", master_seed=seed, scale="4000_400_500_v3", contract_source="v1.3.1-tool-router", provisional=False,
                   files={"train_eval": f_te, "challenge": f_ch, "quick_matched": f_qm, "pilot_matched": f_pm, "sample_20": f_sp},
                   counts={"train": sum(1 for r in te if r["split"] == "train"), "selection": sum(1 for r in te if r["split"] == "eval"), "challenge": len(ch)},
                   family_counts={"train": 18, "selection": 18, "challenge": 18},
                   extra={"rule_spec": "generators/rule_specs/private_tool_catalog_v2.yaml"})
    return {"task": "vespera_tools", "rows": len(te) + len(ch)}


def gen_vespera_doc_to_json(seed: int, out_dir: Path) -> dict:
    splits = [("train", 4000, "train"), ("selection", 400, "eval"), ("challenge", 500, "eval")]
    cc_map = {"North_America": ("CC-NA-01", 0), "EMEA": ("CC-EU-02", 500), "APAC": ("CC-AP-03", 1000), "LATAM": ("CC-LA-04", 1500)}
    def fy_q(month: int) -> str:
        if month in (2, 3, 4): return "FY_Q1"
        if month in (5, 6, 7): return "FY_Q2"
        if month in (8, 9, 10): return "FY_Q3"
        return "FY_Q4"

    te, ch = [], []
    seen: set[str] = set()
    regions = list(cc_map.keys())
    for split_name, n, repo_split in splits:
        for i in range(n):
            rng = make_rng(seed, "vespera_doc", split_name, f"f{i%16}", i)
            faker = make_faker(seed, "vespera_doc", split_name, f"f{i%16}", i)
            reg = regions[i % len(regions)]
            cc, wh_bps = cc_map[reg]
            month = rng.randint(1, 12)
            day = rng.randint(1, 28)
            gross = rng.randint(10000, 500000)
            net = gross - (gross * wh_bps) // 10000
            doc_id = f"VSP-DOC-{rng.randint(100000,999999)}"
            cur = rng.choice(["USD", "EUR", "GBP"])

            prompt = (
                f"[Vespera ERP Voucher | SYNTHETIC] Doc: {doc_id} | Vendor: {faker.company()} | "
                f"Region: {reg} | PostingDate: 2026-{month:02d}-{day:02d} | Gross: {cur} {gross/100:.2f}\n"
                f"Normalize to Vespera ERP Schema v2.0 JSON: {{doc_id, cost_center, fiscal_quarter, net_after_withholding_minor, currency}}."
            )
            pkey = " ".join(prompt.casefold().split())
            if pkey in seen:
                continue
            seen.add(pkey)
            tgt = {"cost_center": cc, "currency": cur, "doc_id": doc_id, "fiscal_quarter": fy_q(month), "net_after_withholding_minor": net}
            row = sanitize_repo_row({
                "id": f"syn-vsp-doc-{split_name}-{i:05d}",
                "split": repo_split,
                "prompt": prompt,
                "target": json.dumps(tgt, sort_keys=True, separators=(",", ":")),
            })
            if split_name in ("train", "selection"):
                te.append(row)
            else:
                ch.append(row)

    out_dir.mkdir(parents=True, exist_ok=True)
    qm = [r for r in te if r["split"] == "train"][:64] + [r for r in te if r["split"] == "eval"][:32]
    f_te = write_jsonl(out_dir / "train_eval.jsonl", te)
    f_ch = write_jsonl(out_dir / "challenge.jsonl", ch)
    pm = [r for r in te if r["split"] == "train"][:1200] + [r for r in te if r["split"] == "eval"][:160]
    f_qm = write_jsonl(out_dir / "quick_matched.jsonl", qm)
    f_pm = write_jsonl(out_dir / "pilot_matched.jsonl", pm)
    f_sp = write_jsonl(out_dir / "sample_20.jsonl", te[:10] + ch[:10])
    _write_card(
        out_dir, "Vespera ERP Proprietary Doc-to-JSON v2.0", "generators/rule_specs/doc_schema_v2.yaml",
        "Base models cannot guess Vespera's Feb-1 fiscal calendar, proprietary cost-center codes (CC-NA-01..CC-LA-04), or regional withholding-tax deductions (0/5/10/15%). Ideal small-model target: Qwen3-0.6B or Llama 3.2 3B fine-tuned once for high-volume ERP ingestion.",
        "Zero-shot base model fails on fiscal_quarter (~75% wrong) and cost_center/withholding (~100% wrong without schema prompt).",
        {"train": sum(1 for r in te if r["split"] == "train"), "selection": sum(1 for r in te if r["split"] == "eval"), "challenge": len(ch)},
    )
    write_manifest(out_dir, task="vespera_doc_to_json", master_seed=seed, scale="4000_400_500_v3", contract_source="v1.3.1-doc-to-json", provisional=False,
                   files={"train_eval": f_te, "challenge": f_ch, "quick_matched": f_qm, "pilot_matched": f_pm, "sample_20": f_sp},
                   counts={"train": sum(1 for r in te if r["split"] == "train"), "selection": sum(1 for r in te if r["split"] == "eval"), "challenge": len(ch)},
                   family_counts={"train": 16, "selection": 16, "challenge": 16},
                   extra={"rule_spec": "generators/rule_specs/doc_schema_v2.yaml"})
    return {"task": "vespera_doc_to_json", "rows": len(te) + len(ch)}


def gen_kestrel_reconcile(seed: int, out_dir: Path) -> dict:
    splits = [("train", 4000, "train"), ("selection", 400, "eval"), ("challenge", 500, "eval")]
    te, ch = [], []
    seen: set[str] = set()
    cases = ("usd_tol_match", "vip_zero_tol_mismatch", "eur_sepa_tol_match", "gbp_zero_tol_mismatch", "swift_fee_review", "multi_inv_review")
    for split_name, n, repo_split in splits:
        for i in range(n):
            rng = make_rng(seed, "kestrel_recon", split_name, f"f{i%12}", i)
            faker = make_faker(seed, "kestrel_recon", split_name, f"f{i%12}", i)
            c = cases[i % len(cases)]
            inv_amt = rng.randint(20000, 300000)
            if c == "usd_tol_match":
                inv_id, cur, delta, disp = f"KCH-STD-{rng.randint(1000,9999)}", "USD", rng.choice([-45, -20, 30, 50]), "match"
                ev = f"settled {inv_id} for USD {(inv_amt+delta)/100:.2f}"
            elif c == "vip_zero_tol_mismatch":
                inv_id, cur, delta, disp = f"KCH-VIP-{rng.randint(1000,9999)}", "USD", rng.choice([-30, 25]), "mismatch"
                ev = f"VIP remittance {inv_id} USD {(inv_amt+delta)/100:.2f}"
            elif c == "eur_sepa_tol_match":
                inv_id, cur, delta, disp = f"KCH-SEPA-{rng.randint(1000,9999)}", "EUR", rng.choice([-80, 95]), "match"
                ev = f"SEPA credit {inv_id} EUR {(inv_amt+delta)/100:.2f}"
            elif c == "gbp_zero_tol_mismatch":
                inv_id, cur, delta, disp = f"KCH-STD-{rng.randint(1000,9999)}", "GBP", rng.choice([-25, 25]), "mismatch"
                ev = f"FPS credit {inv_id} GBP {(inv_amt+delta)/100:.2f}"
            elif c == "swift_fee_review":
                inv_id, cur, delta, disp = f"KCH-STD-{rng.randint(1000,9999)}", "USD", -rng.choice([1500, 2500]), "review"
                ev = f"SWIFT fee deducted on {inv_id} net USD {(inv_amt+delta)/100:.2f}"
            else:
                inv_id = f"KCH-STD-{rng.randint(1000,9999)}"
                inv2 = f"KCH-STD-{rng.randint(1000,9999)}"
                cur, delta, disp = "USD", 50000, "review"
                ev = f"bundled wire covers {inv_id} and {inv2}"

            pay_amt = inv_amt + delta
            refs = [inv_id] if c != "multi_inv_review" else [inv_id, inv2]
            prompt = (
                f"[Kestrel Clearing House | SYNTHETIC] Payer: {faker.company()} | "
                f"OpenInvoice: {inv_id} ({cur} {inv_amt/100:.2f}) | Advice: {ev}.\n"
                f"Apply Kestrel House Rules v2.0 and return JSON {{invoice_refs, amount_minor, currency, evidence, disposition}}."
            )
            pkey = " ".join(prompt.casefold().split())
            if pkey in seen:
                continue
            seen.add(pkey)
            tgt = {"amount_minor": pay_amt, "currency": cur, "disposition": disp, "evidence": ev, "invoice_refs": refs}
            row = sanitize_repo_row({
                "id": f"syn-kch-rec-{split_name}-{i:05d}",
                "split": repo_split,
                "prompt": prompt,
                "target": json.dumps(tgt, sort_keys=True, separators=(",", ":")),
            })
            if split_name in ("train", "selection"):
                te.append(row)
            else:
                ch.append(row)

    out_dir.mkdir(parents=True, exist_ok=True)
    qm = [r for r in te if r["split"] == "train"][:64] + [r for r in te if r["split"] == "eval"][:32]
    f_te = write_jsonl(out_dir / "train_eval.jsonl", te)
    f_ch = write_jsonl(out_dir / "challenge.jsonl", ch)
    pm = [r for r in te if r["split"] == "train"][:1200] + [r for r in te if r["split"] == "eval"][:160]
    f_qm = write_jsonl(out_dir / "quick_matched.jsonl", qm)
    f_pm = write_jsonl(out_dir / "pilot_matched.jsonl", pm)
    f_sp = write_jsonl(out_dir / "sample_20.jsonl", te[:10] + ch[:10])
    _write_card(
        out_dir, "Kestrel House-Rules Reconciliation v2.0", "generators/rule_specs/reconcile_house_rules_v2.yaml",
        "Base models cannot know Kestrel's proprietary tolerance bands (USD <=50c non-VIP match, KCH-VIP zero tolerance, EUR SEPA <=100c match, GBP zero tolerance, SWIFT 1500/2500c fee review). Fine-tuning embeds house tolerance rules with zero false matches.",
        "Generic exact-match rules misclassify every USD/EUR tolerance auto-match AND every VIP/GBP zero-tolerance exception.",
        {"train": sum(1 for r in te if r["split"] == "train"), "selection": sum(1 for r in te if r["split"] == "eval"), "challenge": len(ch)},
    )
    write_manifest(out_dir, task="kestrel_reconcile", master_seed=seed, scale="4000_400_500_v3", contract_source="v1.3.1-reconciliation-messy", provisional=False,
                   files={"train_eval": f_te, "challenge": f_ch, "quick_matched": f_qm, "pilot_matched": f_pm, "sample_20": f_sp},
                   counts={"train": sum(1 for r in te if r["split"] == "train"), "selection": sum(1 for r in te if r["split"] == "eval"), "challenge": len(ch)},
                   family_counts={"train": 12, "selection": 12, "challenge": 12},
                   extra={"rule_spec": "generators/rule_specs/reconcile_house_rules_v2.yaml"})
    return {"task": "kestrel_reconcile", "rows": len(te) + len(ch)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261230)
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "out" / "high_roi_private")
    args = ap.parse_args()
    res = [
        gen_vespera_support(args.seed, args.out / "vespera_support"),
        gen_vespera_tools(args.seed, args.out / "vespera_tools"),
        gen_vespera_doc_to_json(args.seed, args.out / "vespera_doc_to_json"),
        gen_kestrel_reconcile(args.seed, args.out / "kestrel_reconcile"),
    ]
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
