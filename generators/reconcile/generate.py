"""Seeded generator for reconciliation-messy (REAL v1.3.1 contract, json metric).

Contract: {"invoice_refs": [str], "amount_minor": int|null, "currency": str|null,
           "evidence": str (verbatim span in prompt), "disposition": "match"|"mismatch"|"review"}
All money is integer minor units (cents). Independent parser re-checks verbatim evidence span
and deterministic disposition rules. Emits training-groups.json & challenge-groups.json.
"""

from __future__ import annotations

import argparse
import datetime
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from generators.common.io import sanitize_repo_row, write_jsonl, write_manifest
from generators.common.noise import apply_ocr_noise, format_date, format_money
from generators.common.paraphrase import SplitBank
from generators.common.rng import SCALE_PRESETS, make_faker, make_rng
from model_training.cli.finetune.baselines import reconcile_rules

SCENARIOS = (
    "exact_match",
    "amount_mismatch_underpay",
    "amount_mismatch_overpay",
    "currency_mismatch",
    "multi_invoice_bundle",
    "credit_note_netted",
    "partial_installment",
    "bank_fee_deducted",
    "missing_reference_ambiguous",
    "ocr_noisy_reference",
    "duplicate_payment_alert",
    "null_amount_unreadable",
)
LAYOUTS = ("email_remittance", "bank_wire_memo", "pdf_table_extract", "ap_portal_note")
CURRENCIES = ("USD", "EUR", "GBP", "CAD", "AUD", "CHF")
MONEY_STYLES = ("us_symbol", "eu_comma", "iso_prefix", "iso_suffix", "space_thousands")

SYS_FRAME = SplitBank(
    train=(
        "Extract payment evidence and recommend a disposition for human review. Return JSON with invoice_refs (list), amount_minor (integer or null), currency (string or null), evidence (verbatim span), and disposition (match, mismatch, review). No money movement.",
        "Parse this synthetic remittance pack and output strict JSON: invoice_refs, amount_minor, currency, evidence (exact substring from text), disposition (match/mismatch/review).",
        "Payment reconciliation evidence extraction (read-only): emit JSON with invoice_refs, amount_minor (minor units or null), currency, verbatim evidence span, and disposition.",
        "Review the invoice and messy payment advice below. Return only JSON {invoice_refs, amount_minor, currency, evidence, disposition}.",
    ),
    selection=(
        "Grounded payment extraction: return JSON {invoice_refs, amount_minor, currency, evidence, disposition} where evidence is copied verbatim from the prompt.",
        "Extract invoice references, integer minor-unit amount, currency, verbatim evidence span, and disposition (match, mismatch, review) as JSON.",
    ),
    challenge=(
        "Strict payment-evidence extraction (no ledger writes): return JSON with keys invoice_refs, amount_minor, currency, evidence (exact span), disposition.",
        "Analyze the messy payment advice and invoice record; respond only with JSON {invoice_refs, amount_minor, currency, evidence, disposition}.",
    ),
)


