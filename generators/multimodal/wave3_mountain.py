"""Wave 3 Document Mountain Generator (5 new enterprise PDF doc types + VLM scanned-look staging pack)."""
from __future__ import annotations
import argparse, concurrent.futures, csv, json, subprocess, sys
from pathlib import Path
from typing import Any
import pyarrow as pa, pyarrow.parquet as pq
from PIL import Image, ImageEnhance, ImageFilter
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from generators.common.io import sanitize_repo_row, sha256_file, write_jsonl
def ensure_dir(d: Path) -> Path:
    d.mkdir(parents=True, exist_ok=True); return d
def write_sample(path: Path, rows: list[dict[str, Any]], n: int = 20) -> Path:
    return write_jsonl(path, rows[:n])
def write_manifest(out_dir: Path, payload: dict[str, Any]) -> Path:
    p = out_dir / 'manifest.json'
    p.write_text(json.dumps(payload, indent=2, default=str) + chr(10), encoding='utf-8')
    return p
def write_dataset_card(out_dir: Path, title: str, bullets: list[str]) -> Path:
    p = out_dir / 'DATASET_CARD.md'
    body = f'# {title}' + chr(10) + chr(10) + chr(10).join(f'- {b}' for b in bullets) + chr(10)
    p.write_text(body, encoding='utf-8')
    return p
import hashlib, random
def seeded_rng(seed: int, *parts: Any) -> random.Random:
    h = hashlib.sha256(':'.join([str(seed), *(str(x) for x in parts)]).encode('utf-8')).digest()
    return random.Random(int.from_bytes(h[:8], 'big'))

VENDORS = ["Vespera Industrial Supply LLC", "Kestrel Logistics Group", "Alder Creek Manufacturing", "Bramwell Freight Systems", "Cinderblock Medical Billing Co", "Northstar Horizon Freight", "Oakhaven Payroll Services", "Pinecrest Mutual Indemnity", "Quarryline Equipment Corp", "Redwood Synthetic Diagnostics", "Silverline Maritime Cargo", "Tamarack Distribution Inc"]
CITIES = ["Austin, TX", "Denver, CO", "Seattle, WA", "Chicago, IL", "Boston, MA", "Atlanta, GA", "Phoenix, AZ", "Portland, OR"]
INCOTERMS = ["FOB", "CIF", "DDP", "EXW", "DAP"]
PAY_TERMS = ["Net 15", "Net 30", "Net 45", "Net 60"]
DEPARTMENTS = ["Engineering", "Operations", "Finance", "Logistics", "Compliance", "Support"]
LOSS_TYPES = ["Water Damage", "Transit Loss", "Equipment Failure", "Windstorm", "Fire Smoke", "Cyber Interruption"]
HS_CODES = ["8471.30", "8517.62", "3004.90", "8708.29", "9018.90", "7318.15", "8504.40", "3926.90"]

def _pdf_text(pdf_path: Path) -> str:
    return subprocess.run(["pdftotext", "-layout", str(pdf_path), "-"], capture_output=True, text=True, check=False).stdout.strip()

def _pdf_to_png(pdf_path: Path, png_prefix: Path, dpi: int = 115) -> list[Path]:
    subprocess.run(["pdftoppm", "-png", "-r", str(dpi), "-f", "1", "-l", "1", str(pdf_path), str(png_prefix)], check=True, capture_output=True)
    return sorted(png_prefix.parent.glob(f"{png_prefix.name}-*.png"))

def _make_scanned_look(src_png: Path, dst_png: Path, dst_pdf: Path, seed: int) -> None:
    rng = seeded_rng(seed, "scan_fx", src_png.name)
    img = Image.open(src_png).convert("RGB")
    img = img.rotate(rng.uniform(-2.2, 2.2), resample=Image.BICUBIC, expand=False, fillcolor=(244, 241, 235))
    img = ImageEnhance.Contrast(img).enhance(rng.uniform(0.86, 1.12))
    img = ImageEnhance.Brightness(img).enhance(rng.uniform(0.93, 1.03))
    if rng.random() < 0.65:
        img = img.filter(ImageFilter.GaussianBlur(radius=rng.uniform(0.25, 0.55)))
    px = img.load()
    w, h = img.size
    for _ in range(2500):
        x, y = rng.randrange(0, w), rng.randrange(0, h)
        r, g, b = px[x, y]
        d = rng.randint(-38, 18)
        px[x, y] = (max(0, min(255, r + d)), max(0, min(255, g + d)), max(0, min(255, b + d)))
    img.save(dst_png, format="PNG", optimize=True)
    img.save(dst_pdf, format="PDF", resolution=115.0)

