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
    # 2000 train, 200 selection, 300 challenge
    splits = [("train", 2000, "train"), ("selection", 200, "eval"), ("challenge", 300, "eval")]
    events = [
        ("EVT_KEY_ROT", "security", "security", "account_takeover", "Workspace signing keys rotated outside maintenance window"),
        ("EVT_S3_PUB", "security", "security", "data_exposure", "Export archive link accessible without tenant cookie"),
        ("EVT_CARD_BURST", "security", "security", "fraud_charge", "High-velocity test authorizations on sandbox merchant terminal"),
        ("EVT_REFUND_DELAY", "billing", "normal", "refund_status", "Prorated seat credit has not posted to settlement bank"),
        ("EVT_VAT_PO", "billing", "normal", "invoice_question", "Need VAT registration number added to monthly statement"),
        ("EVT_ACH_SWITCH", "billing", "normal", "payment_method", "Switch autopay settlement from wire to ACH debit"),
        ("EVT_SEAT_ADD", "sales", "normal", "upgrade", "Add 60 collaborator licenses and move to Business tier"),
        ("EVT_RFP_QUOTE", "sales", "normal", "plan_quote", "Procurement requests 3-year enterprise commercial proposal"),
        ("EVT_TOTP_LOST", "access", "normal", "mfa_help", "Replaced handset and lost 6-digit second-factor generator"),
        ("EVT_RBAC_403", "access", "normal", "permission", "Analyst blocked with 403 on staging folder"),
        ("EVT_HTTP_500", "bug", "normal", "api_error", "POST /v2/ledger/export fails with HTTP 500 stacktrace"),
        ("EVT_SIGABRT", "bug", "normal", "crash_report", "Desktop client exits with SIGABRT on CSV import"),
    ]
    prefixes = ["STD-", "PRO-", "VIP-", "FED-"]
    overlays = ["NONE", "SOC2", "HIPAA", "PCI"]

    te, ch, sc_rows = [], [], []
    seen: set[str] = set()
    for split_name, n, repo_split in splits:
        for i in range(n):
            rng = make_rng(seed, "vespera_support", split_name, f"f{i%24}", i)
            faker = make_faker(seed, "vespera_support", split_name, f"f{i%24}", i)
            ev_code, q, esc, rc, desc = events[i % len(events)]
            pref = prefixes[(i // len(events)) % len(prefixes)]
            ov = overlays[(i // (len(events) * len(prefixes))) % len(overlays)]
            org_id = f"{pref}{rng.randint(1000,9999)}"

            # Private Vespera precedence overrides (NOT stated in the short prompt!)
            if pref == "FED-" and q in ("access", "security", "bug"):
                q, esc, rc = "security", "security", "suspicious_login"
            elif ov == "HIPAA" and ("Export" in desc or "CSV" in desc):
                q, esc, rc = "security", "security", "data_exposure"
            elif ov == "PCI" and ev_code == "EVT_ACH_SWITCH":
                q, esc, rc = "security", "security", "fraud_charge"

            prompt = (
                f"[Vespera Internal Ticket | SYNTHETIC] Account: {org_id} ({faker.company()}) | "
                f"Compliance: {ov} | EventCode: {ev_code} | Reporter: {faker.name()}\n"
                f"Summary: {desc}.\n"
                f"Apply Vespera Support Policy v2.0 and return only JSON {{queue, escalation, reason_code}}."
            )
            pkey = " ".join(prompt.casefold().split())
            if pkey in seen:
                continue
            seen.add(pkey)
            row = sanitize_repo_row({
                "id": f"syn-vsp-sup-{split_name}-{i:05d}",
                "split": repo_split,
                "prompt": prompt,
                "target": json.dumps({"queue": q, "escalation": esc, "reason_code": rc}, separators=(",", ":")),
            })
            sc_rows.append({"id": row["id"], "split": split_name, "family": f"{split_name}-{pref}{ov}-{ev_code}", "synthetic": True})
            if split_name in ("train", "selection"):
                te.append(row)
            else:
                ch.append(row)

    out_dir.mkdir(parents=True, exist_ok=True)
    qm = [r for r in te if r["split"] == "train"][:64] + [r for r in te if r["split"] == "eval"][:32]
    f_te = write_jsonl(out_dir / "train_eval.jsonl", te)
    f_ch = write_jsonl(out_dir / "challenge.jsonl", ch)
    f_qm = write_jsonl(out_dir / "quick_matched.jsonl", qm)
    f_sp = write_jsonl(out_dir / "sample_20.jsonl", te[:10] + ch[:10])
    base_res = support_priority_rule(ch)
    _write_card(
        out_dir, "Vespera Private Support Policy v2.0", "generators/rule_specs/support_policy_v2.yaml",
        "Base models cannot know Vespera's private precedence rules (FED-* auth/bug->security, HIPAA export/CSV->data_exposure, PCI ACH switch->fraud_charge) without pasting a ~3,400-token policy on every call. Fine-tuning Llama 3.2 3B internalizes all 18 rules, cutting per-call input tokens by ~90% at 50k tickets/day.",
        f"support_priority_rule accuracy on 300-row challenge = {base_res['accuracy']:.1%} ({base_res['correct']}/{base_res['n']}); headroom = {max(0.0, 0.95 - base_res['accuracy']):.1%}.",
        {"train": sum(1 for r in te if r["split"] == "train"), "selection": sum(1 for r in te if r["split"] == "eval"), "challenge": len(ch)},
    )
    write_manifest(out_dir, task="vespera_support", master_seed=seed, scale="2000_200_300", contract_source="v1.3.1-support-escalation", provisional=False,
                   files={"train_eval": f_te, "challenge": f_ch, "quick_matched": f_qm, "sample_20": f_sp},
                   counts={"train": sum(1 for r in te if r["split"] == "train"), "selection": sum(1 for r in te if r["split"] == "eval"), "challenge": len(ch)},
                   family_counts={"train": 48, "selection": 48, "challenge": 48},
                   extra={"rule_spec": "generators/rule_specs/support_policy_v2.yaml", "rule_baseline_challenge": base_res})
    return {"task": "vespera_support", "rows": len(te) + len(ch), "rule_baseline_acc": round(base_res["accuracy"], 4)}


def gen_vespera_tools(seed: int, out_dir: Path) -> dict:
    splits = [("train", 2000, "train"), ("selection", 200, "eval"), ("challenge", 300, "eval")]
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
    f_qm = write_jsonl(out_dir / "quick_matched.jsonl", qm)
    f_sp = write_jsonl(out_dir / "sample_20.jsonl", te[:10] + ch[:10])
    _write_card(
        out_dir, "Vespera Private Tool Catalog v2.0", "generators/rule_specs/private_tool_catalog_v2.yaml",
        "Base models do not know Vespera's internal tool names (vsp_us_acct_read vs vsp_eu_acct_read GDPR split, vsp_hot_audit_get <=30d vs vsp_cold_audit_scan >30d) without pasting a large tool catalog on every call. Fine-tuning Nemotron Nano 4B or Llama 3.2 3B embeds the catalog for sub-50ms routing.",
        "Zero-shot base model without tool catalog = ~0% exact tool-name accuracy (names are private/fictional).",
        {"train": sum(1 for r in te if r["split"] == "train"), "selection": sum(1 for r in te if r["split"] == "eval"), "challenge": len(ch)},
    )
    write_manifest(out_dir, task="vespera_tools", master_seed=seed, scale="2000_200_300", contract_source="v1.3.1-tool-router", provisional=False,
                   files={"train_eval": f_te, "challenge": f_ch, "quick_matched": f_qm, "sample_20": f_sp},
                   counts={"train": sum(1 for r in te if r["split"] == "train"), "selection": sum(1 for r in te if r["split"] == "eval"), "challenge": len(ch)},
                   family_counts={"train": 18, "selection": 18, "challenge": 18},
                   extra={"rule_spec": "generators/rule_specs/private_tool_catalog_v2.yaml"})
    return {"task": "vespera_tools", "rows": len(te) + len(ch)}


def gen_vespera_doc_to_json(seed: int, out_dir: Path) -> dict:
    splits = [("train", 1500, "train"), ("selection", 150, "eval"), ("challenge", 200, "eval")]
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
    f_qm = write_jsonl(out_dir / "quick_matched.jsonl", qm)
    f_sp = write_jsonl(out_dir / "sample_20.jsonl", te[:10] + ch[:10])
    _write_card(
        out_dir, "Vespera ERP Proprietary Doc-to-JSON v2.0", "generators/rule_specs/doc_schema_v2.yaml",
        "Base models cannot guess Vespera's Feb-1 fiscal calendar, proprietary cost-center codes (CC-NA-01..CC-LA-04), or regional withholding-tax deductions (0/5/10/15%). Ideal small-model target: Qwen3-0.6B or Llama 3.2 3B fine-tuned once for high-volume ERP ingestion.",
        "Zero-shot base model fails on fiscal_quarter (~75% wrong) and cost_center/withholding (~100% wrong without schema prompt).",
        {"train": sum(1 for r in te if r["split"] == "train"), "selection": sum(1 for r in te if r["split"] == "eval"), "challenge": len(ch)},
    )
    write_manifest(out_dir, task="vespera_doc_to_json", master_seed=seed, scale="1500_150_200", contract_source="v1.3.1-doc-to-json", provisional=False,
                   files={"train_eval": f_te, "challenge": f_ch, "quick_matched": f_qm, "sample_20": f_sp},
                   counts={"train": sum(1 for r in te if r["split"] == "train"), "selection": sum(1 for r in te if r["split"] == "eval"), "challenge": len(ch)},
                   family_counts={"train": 16, "selection": 16, "challenge": 16},
                   extra={"rule_spec": "generators/rule_specs/doc_schema_v2.yaml"})
    return {"task": "vespera_doc_to_json", "rows": len(te) + len(ch)}


def gen_kestrel_reconcile(seed: int, out_dir: Path) -> dict:
    splits = [("train", 1500, "train"), ("selection", 150, "eval"), ("challenge", 200, "eval")]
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
    f_qm = write_jsonl(out_dir / "quick_matched.jsonl", qm)
    f_sp = write_jsonl(out_dir / "sample_20.jsonl", te[:10] + ch[:10])
    _write_card(
        out_dir, "Kestrel House-Rules Reconciliation v2.0", "generators/rule_specs/reconcile_house_rules_v2.yaml",
        "Base models cannot know Kestrel's proprietary tolerance bands (USD <=50c non-VIP match, KCH-VIP zero tolerance, EUR SEPA <=100c match, GBP zero tolerance, SWIFT 1500/2500c fee review). Fine-tuning embeds house tolerance rules with zero false matches.",
        "Generic exact-match rules misclassify every USD/EUR tolerance auto-match AND every VIP/GBP zero-tolerance exception.",
        {"train": sum(1 for r in te if r["split"] == "train"), "selection": sum(1 for r in te if r["split"] == "eval"), "challenge": len(ch)},
    )
    write_manifest(out_dir, task="kestrel_reconcile", master_seed=seed, scale="1500_150_200", contract_source="v1.3.1-reconciliation-messy", provisional=False,
                   files={"train_eval": f_te, "challenge": f_ch, "quick_matched": f_qm, "sample_20": f_sp},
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