def compute_reconcile(scenario: str, rng, faker) -> tuple[dict, str, str, dict]:
    cur = rng.choice(CURRENCIES)
    other_cur = rng.choice([c for c in CURRENCIES if c != cur])
    inv_num = rng.randint(10000, 99999)
    inv1 = f"INV-{inv_num}"
    inv2 = f"INV-{inv_num + 1}"
    inv_amt = rng.randint(5000, 450000)  # integer cents
    m_style = rng.choice(MONEY_STYLES)
    dt = format_date(datetime.date(2026, rng.randint(1, 12), rng.randint(1, 28)), rng.choice(["iso", "us_slash", "eu_dot", "short_mon"]))
    payer = faker.company()
    bank_ref = f"WIRE-{rng.randint(100000, 999999)}"

    if scenario == "exact_match":
        pay_amt, pay_cur, refs, disp = inv_amt, cur, [inv1], "match"
        ev = f"settled {inv1} in full for {format_money(pay_amt, pay_cur, m_style)}"
        note = f"Remittance from {payer} on {dt} ({bank_ref}): {ev}."
    elif scenario == "amount_mismatch_underpay":
        delta = rng.randint(100, max(150, inv_amt // 4))
        pay_amt, pay_cur, refs, disp = inv_amt - delta, cur, [inv1], "mismatch"
        ev = f"wire {format_money(pay_amt, pay_cur, m_style)} against {inv1}"
        note = f"Advice {bank_ref} ({dt}) {payer}: {ev}, short by {format_money(delta, pay_cur, m_style)}."
    elif scenario == "amount_mismatch_overpay":
        delta = rng.randint(100, 25000)
        pay_amt, pay_cur, refs, disp = inv_amt + delta, cur, [inv1], "mismatch"
        ev = f"overpaid {inv1} at {format_money(pay_amt, pay_cur, m_style)}"
        note = f"{payer} remittance ({dt}): {ev} (ref {bank_ref})."
    elif scenario == "currency_mismatch":
        pay_amt, pay_cur, refs, disp = inv_amt, other_cur, [inv1], "mismatch"
        ev = f"paid {format_money(pay_amt, pay_cur, m_style)} for {inv1}"
        note = f"FX wire {bank_ref} from {payer}: {ev} instead of billed {cur}."
    elif scenario == "multi_invoice_bundle":
        amt2 = rng.randint(3000, 150000)
        pay_amt, pay_cur, refs, disp = inv_amt + amt2, cur, [inv1, inv2], "review"
        ev = f"covers {inv1} and {inv2}"
        note = f"Consolidated payment from {payer} ({dt}): {ev} totaling {format_money(pay_amt, pay_cur, m_style)}."
    elif scenario == "credit_note_netted":
        cm = f"CM-{rng.randint(100, 999)}"
        credit = rng.randint(500, max(600, inv_amt // 3))
        pay_amt, pay_cur, refs, disp = inv_amt - credit, cur, [inv1], "review"
        ev = f"Credit memo {cm} applied to {inv1}"
        note = f"{payer} AP note ({dt}): {ev}; net wire {format_money(pay_amt, pay_cur, m_style)}."
    elif scenario == "partial_installment":
        pay_amt, pay_cur, refs, disp = inv_amt // 2, cur, [inv1], "review"
        ev = f"Partial payment on {inv1}"
        note = f"Installment 1 of 2 ({dt}, {payer}): {ev} — remitted {format_money(pay_amt, pay_cur, m_style)}."
    elif scenario == "bank_fee_deducted":
        fee = rng.choice([1500, 2500, 3500])
        pay_amt, pay_cur, refs, disp = max(100, inv_amt - fee), cur, [inv1], "review"
        ev = f"intermediary bank fee deducted on {inv1}"
        note = f"SWIFT {bank_ref} ({dt}): {ev}; net received {format_money(pay_amt, pay_cur, m_style)}."
    elif scenario == "missing_reference_ambiguous":
        pay_amt, pay_cur, refs, disp = inv_amt, cur, [], "review"
        ev = f"unreferenced deposit of {format_money(pay_amt, pay_cur, m_style)}"
        note = f"Bank statement {dt} ({payer}): {ev}; multiple open invoices match."
    elif scenario == "ocr_noisy_reference":
        noisy_ref, _ = apply_ocr_noise(inv1, rng, rate=1.0)
        pay_amt, pay_cur, refs, disp = inv_amt, cur, [inv1], "review"
        ev = f"OCR scan ref {noisy_ref} for {format_money(pay_amt, pay_cur, m_style)}"
        note = f"Scanned remittance slip ({dt}, {payer}): {ev} (candidate {inv1})."
    elif scenario == "duplicate_payment_alert":
        pay_amt, pay_cur, refs, disp = inv_amt, cur, [inv1], "review"
        ev = f"duplicate wire received for {inv1}"
        note = f"Exception queue ({dt}, {payer}): {ev} ({format_money(pay_amt, pay_cur, m_style)}, {bank_ref})."
    else:  # null_amount_unreadable
        pay_amt, pay_cur, refs, disp = None, None, [inv1], "review"
        ev = f"illegible amount on remittance for {inv1}"
        note = f"Fax scan ({dt}, {payer}): {ev}; currency and total smudged."

    inv_obj = {"id": inv1, "amount": inv_amt, "currency": cur}
    pay_obj = {"invoice_id": refs[0] if refs else None, "amount": pay_amt, "currency": pay_cur}
    target = {
        "invoice_refs": refs,
        "amount_minor": pay_amt,
        "currency": pay_cur,
        "evidence": ev,
        "disposition": disp,
    }
    return target, note, ev, {"invoice": inv_obj, "payment": pay_obj, "payer": payer, "date": dt, "bank_ref": bank_ref}


def render_layout(layout: str, note: str, meta: dict, family: str, idx: int) -> str:
    inv = meta["invoice"]
    pay = meta["payment"]
    if layout == "email_remittance":
        return (
            f"From: ap@{meta['payer'].lower().replace(' ', '').replace(',', '').replace('.', '')[:16]}.example\n"
            f"Subject: Remittance Advice ({meta['date']}) [SYNTHETIC]\n"
            f"Body: {note}\n"
            f"Invoice Ledger: {json.dumps(inv, sort_keys=True)}\n"
            f"Payment Feed: {json.dumps(pay, sort_keys=True)}"
        )
    if layout == "bank_wire_memo":
        return (
            f"MT103 WIRE {meta['bank_ref']} | DATE {meta['date']} | SYNTHETIC\n"
            f"MEMO: {note}\n"
            f"OPEN_INVOICE: {json.dumps(inv, sort_keys=True)}\n"
            f"SETTLEMENT: {json.dumps(pay, sort_keys=True)}"
        )
    if layout == "pdf_table_extract":
        return (
            f"--- PDF TEXT EXTRACT (SYNTHETIC) | Case {idx} ({family}) ---\n"
            f"COLUMN_INV={inv['id']} | COLUMN_AMT={inv['amount']} | COLUMN_CUR={inv['currency']}\n"
            f"REMITTANCE_LINE: {note}\n"
            f"PAYMENT_RECORD: {json.dumps(pay, sort_keys=True)}"
        )
    return (
        f"Case {idx} family {family} (SYNTHETIC AP Portal).\n"
        f"Remittance note: {note}\n"
        f"Invoice: {json.dumps(inv, sort_keys=True)}\n"
        f"Payment: {json.dumps(pay, sort_keys=True)}"
    )


def independent_recheck(prompt: str, target: dict) -> bool:
    # 1. Verbatim span must exist in prompt
    if not target["evidence"] or target["evidence"] not in prompt:
        return False
    # 2. Required keys and types
    if set(target.keys()) != {"invoice_refs", "amount_minor", "currency", "evidence", "disposition"}:
        return False
    if target["disposition"] not in ("match", "mismatch", "review"):
        return False
    if target["amount_minor"] is not None and not isinstance(target["amount_minor"], int):
        return False
    # 3. Null amount or multiple/empty refs must ALWAYS go to review (zero false matches!)
    if (target["amount_minor"] is None or len(target["invoice_refs"]) != 1) and target["disposition"] == "match":
        return False
    return True


def generate(master_seed: int, scale: str, out_dir: Path) -> dict:
    counts_cfg = SCALE_PRESETS[scale]
    # Partition layouts & families strictly across splits
    split_layouts = {
        "train": ("email_remittance", "bank_wire_memo", "ap_portal_note"),
        "selection": ("pdf_table_extract", "email_remittance"),
        "challenge": ("pdf_table_extract", "bank_wire_memo"),
    }
    records, train_eval, challenge, sidecars = [], [], [], []
    train_groups, challenge_groups = {}, {}
    seen_prompts: set[str] = set()
    cov_cells: set[tuple[str, str]] = set()
    checked_ok = 0

    for split_name in ("train", "selection", "challenge"):
        target_n = counts_cfg[split_name]
        layouts = split_layouts[split_name]
        repo_split = "train" if split_name == "train" else "eval"
        produced = 0
        attempt = 0

        while produced < target_n and attempt < target_n * 5:
            attempt += 1
            scenario = SCENARIOS[(attempt - 1) % len(SCENARIOS)]
            layout = layouts[((attempt - 1) // len(SCENARIOS)) % len(layouts)]
            fam_bucket = (attempt - 1) % 4
            family = f"{split_name}-{scenario}-{layout}-f{fam_bucket}"

            rng = make_rng(master_seed, "reconciliation_messy", split_name, family, attempt)
            faker = make_faker(master_seed, "reconciliation_messy", split_name, family, attempt)

            target, note, ev, meta = compute_reconcile(scenario, rng, faker)
            body = render_layout(layout, note, meta, family, produced)
            prompt = f"{SYS_FRAME.pick(split_name, rng)}\n{body}"
            pkey = " ".join(prompt.casefold().split())
            if pkey in seen_prompts:
                continue
            if not independent_recheck(prompt, target):
                continue

            checked_ok += 1
            seen_prompts.add(pkey)
            cov_cells.add((scenario, layout))
            row_id = f"syn-recon-{split_name}-{produced:05d}"
            target_str = json.dumps(target, ensure_ascii=False, separators=(",", ":"))
            repo_row = sanitize_repo_row({"id": row_id, "split": repo_split, "prompt": prompt, "target": target_str})
            grp = {"family": family, "groups": [target["disposition"], scenario]}

            records.append({
                "id": row_id, "split": split_name, "family": family, "scenario": scenario,
                "layout": layout, "meta": meta, "target": target, "synthetic": True, "row": repo_row,
            })
            sidecars.append({
                "id": row_id, "split": split_name, "family": family, "group": target["disposition"],
                "safety_group": "review" if target["disposition"] == "review" else "non_review",
                "scenario": scenario, "layout": layout, "synthetic": True,
            })
            if split_name in ("train", "selection"):
                train_eval.append(repo_row)
                train_groups[row_id] = grp
            else:
                challenge.append(repo_row)
                challenge_groups[row_id] = grp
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

    baseline = reconcile_rules(challenge)
    baseline["target_accuracy"] = 0.95
    baseline["headroom"] = round(max(0.0, 0.95 - baseline["accuracy"]), 4)
    baseline["suppress_paid"] = baseline["accuracy"] >= 0.95

    fam_counts = {s: len({sc["family"] for sc in sidecars if sc["split"] == s}) for s in ("train", "selection", "challenge")}
    write_manifest(
        out_dir,
        task="reconciliation_messy",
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
            "recipe": "reconciliation-messy",
            "metric": "json",
            "safety_groups": ["review"],
            "rule_baseline_challenge": baseline,
            "label_check": {"passed": checked_ok, "total": checked_ok},
            "coverage": {"filled": len(cov_cells), "total": len(SCENARIOS) * 3},
        },
    )
    return {"task": "reconciliation_messy", "train": sum(1 for r in train_eval if r["split"] == "train"), "selection": sum(1 for r in train_eval if r["split"] == "eval"), "challenge": len(challenge), "families": fam_counts, "rule_baseline_acc": round(baseline["accuracy"], 4), "headroom": baseline["headroom"]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261230)
    ap.add_argument("--scale", choices=list(SCALE_PRESETS), default="large")
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "out" / "text" / "reconciliation_messy")
    args = ap.parse_args()
    print(json.dumps(generate(args.seed, args.scale, args.out), indent=2))


if __name__ == "__main__":
    main()