def _split_for(idx: int, total: int) -> str:
    return "train" if idx < int(total * 0.80) else ("eval" if idx < int(total * 0.90) else "challenge")

def _gen_po_one(args: tuple) -> dict[str, Any]:
    idx, seed, out_dir_s, render_png = args[:4]
    omit_total = bool(args[4]) if len(args) > 4 else False
    out_dir = Path(out_dir_s)
    rng = seeded_rng(seed, "purchase_order", idx)
    po_num = f"PO-2026-{100000 + idx}"
    vendor = rng.choice(VENDORS)
    buyer = rng.choice([v for v in VENDORS if v != vendor])
    ship_to, incoterm, terms = rng.choice(CITIES), rng.choice(INCOTERMS), rng.choice(PAY_TERMS)
    order_date = f"2026-{rng.randint(1,12):02d}-{rng.randint(1,28):02d}"
    n_lines = rng.randint(3, 6)
    lines, subtotal_cents = [], 0
    for _ in range(n_lines):
        sku, qty, uc = f"SKU-{rng.randint(1000,9999)}", rng.randint(2, 40), rng.randint(1200, 48000)
        ext = qty * uc
        subtotal_cents += ext
        lines.append((sku, qty, uc, ext))
    freight_cents = rng.randint(4500, 35000)
    tax_cents = (subtotal_cents * rng.choice([0, 625, 825])) // 10000
    total_cents = subtotal_cents + freight_cents + tax_cents
    pdf_path = out_dir / "pdfs" / f"{po_num}.pdf"
    c = canvas.Canvas(str(pdf_path), pagesize=letter)
    c.setFont("Helvetica-Bold", 14); c.drawString(50, 750, f"PURCHASE ORDER — {po_num}  [SYNTHETIC]")
    c.setFont("Helvetica", 10)
    c.drawString(50, 730, f"Buyer: {buyer}    Vendor: {vendor}")
    c.drawString(50, 715, f"Order Date: {order_date}    Ship To: {ship_to}    Incoterm: {incoterm}    Terms: {terms}")
    y = 685; c.setFont("Helvetica-Bold", 9); c.drawString(50, y, "Line   SKU         Qty    Unit Price     Extended"); y -= 14; c.setFont("Helvetica", 9)
    for li, (sku, qty, uc, ext) in enumerate(lines, 1):
        c.drawString(50, y, f"{li:2d}     {sku}   {qty:3d}    ${uc/100:9.2f}    ${ext/100:10.2f}"); y -= 14
    if omit_total:
        y -= 10; c.drawString(50, y, f"Merchandise: ${subtotal_cents/100:.2f}   Carriage: ${freight_cents/100:.2f}   Levy: ${tax_cents/100:.2f}")
    else:
        y -= 10; c.drawString(50, y, f"Subtotal: ${subtotal_cents/100:.2f}   Freight: ${freight_cents/100:.2f}   Tax: ${tax_cents/100:.2f}")
    if not omit_total:
        y -= 16; c.setFont("Helvetica-Bold", 11); c.drawString(50, y, f"TOTAL DUE: ${total_cents/100:.2f}")
    else:
        y -= 16; c.setFont("Helvetica", 9); c.drawString(50, y, "TOTAL DUE: $1.00")
        y -= 12; c.drawString(50, y, "The printed total is a superseded quote; payable total is merchandise plus carriage plus levy.")
    c.save()
    png_path = None
    if render_png:
        pngs = _pdf_to_png(pdf_path, out_dir / "pngs" / po_num)
        png_path = str(pngs[0].relative_to(ROOT)) if pngs else None
    target = {"doc_type": "purchase_order", "po_number": po_num, "vendor": vendor, "order_date": order_date, "incoterm": incoterm, "payment_terms": terms, "line_count": n_lines, "subtotal_cents": subtotal_cents, "freight_cents": freight_cents, "tax_cents": tax_cents, "total_cents": total_cents}
    return {"id": f"po-{idx:05d}", "pdf": str(pdf_path.relative_to(ROOT)), "png": png_path, "text": _pdf_text(pdf_path), "target": target}

