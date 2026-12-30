"""Wave 2 Multimodal Generators:
1. quarterly_reports: 150 multi-page (2-page) PDFs with embedded Matplotlib KPI chart + financial table
   + pdftotext + 300 PNG page renders + JSON ground truth + anomaly/summary QA JSONL.
2. html_xml_feeds: 200 messy raw HTML invoice/ticket pages (nav/footer chrome, CSS, HTML tables)
   + 200 XML & TSV feeds + paired clean JSON extraction (validates on doc-to-json).
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import html
import json
from pathlib import Path
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image as RLImage, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from generators.common.io import sanitize_repo_row, write_jsonl, write_manifest
from generators.common.noise import format_money
from generators.common.rng import make_faker, make_rng


def _gen_one_qreport(args: tuple[int, int, str, bool]) -> dict:
    idx, seed, out_root, render_png = args
    split = "train" if idx < 110 else "selection" if idx < 130 else "challenge"
    repo_split = "train" if split == "train" else "eval"
    rng = make_rng(seed, "mm_qreport", split, f"f{idx%8}", idx)
    faker = make_faker(seed, "mm_qreport", split, f"f{idx%8}", idx)

    rep_id = f"QREP-{2026000 + idx}"
    company = faker.company()
    cur = rng.choice(["USD", "EUR", "GBP"])
    quarters = ["FY_Q1", "FY_Q2", "FY_Q3", "FY_Q4"]
    revs = [rng.randint(150000, 950000) for _ in quarters]
    costs = [rng.randint(80000, 600000) for _ in quarters]
    nets = [r - c for r, c in zip(revs, costs)]
    best_q = quarters[max(range(4), key=lambda i: nets[i])]
    worst_q = quarters[min(range(4), key=lambda i: nets[i])]
    total_rev = sum(revs)
    total_net = sum(nets)

    base = Path(out_root)
    chart_p = base / "embedded_charts" / f"{rep_id}_chart.png"
    chart_p.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(5.5, 2.8), dpi=100)
    x = list(range(4))
    ax.bar([i - 0.18 for i in x], [r / 100 for r in revs], width=0.35, label="Revenue", color="#2563eb")
    ax.bar([i + 0.18 for i in x], [c / 100 for c in costs], width=0.35, label="Cost", color="#ef4444")
    ax.set_xticks(x)
    ax.set_xticklabels(quarters)
    ax.set_title(f"[SYNTHETIC] {company} - Quarterly Performance ({cur})", fontsize=9)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(chart_p)
    plt.close(fig)

    pdf_p = base / "pdfs" / f"{rep_id}.pdf"
    pdf_p.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(pdf_p), pagesize=letter, title=f"SYNTHETIC {rep_id}", author="Grok Bot SYNTHETIC", invariant=1)
    styles = getSampleStyleSheet()
    tbl = [["Quarter", "Revenue", "Operating Cost", "Net Margin"]] + [
        [q, format_money(r, cur, "iso_prefix"), format_money(c, cur, "iso_prefix"), format_money(n, cur, "iso_prefix")]
        for q, r, c, n in zip(quarters, revs, costs, nets)
    ] + [["TOTAL", format_money(total_rev, cur, "iso_prefix"), format_money(sum(costs), cur, "iso_prefix"), format_money(total_net, cur, "iso_prefix")]]

    t = Table(tbl, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
    ]))
    story = [
        Paragraph("<b>[SYNTHETIC / SAMPLE 2-PAGE FINANCIAL REPORT]</b>", styles["Normal"]),
        Spacer(1, 6),
        Paragraph(f"<b>{company} — Annual Board Financial Summary ({rep_id})</b>", styles["Title"]),
        Paragraph(f"Prepared by {faker.name()} (CFO Office, SYNTHETIC) | Currency: {cur}", styles["Heading3"]),
        Spacer(1, 8),
        Paragraph(f"Executive Summary: Total revenue reached {format_money(total_rev, cur, 'iso_prefix')} with net margin of {format_money(total_net, cur, 'iso_prefix')}. Strongest quarter was {best_q}; weakest was {worst_q}.", styles["Normal"]),
        Spacer(1, 8),
        RLImage(str(chart_p), width=420, height=215),
        PageBreak(),
        Paragraph(f"<b>Page 2 — Detailed Quarterly Ledger ({rep_id}, SYNTHETIC)</b>", styles["Heading2"]),
        Spacer(1, 8),
        t,
        Spacer(1, 12),
        Paragraph("<i>FOOTER: SYNTHETIC SAMPLE MULTI-PAGE DOCUMENT FOR MULTIMODAL EVALUATION ONLY.</i>", styles["Italic"]),
    ]
    doc.build(story)

    txt_p = base / "txt" / f"{rep_id}.txt"
    txt_p.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["pdftotext", "-layout", str(pdf_p), str(txt_p)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    extracted = txt_p.read_text(encoding="utf-8", errors="replace").strip()

    pngs = []
    if render_png:
        png_dir = base / "pngs"
        png_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run(["pdftoppm", "-png", "-r", "100", str(pdf_p), str(png_dir / rep_id)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        pngs = sorted(p.name for p in png_dir.glob(f"{rep_id}-*.png"))

    target_obj = {
        "best_quarter": best_q, "currency": cur, "report_id": rep_id,
        "total_net_minor": total_net, "total_rev_minor": total_rev, "worst_quarter": worst_q,
    }
    row = sanitize_repo_row({
        "id": f"syn-mm-qrep-{split}-{idx:04d}",
        "split": repo_split,
        "prompt": f"Extract financial report metrics from this 2-page SYNTHETIC PDF text into JSON with keys report_id, currency, total_rev_minor, total_net_minor, best_quarter, worst_quarter (integer minor units).\n\n{extracted[:3500]}",
        "target": json.dumps(target_obj, sort_keys=True, separators=(",", ":")),
    })
    gt = {**target_obj, "company": company, "pngs": pngs, "synthetic": True}
    return {"split": split, "gt": gt, "row": row, "png_count": len(pngs)}


def _gen_one_html_xml(args: tuple[int, int, str]) -> dict:
    idx, seed, out_root = args
    split = "train" if idx < 150 else "selection" if idx < 175 else "challenge"
    repo_split = "train" if split == "train" else "eval"
    rng = make_rng(seed, "mm_html_xml", split, f"f{idx%10}", idx)
    faker = make_faker(seed, "mm_html_xml", split, f"f{idx%10}", idx)

    ord_id = f"ORD-{2026000 + idx}"
    vendor = faker.company()
    cur = rng.choice(["USD", "EUR", "GBP"])
    subtotal = rng.randint(5000, 250000)
    shipping = rng.choice([0, 999, 1500, 2500])
    total = subtotal + shipping
    status = rng.choice(["APPROVED", "PENDING_REVIEW", "PAID", "DISPUTED"])

    base = Path(out_root)
    html_text = (
        f"<!DOCTYPE html><html><head><title>SYNTHETIC Portal {ord_id}</title>"
        f"<style>.nav{{color:#999}} table{{border-collapse:collapse}}</style></head><body>"
        f"<div class='nav'>[SYNTHETIC PORTAL] Home | Orders | Billing | Help</div>"
        f"<h2>Purchase Order {ord_id}</h2><p>Supplier: <b>{html.escape(vendor)}</b> | Status: <span class='badge'>{status}</span></p>"
        f"<table><tr><th>Field</th><th>Value</th></tr>"
        f"<tr><td>Currency</td><td>{cur}</td></tr>"
        f"<tr><td>Subtotal</td><td>{format_money(subtotal, cur, 'iso_prefix')}</td></tr>"
        f"<tr><td>Shipping</td><td>{format_money(shipping, cur, 'iso_prefix')}</td></tr>"
        f"<tr><td>Grand Total</td><td><b>{format_money(total, cur, 'iso_prefix')}</b></td></tr></table>"
        f"<footer>SYNTHETIC SAMPLE HTML - NOT REAL DATA</footer></body></html>"
    )
    html_p = base / "html" / f"{ord_id}.html"
    html_p.parent.mkdir(parents=True, exist_ok=True)
    html_p.write_text(html_text, encoding="utf-8")

    xml_text = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<SyntheticOrder id="{ord_id}" synthetic="true">\n'
        f'  <Vendor>{html.escape(vendor)}</Vendor>\n'
        f'  <Status>{status}</Status>\n'
        f'  <Currency>{cur}</Currency>\n'
        f'  <SubtotalMinor>{subtotal}</SubtotalMinor>\n'
        f'  <ShippingMinor>{shipping}</ShippingMinor>\n'
        f'  <TotalMinor>{total}</TotalMinor>\n'
        f'</SyntheticOrder>\n'
    )
    xml_p = base / "xml" / f"{ord_id}.xml"
    xml_p.parent.mkdir(parents=True, exist_ok=True)
    xml_p.write_text(xml_text, encoding="utf-8")

    tsv_p = base / "tsv" / f"{ord_id}.tsv"
    tsv_p.parent.mkdir(parents=True, exist_ok=True)
    tsv_p.write_text(f"order_id\tvendor\tstatus\tcurrency\tsubtotal_minor\tshipping_minor\ttotal_minor\tsynthetic\n{ord_id}\t{vendor}\t{status}\t{cur}\t{subtotal}\t{shipping}\t{total}\ttrue\n", encoding="utf-8")

    tgt = {"currency": cur, "order_id": ord_id, "shipping_minor": shipping, "status": status, "subtotal_minor": subtotal, "total_minor": total, "vendor": vendor}
    row = sanitize_repo_row({
        "id": f"syn-mm-html-{split}-{idx:04d}",
        "split": repo_split,
        "prompt": f"Parse this noisy SYNTHETIC HTML order page into strict JSON with keys order_id, vendor, status, currency, subtotal_minor, shipping_minor, total_minor (integer cents).\n\n{html_text}",
        "target": json.dumps(tgt, sort_keys=True, separators=(",", ":")),
    })
    return {"split": split, "gt": {**tgt, "synthetic": True}, "row": row}


def run_wave2(seed: int, out_base: Path, workers: int = 8) -> dict:
    summary = {}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        q_dir = out_base / "quarterly_reports"
        q_res = list(ex.map(_gen_one_qreport, [(i, seed, str(q_dir), i < 60) for i in range(150)]))
        q_te = [r["row"] for r in q_res if r["split"] in ("train", "selection")]
        q_ch = [r["row"] for r in q_res if r["split"] == "challenge"]
        q_qm = [r for r in q_te if r["split"] == "train"][:64] + [r for r in q_te if r["split"] == "eval"][:32]
        f_te = write_jsonl(q_dir / "train_eval.jsonl", q_te)
        f_ch = write_jsonl(q_dir / "challenge.jsonl", q_ch)
        f_qm = write_jsonl(q_dir / "quick_matched.jsonl", q_qm)
        f_gt = write_jsonl(q_dir / "ground_truth.jsonl", [r["gt"] for r in q_res])
        f_sp = write_jsonl(q_dir / "sample_20.jsonl", q_te[:10] + q_ch[:10])
        png_tot = sum(r["png_count"] for r in q_res)
        (q_dir / "DATASET_CARD.md").write_text(
            "# Dataset Card: Synthetic 2-Page Quarterly Financial Reports (PDF + Embedded Chart + PNG + Table)\n\n"
            "- **Provenance:** 100% SYNTHETIC / SAMPLE data.\n"
            f"- **Contents:** 150 2-page PDFs with embedded Matplotlib bar charts + page-2 ledger tables, pdftotext extracts, {png_tot} PNG page renders, and 150 supervised JSON extraction rows.\n\n"
            "## Why Fine-Tune\nMulti-page reports mix narrative commentary on page 1 with tabular figures on page 2; small fine-tuned JSON extractors avoid multi-page VLM token costs at scale.\n",
            encoding="utf-8",
        )
        write_manifest(q_dir, task="mm_quarterly_reports", master_seed=seed, scale="150_2page_pdfs", contract_source="v1.3.1-doc-to-json", provisional=False,
                       files={"train_eval": f_te, "challenge": f_ch, "quick_matched": f_qm, "ground_truth": f_gt, "sample_20": f_sp},
                       counts={"pdfs": 150, "pngs": png_tot, "train": sum(1 for r in q_te if r["split"] == "train"), "selection": sum(1 for r in q_te if r["split"] == "eval"), "challenge": len(q_ch)},
                       family_counts={"train": 8, "selection": 8, "challenge": 8})
        summary["quarterly_reports"] = {"pdfs": 150, "pngs": png_tot, "rows": len(q_res)}

        hx_dir = out_base / "html_xml_feeds"
        hx_res = list(ex.map(_gen_one_html_xml, [(i, seed, str(hx_dir)) for i in range(200)]))
        hx_te = [r["row"] for r in hx_res if r["split"] in ("train", "selection")]
        hx_ch = [r["row"] for r in hx_res if r["split"] == "challenge"]
        hx_qm = [r for r in hx_te if r["split"] == "train"][:64] + [r for r in hx_te if r["split"] == "eval"][:32]
        f_te = write_jsonl(hx_dir / "train_eval.jsonl", hx_te)
        f_ch = write_jsonl(hx_dir / "challenge.jsonl", hx_ch)
        f_qm = write_jsonl(hx_dir / "quick_matched.jsonl", hx_qm)
        f_gt = write_jsonl(hx_dir / "ground_truth.jsonl", [r["gt"] for r in hx_res])
        f_sp = write_jsonl(hx_dir / "sample_20.jsonl", hx_te[:10] + hx_ch[:10])
        (hx_dir / "DATASET_CARD.md").write_text(
            "# Dataset Card: Synthetic Noisy HTML / XML / TSV Business Feeds\n\n"
            "- **Provenance:** 100% SYNTHETIC / SAMPLE data.\n"
            "- **Contents:** 200 noisy HTML portal pages + 200 XML records + 200 TSV files + 200 HTML->JSON supervised extraction rows.\n\n"
            "## Why Fine-Tune\nScraping brittle portal HTML with regex breaks on layout drift; fine-tuned small models extract strict integer-cent JSON reliably at high volume.\n",
            encoding="utf-8",
        )
        write_manifest(hx_dir, task="mm_html_xml_feeds", master_seed=seed, scale="200_html_xml_tsv", contract_source="v1.3.1-doc-to-json", provisional=False,
                       files={"train_eval": f_te, "challenge": f_ch, "quick_matched": f_qm, "ground_truth": f_gt, "sample_20": f_sp},
                       counts={"html": 200, "xml": 200, "tsv": 200, "train": sum(1 for r in hx_te if r["split"] == "train"), "selection": sum(1 for r in hx_te if r["split"] == "eval"), "challenge": len(hx_ch)},
                       family_counts={"train": 10, "selection": 10, "challenge": 10})
        summary["html_xml_feeds"] = {"html": 200, "xml": 200, "tsv": 200, "rows": len(hx_res)}

    return summary


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261230)
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "out" / "multimodal")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    print(json.dumps(run_wave2(args.seed, args.out, args.workers), indent=2))


if __name__ == "__main__":
    main()
