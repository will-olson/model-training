"""Multimodal synthetic business document generator: PDFs, pdftotext, PNG page renders, MD, JSON GT, and supervised JSONL.

Generates 4 document families (100% SYNTHETIC, seeded, deterministic):
1. invoices: 300 PDFs + pdftotext + 60 PNG renders + paired GT + doc-to-json supervised JSONL
2. bank_statements: 250 PDFs + pdftotext + 50 PNG renders + paired GT + statement-vs-ledger reconcile JSONL
3. contracts_clauses: 250 synthetic contract PDFs + pdftotext + 50 PNG renders + MD + clause-extract supervised JSONL
4. business_docs (policy memos, API docs, support dossiers): 240 PDFs + MD + pdftotext + 48 PNG renders + GT
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import datetime
import json
from pathlib import Path
import subprocess
import sys

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from generators.common.io import sanitize_repo_row, write_jsonl, write_manifest
from generators.common.noise import format_date, format_money
from generators.common.rng import make_faker, make_rng


def _render_pdf(pdf_path: Path, title: str, subtitle: str, body_blocks: list[str], table_data: list[list[str]] | None = None) -> None:
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=letter,
        title=f"SYNTHETIC - {title}",
        author="Grok Bot Seeded Generator (SYNTHETIC)",
        subject="SYNTHETIC SAMPLE DATA - NO REAL CUSTOMER RECORDS",
        invariant=1,
    )
    styles = getSampleStyleSheet()
    story = [
        Paragraph("<b>[SYNTHETIC / SAMPLE DOCUMENT]</b>", styles["Normal"]),
        Spacer(1, 6),
        Paragraph(f"<b>{title}</b>", styles["Title"]),
        Paragraph(subtitle, styles["Heading3"]),
        Spacer(1, 10),
    ]
    for blk in body_blocks:
        safe = blk.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        story.append(Paragraph(safe, styles["Normal"]))
        story.append(Spacer(1, 6))
    if table_data:
        t = Table(table_data, repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
        ]))
        story.append(Spacer(1, 6))
        story.append(t)
    story.append(Spacer(1, 14))
    story.append(Paragraph("<i>FOOTER: SYNTHETIC SAMPLE DOCUMENT GENERATED FOR ML EVALUATION ONLY. NOT A REAL RECORD.</i>", styles["Italic"]))
    doc.build(story)


def _pdftotext(pdf_path: Path, txt_path: Path) -> str:
    txt_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["pdftotext", "-layout", str(pdf_path), str(txt_path)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return txt_path.read_text(encoding="utf-8", errors="replace").strip()


def _pdftoppm(pdf_path: Path, png_prefix: Path) -> list[str]:
    png_prefix.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["pdftoppm", "-png", "-r", "110", "-singlefile", str(pdf_path), str(png_prefix)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return [str(png_prefix.with_suffix(".png").name)]


def _gen_one_invoice(args: tuple[int, int, str, bool]) -> dict:
    idx, seed, out_root, render_png = args
    split = "train" if idx < 220 else "selection" if idx < 260 else "challenge"
    repo_split = "train" if split == "train" else "eval"
    fam = f"inv_{split}_f{idx % 12}"
    rng = make_rng(seed, "mm_invoice", split, fam, idx)
    faker = make_faker(seed, "mm_invoice", split, fam, idx)

    vendor = faker.company()
    buyer = faker.company()
    inv_id = f"INV-{2026000 + idx}"
    cur = rng.choice(["USD", "EUR", "GBP", "CAD"])
    style = rng.choice(["us_symbol", "eu_comma", "iso_prefix", "iso_suffix"])
    issue_d = datetime.date(2026, rng.randint(1, 11), rng.randint(1, 28))
    due_d = issue_d + datetime.timedelta(days=rng.choice([15, 30, 45, 60]))

    n_items = rng.randint(2, 6)
    items = []
    subtotal = 0
    for _ in range(n_items):
        qty = rng.randint(1, 20)
        unit = rng.randint(1500, 45000)
        line_total = qty * unit
        subtotal += line_total
        items.append({
            "sku": f"SKU-{rng.randint(100,999)}",
            "description": rng.choice(["Cloud Compute Hours", "Enterprise Support Seat", "API Gateway Tier", "Storage GB-Month", "Audit Log Retention", "Dedicated VPC Node"]),
            "qty": qty,
            "unit_minor": unit,
            "line_minor": line_total,
        })
    tax_bps = rng.choice([0, 500, 750, 825, 1000, 2000])
    tax_minor = (subtotal * tax_bps) // 10000
    total_minor = subtotal + tax_minor

    base = Path(out_root)
    pdf_p = base / "pdfs" / f"{inv_id}.pdf"
    txt_p = base / "txt" / f"{inv_id}.txt"
    table_data = [["SKU", "Description", "Qty", "Unit Price", "Line Total"]] + [
        [it["sku"], it["description"], str(it["qty"]), format_money(it["unit_minor"], cur, style), format_money(it["line_minor"], cur, style)]
        for it in items
    ] + [
        ["", "", "", "Subtotal", format_money(subtotal, cur, style)],
        ["", "", "", f"Tax ({tax_bps/100:.2f}%)", format_money(tax_minor, cur, style)],
        ["", "", "", "TOTAL DUE", format_money(total_minor, cur, style)],
    ]
    _render_pdf(
        pdf_p,
        title=f"INVOICE {inv_id}",
        subtitle=f"From: {vendor} | Bill To: {buyer}",
        body_blocks=[
            f"Invoice Number: {inv_id} | Issue Date: {format_date(issue_d, 'iso')} | Due Date: {format_date(due_d, 'iso')} | Currency: {cur}",
            f"Vendor Address: {faker.address().replace(chr(10), ', ')}",
            f"Payment Terms: Net {(due_d - issue_d).days} days. Reference {inv_id} on all wire transfers.",
        ],
        table_data=table_data,
    )
    extracted = _pdftotext(pdf_p, txt_p)
    pngs = _pdftoppm(pdf_p, base / "pngs" / inv_id) if render_png else []

    gt = {
        "invoice_id": inv_id, "vendor": vendor, "buyer": buyer, "currency": cur,
        "issue_date": issue_d.isoformat(), "due_date": due_d.isoformat(),
        "subtotal_minor": subtotal, "tax_minor": tax_minor, "total_minor": total_minor,
        "line_count": len(items), "synthetic": True,
    }
    target_obj = {
        "invoice_id": inv_id, "vendor": vendor, "currency": cur, "due_date": due_d.isoformat(),
        "subtotal_minor": subtotal, "tax_minor": tax_minor, "total_minor": total_minor,
    }
    prompt = (
        "Extract invoice fields from this PDF text into JSON with keys "
        "invoice_id, vendor, currency, due_date, subtotal_minor, tax_minor, total_minor (integer cents).\n\n"
        f"{extracted[:3000]}"
    )
    row = sanitize_repo_row({
        "id": f"syn-mm-inv-{split}-{idx:04d}",
        "split": repo_split,
        "prompt": prompt,
        "target": json.dumps(target_obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
    })
    return {"split": split, "family": fam, "gt": gt, "row": row, "pdf": pdf_p.name, "pngs": pngs}


def _gen_one_statement(args: tuple[int, int, str, bool]) -> dict:
    idx, seed, out_root, render_png = args
    split = "train" if idx < 180 else "selection" if idx < 215 else "challenge"
    repo_split = "train" if split == "train" else "eval"
    fam = f"stmt_{split}_f{idx % 10}"
    rng = make_rng(seed, "mm_stmt", split, fam, idx)
    faker = make_faker(seed, "mm_stmt", split, fam, idx)

    acct = f"ACCT-{rng.randint(100000, 999999)}"
    holder = faker.company()
    cur = rng.choice(["USD", "EUR", "GBP"])
    opening = rng.randint(100000, 900000)
    bal = opening
    txns = []
    n_tx = rng.randint(5, 10)
    for j in range(n_tx):
        d = datetime.date(2026, rng.randint(1, 12), min(28, 1 + j * 2))
        kind = rng.choice(["CREDIT_WIRE", "DEBIT_ACH", "BANK_FEE", "REFUND"])
        amt = rng.randint(2500, 95000) if kind != "BANK_FEE" else rng.choice([1500, 2500, 3500])
        signed = amt if kind in ("CREDIT_WIRE", "REFUND") else -amt
        bal += signed
        ref = f"INV-{rng.randint(10000, 99999)}" if kind == "CREDIT_WIRE" else f"TXN-{rng.randint(1000,9999)}"
        txns.append({"date": d.isoformat(), "kind": kind, "ref": ref, "signed_minor": signed, "balance_minor": bal})

    stmt_id = f"STMT-{2026000 + idx}"
    base = Path(out_root)
    pdf_p = base / "pdfs" / f"{stmt_id}.pdf"
    txt_p = base / "txt" / f"{stmt_id}.txt"
    table_data = [["Date", "Type", "Reference", "Amount", "Running Balance"]] + [
        [t["date"], t["kind"], t["ref"], format_money(t["signed_minor"], cur, "iso_prefix"), format_money(t["balance_minor"], cur, "iso_prefix")]
        for t in txns
    ]
    _render_pdf(
        pdf_p,
        title=f"BANK STATEMENT {stmt_id}",
        subtitle=f"Account Holder: {holder} ({acct}) | Currency: {cur}",
        body_blocks=[
            f"Opening Balance: {format_money(opening, cur, 'iso_prefix')} | Closing Balance: {format_money(bal, cur, 'iso_prefix')}",
            f"Total Transactions: {len(txns)} | Net Change: {format_money(bal - opening, cur, 'iso_prefix')}",
        ],
        table_data=table_data,
    )
    extracted = _pdftotext(pdf_p, txt_p)
    pngs = _pdftoppm(pdf_p, base / "pngs" / stmt_id) if render_png else []

    gt = {
        "statement_id": stmt_id, "account": acct, "holder": holder, "currency": cur,
        "opening_minor": opening, "closing_minor": bal, "net_change_minor": bal - opening,
        "txn_count": len(txns), "transactions": txns, "synthetic": True,
    }
    target_obj = {
        "statement_id": stmt_id, "currency": cur, "opening_minor": opening,
        "closing_minor": bal, "net_change_minor": bal - opening, "txn_count": len(txns),
    }
    prompt = (
        "Extract bank statement summary from this PDF text into JSON with keys "
        "statement_id, currency, opening_minor, closing_minor, net_change_minor, txn_count (integer minor units).\n\n"
        f"{extracted[:3000]}"
    )
    row = sanitize_repo_row({
        "id": f"syn-mm-stmt-{split}-{idx:04d}",
        "split": repo_split,
        "prompt": prompt,
        "target": json.dumps(target_obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
    })
    return {"split": split, "family": fam, "gt": gt, "row": row, "pdf": pdf_p.name, "pngs": pngs}


CLAUSE_LIBRARY = {
    "Limitation of Liability": [
        "IN NO EVENT SHALL EITHER PARTY'S AGGREGATE LIABILITY EXCEED THE FEES PAID DURING THE TWELVE (12) MONTHS PRECEDING THE CLAIM.",
        "NEITHER PARTY SHALL BE LIABLE FOR INDIRECT, INCIDENTAL, OR CONSEQUENTIAL DAMAGES, AND TOTAL LIABILITY IS CAPPED AT USD 50,000.",
    ],
    "Termination for Convenience": [
        "Either party may terminate this Agreement for convenience upon thirty (30) days prior written notice to the other party.",
        "Customer may terminate any active Order Form without cause by delivering sixty (60) days written notice before the renewal date.",
    ],
    "Auto-Renewal": [
        "This Agreement shall automatically renew for successive twelve (12) month terms unless either party gives non-renewal notice at least 45 days prior.",
        "Each Subscription Term renews automatically for one year at then-current list prices unless canceled 30 days in advance.",
    ],
    "Data Processing": [
        "Provider shall process Customer Personal Data solely on documented instructions and notify Customer of any security breach within 48 hours.",
        "All personal data transfers outside the EEA shall remain governed by the Standard Contractual Clauses incorporated herein.",
    ],
    "Governing Law": [
        "This Agreement shall be governed by and construed in accordance with the laws of the State of Delaware, without regard to conflict rules.",
        "Any dispute arising under this Agreement shall be resolved exclusively in the state or federal courts located in San Francisco County, California.",
    ],
}


def _gen_one_contract(args: tuple[int, int, str, bool]) -> dict:
    idx, seed, out_root, render_png = args
    split = "train" if idx < 180 else "selection" if idx < 215 else "challenge"
    repo_split = "train" if split == "train" else "eval"
    clause_names = list(CLAUSE_LIBRARY.keys())
    target_clause = clause_names[idx % len(clause_names)]
    has_clause = (idx % 4 != 0)
    fam = f"ctr_{split}_{target_clause.lower().replace(' ', '_')}_{'pos' if has_clause else 'neg'}"
    rng = make_rng(seed, "mm_contract", split, fam, idx)
    faker = make_faker(seed, "mm_contract", split, fam, idx)

    party_a = faker.company()
    party_b = faker.company()
    ctr_id = f"CTR-{2026000 + idx}"
    present = [c for c in clause_names if c != target_clause]
    chosen_other = rng.sample(present, 2)
    sections = []
    gold_quotes = []
    if has_clause:
        q = rng.choice(CLAUSE_LIBRARY[target_clause])
        gold_quotes.append(q)
        sections.append((target_clause, q))
    for c in chosen_other:
        sections.append((c, rng.choice(CLAUSE_LIBRARY[c])))
    rng.shuffle(sections)

    body_blocks = [
        f"SYNTHETIC MASTER SERVICES AGREEMENT ({ctr_id}) entered into on 2026-{rng.randint(1,12):02d}-{rng.randint(1,28):02d} between {party_a} ('Provider') and {party_b} ('Customer').",
    ] + [f"Section {i+1}. {name}. {txt}" for i, (name, txt) in enumerate(sections)]

    base = Path(out_root)
    pdf_p = base / "pdfs" / f"{ctr_id}.pdf"
    txt_p = base / "txt" / f"{ctr_id}.txt"
    md_p = base / "md" / f"{ctr_id}.md"
    md_p.parent.mkdir(parents=True, exist_ok=True)
    md_p.write_text(f"# [SYNTHETIC] {ctr_id} - {party_a} & {party_b}\n\n" + "\n\n".join(body_blocks) + "\n", encoding="utf-8")

    _render_pdf(pdf_p, title=f"MASTER SERVICES AGREEMENT {ctr_id}", subtitle=f"{party_a} & {party_b}", body_blocks=body_blocks)
    extracted = _pdftotext(pdf_p, txt_p)
    pngs = _pdftoppm(pdf_p, base / "pngs" / ctr_id) if render_png else []

    clean_excerpt = "\n".join(body_blocks)
    prompt = (
        f"Extract every exact relevant quote from this SYNTHETIC contract excerpt. Return JSON with key quotes, an array of strings (empty if none).\n"
        f"Question: Highlight parts related to '{target_clause}'.\n"
        f"Excerpt: {clean_excerpt}"
    )
    row = sanitize_repo_row({
        "id": f"syn-mm-ctr-{split}-{idx:04d}",
        "split": repo_split,
        "prompt": prompt,
        "target": json.dumps({"quotes": gold_quotes}, ensure_ascii=False, separators=(",", ":")),
    })
    gt = {
        "contract_id": ctr_id, "party_a": party_a, "party_b": party_b,
        "target_clause": target_clause, "present": has_clause, "quotes": gold_quotes,
        "pdf_extracted_chars": len(extracted), "synthetic": True,
    }
    return {"split": split, "family": fam, "gt": gt, "row": row, "pdf": pdf_p.name, "pngs": pngs}


def _gen_one_bizdoc(args: tuple[int, int, str, bool]) -> dict:
    idx, seed, out_root, render_png = args
    kind = ("policy_memo", "api_doc", "support_dossier")[idx % 3]
    rng = make_rng(seed, "mm_bizdoc", kind, f"f{idx%8}", idx)
    faker = make_faker(seed, "mm_bizdoc", kind, f"f{idx%8}", idx)
    doc_id = f"{kind.upper()[:3]}-{2026000 + idx}"
    org = faker.company()
    owner = faker.name()

    if kind == "policy_memo":
        title = f"POLICY MEMO {doc_id}: Escalation & Refund Limits"
        blocks = [
            f"Organization: {org} | Author: {owner} | Effective: 2026-{rng.randint(1,12):02d}-01",
            f"1. Security incidents and unauthorized access MUST escalate immediately to secops within {rng.choice([15, 30, 60])} minutes.",
            f"2. Billing refunds above USD {rng.choice([250, 500, 1000, 2500])} require finance manager sign-off.",
            f"3. Enterprise SLA response target is {rng.choice([1, 2, 4])} hour(s); Starter tier is 24 hours.",
        ]
    elif kind == "api_doc":
        ver = rng.choice(["v1", "v2"])
        res = rng.choice(["invoices", "payouts", "disputes", "ledgers", "subscriptions"])
        title = f"API REFERENCE {doc_id}: /{ver}/{res}"
        blocks = [
            f"Service: {org} Developer Platform | Maintainer: {owner} | Version: {ver}",
            f"Endpoint: GET /{ver}/{res} | Pagination: cursor (max limit={rng.choice([50, 100, 200])})",
            "Required Auth: Bearer token (read-only scope). Invalid limit or cursor MUST return HTTP 400 ValueError.",
            "Response JSON fields: resource, version, items[], next_cursor.",
        ]
    else:
        title = f"SUPPORT DOSSIER {doc_id}: Customer Incident Timeline"
        blocks = [
            f"Customer: {org} | Reporter: {owner} | Ticket: TKT-{rng.randint(100000,999999)}",
            f"Summary: Reported {rng.choice(['HTTP 500 webhook failures', 'SSO admin lockout', 'duplicate invoice charge', 'iOS offline sync crash'])}.",
            f"Impact: {rng.choice(['Production workspace degraded', 'Single seat affected', 'Finance export delayed'])}.",
            "Resolution Status: Synthetic test dossier for multimodal workflow ingestion.",
        ]

    base = Path(out_root)
    pdf_p = base / "pdfs" / f"{doc_id}.pdf"
    txt_p = base / "txt" / f"{doc_id}.txt"
    md_p = base / "md" / f"{doc_id}.md"
    md_p.parent.mkdir(parents=True, exist_ok=True)
    md_p.write_text(f"# [SYNTHETIC] {title}\n\n" + "\n\n".join(blocks) + "\n", encoding="utf-8")
    _render_pdf(pdf_p, title=title, subtitle=f"SYNTHETIC {kind.replace('_', ' ').title()}", body_blocks=blocks)
    extracted = _pdftotext(pdf_p, txt_p)
    pngs = _pdftoppm(pdf_p, base / "pngs" / doc_id) if render_png else []
    return {"kind": kind, "gt": {"doc_id": doc_id, "kind": kind, "org": org, "owner": owner, "pdf": pdf_p.name, "txt_chars": len(extracted), "pngs": pngs, "synthetic": True}}


def write_dataset_card(out_dir: Path, title: str, summary: str, counts: dict, extra_notes: str) -> Path:
    card = (
        f"# Dataset Card: {title} (SYNTHETIC / Exploratory)\n\n"
        "- **Provenance:** 100% SYNTHETIC / SAMPLE data generated deterministically via seeded Faker + ReportLab.\n"
        "- **Status:** Exploratory (never modifies locked packs, manifests, or pins).\n"
        f"- **Summary:** {summary}\n"
        f"- **Counts:** {json.dumps(counts)}\n\n"
        f"## Notes\n{extra_notes}\n"
    )
    p = out_dir / "DATASET_CARD.md"
    p.write_text(card, encoding="utf-8")
    return p


def run_all(seed: int, out_base: Path, workers: int = 8) -> dict:
    summary = {}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        inv_dir = out_base / "invoices"
        inv_res = list(ex.map(_gen_one_invoice, [(i, seed, str(inv_dir), i < 60) for i in range(300)]))
        inv_te = [r["row"] for r in inv_res if r["split"] in ("train", "selection")]
        inv_ch = [r["row"] for r in inv_res if r["split"] == "challenge"]
        inv_qm = [r for r in inv_te if r["split"] == "train"][:64] + [r for r in inv_te if r["split"] == "eval"][:32]
        f_te = write_jsonl(inv_dir / "train_eval.jsonl", inv_te)
        f_ch = write_jsonl(inv_dir / "challenge.jsonl", inv_ch)
        f_qm = write_jsonl(inv_dir / "quick_matched.jsonl", inv_qm)
        f_gt = write_jsonl(inv_dir / "ground_truth.jsonl", [r["gt"] for r in inv_res])
        f_sp = write_jsonl(inv_dir / "sample_20.jsonl", inv_te[:10] + inv_ch[:10])
        write_dataset_card(inv_dir, "Synthetic Invoices PDF + Text + PNG", "300 multi-currency invoices rendered as PDF, pdftotext, 60 PNG pages, paired JSON ground truth, and doc-to-json supervised rows.", {"pdfs": 300, "pngs": 60, "train": 220, "selection": 40, "challenge": 40}, "Validates against doc-to-json (metric=json). All totals computed in integer minor units.")
        write_manifest(inv_dir, task="mm_invoices", master_seed=seed, scale="300_docs", contract_source="v1.3.1-doc-to-json", provisional=False,
                       files={"train_eval": f_te, "challenge": f_ch, "quick_matched": f_qm, "ground_truth": f_gt, "sample_20": f_sp},
                       counts={"pdfs": 300, "pngs": 60, "train": 220, "selection": 40, "challenge": 40},
                       family_counts={"train": 12, "selection": 12, "challenge": 12})
        summary["invoices"] = {"pdfs": 300, "pngs": 60, "rows": len(inv_res)}

        st_dir = out_base / "bank_statements"
        st_res = list(ex.map(_gen_one_statement, [(i, seed, str(st_dir), i < 50) for i in range(250)]))
        st_te = [r["row"] for r in st_res if r["split"] in ("train", "selection")]
        st_ch = [r["row"] for r in st_res if r["split"] == "challenge"]
        st_qm = [r for r in st_te if r["split"] == "train"][:64] + [r for r in st_te if r["split"] == "eval"][:32]
        f_te = write_jsonl(st_dir / "train_eval.jsonl", st_te)
        f_ch = write_jsonl(st_dir / "challenge.jsonl", st_ch)
        f_qm = write_jsonl(st_dir / "quick_matched.jsonl", st_qm)
        f_gt = write_jsonl(st_dir / "ground_truth.jsonl", [r["gt"] for r in st_res])
        f_sp = write_jsonl(st_dir / "sample_20.jsonl", st_te[:10] + st_ch[:10])
        write_dataset_card(st_dir, "Synthetic Bank Statements PDF + Text + PNG", "250 multi-transaction bank statements with running integer-cent balances, pdftotext extracts, 50 PNG pages, and paired JSON summary extraction rows.", {"pdfs": 250, "pngs": 50, "train": 180, "selection": 35, "challenge": 35}, "Validates against doc-to-json (metric=json).")
        write_manifest(st_dir, task="mm_bank_statements", master_seed=seed, scale="250_docs", contract_source="v1.3.1-doc-to-json", provisional=False,
                       files={"train_eval": f_te, "challenge": f_ch, "quick_matched": f_qm, "ground_truth": f_gt, "sample_20": f_sp},
                       counts={"pdfs": 250, "pngs": 50, "train": 180, "selection": 35, "challenge": 35},
                       family_counts={"train": 10, "selection": 10, "challenge": 10})
        summary["bank_statements"] = {"pdfs": 250, "pngs": 50, "rows": len(st_res)}

        ct_dir = out_base / "contracts_clauses"
        ct_res = list(ex.map(_gen_one_contract, [(i, seed, str(ct_dir), i < 50) for i in range(250)]))
        ct_te = [r["row"] for r in ct_res if r["split"] in ("train", "selection")]
        ct_ch = [r["row"] for r in ct_res if r["split"] == "challenge"]
        ct_qm = [r for r in ct_te if r["split"] == "train"][:64] + [r for r in ct_te if r["split"] == "eval"][:32]
        f_te = write_jsonl(ct_dir / "train_eval.jsonl", ct_te)
        f_ch = write_jsonl(ct_dir / "challenge.jsonl", ct_ch)
        f_qm = write_jsonl(ct_dir / "quick_matched.jsonl", ct_qm)
        f_gt = write_jsonl(ct_dir / "ground_truth.jsonl", [r["gt"] for r in ct_res])
        f_sp = write_jsonl(ct_dir / "sample_20.jsonl", ct_te[:10] + ct_ch[:10])
        write_dataset_card(ct_dir, "Synthetic Contracts & Clauses PDF + MD + PNG", "250 synthetic MSAs with 5 target clause types + 25% negative (empty-quote) cases, PDF + pdftotext + MD + 50 PNGs.", {"pdfs": 250, "md": 250, "pngs": 50, "train": 180, "selection": 35, "challenge": 35}, "Validates against clause-extract (metric=json). Clearly marked SYNTHETIC; separate from public CUAD.")
        write_manifest(ct_dir, task="mm_contracts_clauses", master_seed=seed, scale="250_docs", contract_source="v1.3.1-clause-extract", provisional=False,
                       files={"train_eval": f_te, "challenge": f_ch, "quick_matched": f_qm, "ground_truth": f_gt, "sample_20": f_sp},
                       counts={"pdfs": 250, "md": 250, "pngs": 50, "train": 180, "selection": 35, "challenge": 35},
                       family_counts={"train": 10, "selection": 10, "challenge": 10})
        summary["contracts_clauses"] = {"pdfs": 250, "md": 250, "pngs": 50, "rows": len(ct_res)}

        bd_dir = out_base / "business_docs"
        bd_res = list(ex.map(_gen_one_bizdoc, [(i, seed, str(bd_dir), i < 48) for i in range(240)]))
        f_gt = write_jsonl(bd_dir / "ground_truth.jsonl", [r["gt"] for r in bd_res])
        write_dataset_card(bd_dir, "Synthetic Business Docs (Policy Memos, API Docs, Support Dossiers)", "240 mixed PDF + Markdown business documents with pdftotext extracts and 48 PNG page renders.", {"pdfs": 240, "md": 240, "pngs": 48}, "Supports multimodal RAG, OCR/VLM parsing, and multi-step workflow benchmarks.")
        write_manifest(bd_dir, task="mm_business_docs", master_seed=seed, scale="240_docs", contract_source="exploratory-multimodal", provisional=False,
                       files={"ground_truth": f_gt},
                       counts={"pdfs": 240, "md": 240, "pngs": 48},
                       family_counts={"policy_memo": 80, "api_doc": 80, "support_dossier": 80})
        summary["business_docs"] = {"pdfs": 240, "md": 240, "pngs": 48}

    return summary


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261230)
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "out" / "multimodal")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    print(json.dumps(run_all(args.seed, args.out, args.workers), indent=2))


if __name__ == "__main__":
    main()