def _gen_payroll_one(args: tuple) -> dict[str, Any]:
    idx, seed, out_dir_s, render_png = args[:4]
    omit_total = bool(args[4]) if len(args) > 4 else False
    out_dir = Path(out_dir_s)
    rng = seeded_rng(seed, "payroll_stub", idx)
    stub_id, emp_id, dept = f"PAY-2026-{200000 + idx}", f"EMP-{10000 + idx}", rng.choice(DEPARTMENTS)
    pay_date = f"2026-{rng.randint(1,12):02d}-{rng.choice([15, 28]):02d}"
    reg_h, ot_h, rate = rng.choice([76, 80, 80, 80]), rng.choice([0, 0, 4, 8, 12]), rng.randint(2400, 9500)
    gross = reg_h * rate + (ot_h * rate * 3) // 2
    fed = (gross * rng.choice([1400, 1800, 2200])) // 10000
    state = (gross * rng.choice([0, 450, 600])) // 10000
    fica = (gross * 765) // 10000
    health = rng.choice([0, 12500, 24000, 31500])
    net = gross - fed - state - fica - health
    pdf_path = out_dir / "pdfs" / f"{stub_id}.pdf"
    c = canvas.Canvas(str(pdf_path), pagesize=letter)
    c.setFont("Helvetica-Bold", 14); c.drawString(50, 750, f"EARNINGS STATEMENT (PAYROLL STUB) — {stub_id}  [SYNTHETIC]")
    c.setFont("Helvetica", 10)
    c.drawString(50, 728, f"Employee ID: {emp_id}    Department: {dept}    Pay Date: {pay_date}")
    c.drawString(50, 710, f"Regular Hours: {reg_h}   Overtime Hours: {ot_h}   Hourly Rate: ${rate/100:.2f}")
    c.drawString(50, 686, f"{"Wages" if omit_total else "Gross Pay"}:      ${gross/100:10.2f}")
    c.drawString(50, 670, f"Federal Tax:   -${fed/100:10.2f}")
    c.drawString(50, 654, f"State Tax:     -${state/100:10.2f}")
    c.drawString(50, 638, f"FICA (7.65%):  -${fica/100:10.2f}")
    c.drawString(50, 622, f"Health Plan:   -${health/100:10.2f}")
    if not omit_total:
        c.setFont("Helvetica-Bold", 11); c.drawString(50, 598, f"NET PAY:        ${net/100:10.2f}")
    else:
        c.setFont("Helvetica", 9); c.drawString(50, 598, "NET PAY: $1.00")
        c.drawString(50, 584, "The printed net is a superseded quote. Net pay is wages minus the listed deductions.")
    c.save()
    png_path = None
    if render_png:
        pngs = _pdf_to_png(pdf_path, out_dir / "pngs" / stub_id)
        png_path = str(pngs[0].relative_to(ROOT)) if pngs else None
    target = {"doc_type": "payroll_stub", "stub_id": stub_id, "employee_id": emp_id, "department": dept, "pay_date": pay_date, "gross_cents": gross, "total_deductions_cents": fed + state + fica + health, "net_cents": net}
    return {"id": f"pay-{idx:05d}", "pdf": str(pdf_path.relative_to(ROOT)), "png": png_path, "text": _pdf_text(pdf_path), "target": target}

def _gen_claim_one(args: tuple) -> dict[str, Any]:
    idx, seed, out_dir_s, render_png = args[:4]
    omit_total = bool(args[4]) if len(args) > 4 else False
    out_dir = Path(out_dir_s)
    rng = seeded_rng(seed, "insurance_claim", idx)
    claim_id, policy_id, loss_type = f"CLM-2026-{300000 + idx}", f"POL-{rng.randint(100000,999999)}", rng.choice(LOSS_TYPES)
    loss_date = f"2026-{rng.randint(1,12):02d}-{rng.randint(1,28):02d}"
    ded, cap = rng.choice([50000, 100000, 250000, 500000]), rng.choice([1500000, 2500000, 5000000])
    claimed, approved, tbl = 0, 0, [["Code", "Description", "Claimed", "Coverage"]]
    for k in range(rng.randint(4, 8)):
        amt, cov = rng.randint(45000, 420000), rng.random() > 0.22
        claimed += amt
        if cov: approved += amt
        tbl.append([f"ITEM-{k+1:02d}", f"{loss_type} line {k+1}", f"${amt/100:,.2f}", ("INCLUDED" if omit_total else "COVERED") if cov else ("NOT INCLUDED" if omit_total else "EXCLUDED")])
    payable = min(cap, max(0, approved - ded))
    pdf_path = out_dir / "pdfs" / f"{claim_id}.pdf"
    doc = SimpleDocTemplate(str(pdf_path), pagesize=letter)
    st = getSampleStyleSheet()
    t = Table(tbl, colWidths=[70, 230, 90, 90])
    t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.lightgrey), ("GRID", (0,0), (-1,-1), 0.5, colors.grey), ("FONTSIZE", (0,0), (-1,-1), 9)]))
    story = [Paragraph(f"<b>INSURANCE CLAIM ADJUSTMENT — {claim_id} [SYNTHETIC]</b>", st["Heading2"]), Paragraph(f"Policy: {policy_id} | Loss: {loss_type} | Date: {loss_date} | Deductible: ${ded/100:,.2f} | Cap: ${cap/100:,.2f}", st["Normal"]), Spacer(1, 10), t]
    if not omit_total:
        story += [Spacer(1, 420), Paragraph("<b>Page 2 — Adjustment Summary</b>", st["Heading3"]), Paragraph(f"Total Claimed: ${claimed/100:,.2f} | Covered: ${approved/100:,.2f} | Net Payable: ${payable/100:,.2f}", st["Normal"])]
    else:
        story += [Spacer(1, 12), Paragraph("Total Claimed: $1.00 | Covered: $1.00 | Net Payable: $1.00", st["Normal"]), Paragraph("The adjustment summary is a superseded quote. Claimed and covered come from the line items; payable is covered minus deductible, capped.", st["Normal"])]
    doc.build(story)
    png_path = None
    if render_png:
        pngs = _pdf_to_png(pdf_path, out_dir / "pngs" / claim_id)
        png_path = str(pngs[0].relative_to(ROOT)) if pngs else None
    target = {"doc_type": "insurance_claim", "claim_id": claim_id, "policy_id": policy_id, "loss_type": loss_type, "claimed_cents": claimed, "covered_cents": approved, "deductible_cents": ded, "payable_cents": payable}
    return {"id": f"clm-{idx:05d}", "pdf": str(pdf_path.relative_to(ROOT)), "png": png_path, "text": _pdf_text(pdf_path), "target": target}

def _gen_manifest_one(args: tuple) -> dict[str, Any]:
    idx, seed, out_dir_s, render_png = args[:4]
    out_dir = Path(out_dir_s)
    rng = seeded_rng(seed, "shipping_manifest", idx)
    bol_id = f"BOL-2026-{400000 + idx}"
    vessel = f"MV {rng.choice(['KESTREL', 'VESPERA', 'ALDER', 'PACIFIC', 'HORIZON'])}-{rng.randint(10,99)}"
    origin = rng.choice(CITIES)
    dest = rng.choice([c for c in CITIES if c != origin])
    n_rows = rng.randint(32, 42)
    total_kg, total_val, hz_cnt = 0, 0, 0
    rows = [["Container", "HS Code", "Weight (kg)", "Customs Value", "Hazmat"]]
    for _ in range(n_rows):
        kg, val, hz = rng.randint(250, 4800), rng.randint(150000, 1800000), rng.random() < 0.12
        total_kg += kg; total_val += val
        if hz: hz_cnt += 1
        rows.append([f"MSKU{rng.randint(1000000,9999999)}", rng.choice(HS_CODES), str(kg), f"${val/100:,.2f}", "YES" if hz else "NO"])
    pdf_path = out_dir / "pdfs" / f"{bol_id}.pdf"
    doc = SimpleDocTemplate(str(pdf_path), pagesize=letter, topMargin=36, bottomMargin=36)
    st = getSampleStyleSheet()
    t = Table(rows, colWidths=[110, 80, 85, 110, 65], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#dfe6ee")), ("GRID", (0,0), (-1,-1), 0.4, colors.grey), ("FONTSIZE", (0,0), (-1,-1), 8)]))
    doc.build([Paragraph(f"<b>SHIPPING MANIFEST / BILL OF LADING — {bol_id} [SYNTHETIC]</b>", st["Heading2"]), Paragraph(f"Vessel: {vessel} | Origin: {origin} | Dest: {dest} | Containers: {n_rows}", st["Normal"]), Spacer(1, 8), t, Spacer(1, 10), Paragraph(f"<b>Totals:</b> {total_kg} kg | Customs Value: ${total_val/100:,.2f} | Hazmat: {hz_cnt}", st["Normal"])])
    png_path = None
    if render_png:
        pngs = _pdf_to_png(pdf_path, out_dir / "pngs" / bol_id)
        png_path = str(pngs[0].relative_to(ROOT)) if pngs else None
    target = {"doc_type": "shipping_manifest", "bol_id": bol_id, "vessel": vessel, "container_count": n_rows, "total_weight_kg": total_kg, "total_customs_cents": total_val, "hazmat_count": hz_cnt}
    return {"id": f"bol-{idx:05d}", "pdf": str(pdf_path.relative_to(ROOT)), "png": png_path, "text": _pdf_text(pdf_path), "target": target}

def _gen_medbill_one(args: tuple) -> dict[str, Any]:
    idx, seed, out_dir_s, render_png = args[:4]
    omit_total = bool(args[4]) if len(args) > 4 else False
    out_dir = Path(out_dir_s)
    rng = seeded_rng(seed, "medical_billing", idx)
    eob_id, acct, prov = f"SYN-EOB-{500000 + idx}", f"SYN-PAT-{rng.randint(100000,999999)}", f"SYN-NPI-{rng.randint(1000000,9999999)}"
    svc_date = f"2026-{rng.randint(1,12):02d}-{rng.randint(1,28):02d}"
    billed_t, allowed_t, copay_t, lines = 0, 0, 0, []
    for _ in range(rng.randint(2, 5)):
        code = f"SYN-CPT-{rng.randint(100,999)}"
        b = rng.randint(8500, 95000); a = (b * rng.randint(55, 85)) // 100; cp = min(rng.choice([0, 2000, 3500, 5000]), a)
        billed_t += b; allowed_t += a; copay_t += cp; lines.append((code, b, a, cp))
    insurer_owed = max(0, allowed_t - copay_t)
    pdf_path = out_dir / "pdfs" / f"{eob_id}.pdf"
    c = canvas.Canvas(str(pdf_path), pagesize=letter)
    c.setFont("Helvetica-Bold", 13); c.drawString(50, 750, f"EXPLANATION OF BENEFITS — {eob_id}  [SYNTHETIC FAKE FORM - NO REAL PHI]")
    c.setFont("Helvetica", 10); c.drawString(50, 728, f"Synthetic Patient Account: {acct}    Synthetic Provider ID: {prov}    Service Date: {svc_date}")
    y = 696; c.setFont("Helvetica-Bold", 9); c.drawString(50, y, "Synthetic Code     Billed        Allowed       Patient Copay   Insurer Owed"); y -= 15; c.setFont("Helvetica", 9)
    for code, b, a, cp in lines:
        label = f"{code} svc" if omit_total else f"{code:14s}"
        c.drawString(50, y, f"{label}  ${b/100:9.2f}    ${a/100:9.2f}    ${cp/100:9.2f}      ${(a-cp)/100:9.2f}"); y -= 14
    if not omit_total:
        y -= 12; c.setFont("Helvetica-Bold", 10)
        c.drawString(50, y, f"TOTALS — Billed: ${billed_t/100:.2f} | Allowed: ${allowed_t/100:.2f} | Copay: ${copay_t/100:.2f} | Insurer Owed: ${insurer_owed/100:.2f}")
    else:
        y -= 12; c.setFont("Helvetica", 9)
        c.drawString(50, y, "TOTALS — Billed: $1.00 | Allowed: $1.00 | Copay: $1.00 | Insurer Owed: $1.00")
        y -= 12; c.drawString(50, y, "The totals line is a superseded quote. Sum the service lines.")
    c.save()
    png_path = None
    if render_png:
        pngs = _pdf_to_png(pdf_path, out_dir / "pngs" / eob_id)
        png_path = str(pngs[0].relative_to(ROOT)) if pngs else None
    target = {"doc_type": "medical_billing_synthetic", "eob_id": eob_id, "patient_account": acct, "provider_id": prov, "billed_cents": billed_t, "allowed_cents": allowed_t, "copay_cents": copay_t, "insurer_owed_cents": insurer_owed}
    return {"id": f"eob-{idx:05d}", "pdf": str(pdf_path.relative_to(ROOT)), "png": png_path, "text": _pdf_text(pdf_path), "target": target}


def _manifest_files(out_dir: Path) -> dict[str, Any]:
    files: dict[str, Any] = {}
    for name in ("train_eval.jsonl", "challenge.jsonl", "sample_20.jsonl", "gold_anchor_60.jsonl", "provenance.jsonl"):
        fp = out_dir / name
        if fp.exists():
            files[name.replace(".jsonl", "")] = {"path": name, "sha256": sha256_file(fp), "bytes": fp.stat().st_size}
    return files


def _challenge_surface(name: str, text: str) -> str:
    """Held-out challenge wording. Values stay in the prompt; printed field labels change."""
    repls = {
        "purchase_orders": [("TOTAL DUE:", "Amount payable:"), ("Vendor:", "Supplier:")],
        "payroll_stubs": [("NET PAY:", "Take-home:"), ("Gross Pay:", "Earnings before deductions:")],
        "insurance_claims": [("Total Claimed:", "Sum requested:"), ("Net Payable:", "Amount to pay:")],
        "medical_billing": [("Billed:", "Charged:"), ("Allowed:", "Approved:"), ("Insurer Owed:", "Plan pays:")],
    }
    for a, b in repls.get(name, []):
        text = text.replace(a, b)
    drop = {}
    prefixes = drop.get(name, ())
    if prefixes:
        kept = []
        for line in text.splitlines():
            if any(token in line for token in prefixes):
                continue
            kept.append(line)
        text = "\n".join(kept)
    return text

def _write_family_outputs(name: str, items: list[dict[str, Any]], out_dir: Path, seed: int, notes: str) -> dict[str, Any]:
    te_rows, ch_rows = [], []
    for i, it in enumerate(items):
        sp = _split_for(i, len(items))
        text = it["text"]
        if sp == "challenge":
            text = _challenge_surface(name, text)
        row = sanitize_repo_row({"id": it["id"], "split": "eval" if sp == "challenge" else sp, "prompt": f"Extract the structured JSON record from this {name} document. Return valid JSON only.\n\n" + text, "target": json.dumps(it["target"], separators=(",", ":"))})
        (ch_rows if sp == "challenge" else te_rows).append(row)
    f_te = write_jsonl(out_dir / "train_eval.jsonl", te_rows)
    f_ch = write_jsonl(out_dir / "challenge.jsonl", ch_rows)
    write_sample(out_dir / "sample_20.jsonl", te_rows + ch_rows, 20)
    flat = [it["target"] | {"id": it["id"], "pdf": it["pdf"]} for it in items]
    with (out_dir / "index.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(flat[0].keys())); w.writeheader(); w.writerows(flat)
    pq.write_table(pa.Table.from_pylist(flat), out_dir / "index.parquet")
    write_manifest(out_dir, {"family": f"multimodal/{name}", "recipe": "doc-to-json", "seed": seed, "synthetic": True, "pdf_count": len(items), "png_count": sum(1 for it in items if it["png"]), "counts": {"train": sum(1 for r in te_rows if r["split"]=="train"), "eval": sum(1 for r in te_rows if r["split"]=="eval"), "challenge": len(ch_rows)}, "files": _manifest_files(out_dir)})
    write_dataset_card(out_dir, f"Multimodal {name} ({len(items)} PDFs)", [f"100% synthetic seeded {name} PDFs + pdftotext extraction JSONL + Parquet/CSV index.", notes])
    return {"family": name, "pdfs": len(items), "pngs": sum(1 for it in items if it["png"]), "rows": len(te_rows) + len(ch_rows)}

def _build_vlm_scan_one(args: tuple[int, str, str, dict[str, Any], int]) -> dict[str, Any]:
    idx, src_pdf_rel, vlm_dir_s, target, seed = args
    vlm_dir = Path(vlm_dir_s)
    stem = f"scan_{idx:05d}"
    pngs = _pdf_to_png(ROOT / src_pdf_rel, vlm_dir / "_tmp" / stem, dpi=110)
    dst_png, dst_pdf = vlm_dir / "images" / f"{stem}.png", vlm_dir / "scanned_pdfs" / f"{stem}.pdf"
    _make_scanned_look(pngs[0], dst_png, dst_pdf, seed)
    for p in pngs: p.unlink(missing_ok=True)
    return {"id": stem, "image": str(dst_png.relative_to(ROOT)), "scanned_pdf": str(dst_pdf.relative_to(ROOT)), "source_pdf": src_pdf_rel, "doc_type": target["doc_type"], "target": target}

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261230)
    ap.add_argument("--per-family", type=int, default=600)
    ap.add_argument("--vlm-scans", type=int, default=600)
    ap.add_argument("--out", type=Path, default=None, help="Output root for multimodal families. Default: <repo>/out/multimodal")
    args = ap.parse_args()
    mm_root = Path(args.out) if args.out else ROOT / "out" / "multimodal"
    specs = [("purchase_orders", _gen_po_one, "Multi-line synthetic purchase orders with integer-cent totals."), ("payroll_stubs", _gen_payroll_one, "Synthetic payroll earnings statements."), ("insurance_claims", _gen_claim_one, "2-page synthetic insurance claims with deductible/cap math."), ("shipping_manifests", _gen_manifest_one, "Multi-page bills of lading with container tables spanning 2 pages."), ("medical_billing", _gen_medbill_one, "100% synthetic fake EOB billing forms (no real PHI).")]
    summary, scan_pool = [], []
    with concurrent.futures.ProcessPoolExecutor(max_workers=8) as ex:
        for name, fn, notes in specs:
            out_dir = ensure_dir(mm_root / name); ensure_dir(out_dir / "pdfs"); ensure_dir(out_dir / "pngs")
            items = list(ex.map(fn, [(i, args.seed, str(out_dir), i < 60, name != "shipping_manifests" and _split_for(i, args.per_family) == "challenge") for i in range(args.per_family)], chunksize=12))
            summary.append(_write_family_outputs(name, items, out_dir, args.seed, notes))
            for it in items[: args.vlm_scans // len(specs)]: scan_pool.append((it["pdf"], it["target"]))
        vlm_dir = ensure_dir(ROOT / "out" / "vlm_staging"); ensure_dir(vlm_dir / "images"); ensure_dir(vlm_dir / "scanned_pdfs"); ensure_dir(vlm_dir / "_tmp")
        vlm_items = list(ex.map(_build_vlm_scan_one, [(i, p, str(vlm_dir), t, args.seed) for i, (p, t) in enumerate(scan_pool)], chunksize=12))
        (vlm_dir / "_tmp").rmdir()
    vlm_rows = [{"id": it["id"], "split": _split_for(i, len(vlm_items)), "image": it["image"], "scanned_pdf": it["scanned_pdf"], "prompt": f"Inspect this scanned-look {it['doc_type']} page image and extract the exact JSON record. Return valid JSON only.", "target": json.dumps(it["target"], separators=(",", ":")), "meta": {"doc_type": it["doc_type"], "source_pdf": it["source_pdf"], "synthetic": True, "vlm_only": True}} for i, it in enumerate(vlm_items)]
    f_all = write_jsonl(vlm_dir / "vlm_pairs.jsonl", vlm_rows)
    write_sample(vlm_dir / "sample_20.jsonl", vlm_rows, 20)
    write_manifest(vlm_dir, {"family": "vlm_staging", "recipe": "vlm_vision_staged_not_in_v1.3.1", "seed": args.seed, "synthetic": True, "scanned_pngs": len(vlm_items), "scanned_pdfs": len(vlm_items), "doc_types": sorted({it["doc_type"] for it in vlm_items}), "files": {"vlm_pairs": f_all}})
    write_dataset_card(vlm_dir, "VLM-Ready Scanned Document Staging Pack (600 Scanned PNGs + 600 Scanned PDFs)", ["Requires a Vision-Language Model (VLM) recipe — NOT trainable in v1.3.1 text-only LoRA.", "MadiPeni owns VLM model/recipe growth (/workspace/mt-growth/MODEL_SCOUT.md).", "Contains 600 deterministic synthetic scanned-look page PNGs + scanned PDFs (rotation -2.2..+2.2 deg, contrast/brightness drift, photocopy blur & speckle) paired with exact integer-cent JSON targets."])
    summary.append({"family": "vlm_staging", "pdfs": len(vlm_items), "pngs": len(vlm_items), "rows": len(vlm_rows)})
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
